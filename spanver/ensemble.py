"""Frozen lexical + per-token transformer head ensemble. No ML fit at runtime.

The lexical backend stays available without ML dependencies. This explicitly
requested backend requires its exact encoder/tokenizer and CI-trained head;
it never silently falls back to an incompatible model or old feature cache.
"""
import hashlib
import json
import math
from pathlib import Path

from . import fresh_ranker, model_features, ranker, precision
from .local_ranker import predict_trees

SCHEMA = 'lexical-token-ensemble-v1'
FEATURE_NAMES = tuple(fresh_ranker.FEATURE_NAMES) + tuple(
    f'{name}_{stat}' for name in model_features.ATTENTION_FEATURES for stat in ('mean', 'max', 'min', 'std')
) + ('fresh_lexical_score',)
FAMILIES = ('number', 'entity', 'unsupported_addition', 'contradiction', 'scope')
DEFAULT_HEAD = Path(__file__).with_name('model_head.json')
SCORE_CACHE_LIMIT = 512


def file_sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def token_summary(tokens, start, end):
    selected = [row['values'] for row in tokens if row['start'] <= end and row['end'] >= start]
    result = []
    for i in range(5):
        values = [row[i] for row in selected] or [0.0]
        mean = sum(values) / len(values)
        result.extend((mean, max(values), min(values), math.sqrt(sum((x-mean)**2 for x in values)/len(values))))
    return result


def feature_table(bundle, answer, document):
    table = ranker.score_candidates(answer, document)
    token_rows = model_features.answer_token_features(bundle, answer, document)
    rows = [dict(row, head_vector=list(row['vector']) + token_summary(token_rows, row['start'], row['end']) + [row['risk']])
            for row in table['rows']]
    return dict(table, rows=rows), token_rows


def model_risk(vector, head):
    if len(vector) != len(FEATURE_NAMES):
        raise ValueError('ensemble head feature width mismatch')
    forest = head['model']
    if forest.get('link', 'logit') == 'logit':
        return predict_trees(forest, vector)
    total = forest['baseline']
    for tree in forest['trees']:
        index = 0
        while not tree[index]['leaf']:
            node = tree[index]
            index = node['l'] if vector[node['f']] <= node['t'] else node['r']
        total += tree[index]['v']
    return min(1.0, max(0.0, total))


def score_table(table, head, alpha, model_predictor=None):
    # Deterministic tree output depends only on this exact vector and head.
    # Reuse is bounded to THIS call, never by text, position or across requests.
    # Every original row and its original arithmetic/order are preserved.
    cache, rows = {}, []
    for row in table['rows']:
        key = tuple(row['head_vector'])
        m = cache.get(key)
        if m is None:
            m = model_predictor(row['head_vector']) if model_predictor is not None else model_risk(row['head_vector'], head)
            if len(cache) < SCORE_CACHE_LIMIT:
                cache[key] = m
        rows.append(dict(row, lexical_risk=row['risk'], model_risk=m,
                         risk=(1.0-alpha)*row['risk'] + alpha*m))
    return dict(table, rows=rows)


def decode(table, policy):
    if policy.get('conditional_recall') or policy.get('type_localization'):
        from . import selective_refinement
        adjusted = selective_refinement.apply(table, policy)
        return selective_refinement.localize(_decode(adjusted, policy), adjusted, policy)
    return _decode(table, policy)


def _decode(table, policy):
    """Same inclusive spans, greedy risk NMS and positive-margin per-type cuts.

    Secondary threshold is a val-selected conservative extra-span cutoff, not
    an acceptance-ID exception. No forced sentence splitting or relabeling.
    """
    if policy.get('decoder') in ('interval-evidence-v1', 'anchored-claims-v1', 'structured-evidence-v2', 'structured-evidence-v3', 'structured-independent-v4'):
        from .multispan import decode as joint_decode
        return joint_decode(table, policy)
    if table['gate_probability'] < policy['gate']:
        return []
    accepted = []
    for row in sorted(table['rows'], key=lambda r: (-r['risk'], r['start'], r['end'])):
        cut = policy['thresholds'][row['precision_type']] + policy['margin']
        if accepted:
            cut = max(cut, policy['secondary_threshold'])
        if row['risk'] < cut:
            continue
        if any(ranker.iou(row['start'], row['end'], r['start'], r['end']) > policy['nms_iou'] for r in accepted):
            continue
        accepted.append(row)
        if len(accepted) >= policy['max_spans']:
            break
    return [{'start': r['start'], 'end': r['end'], 'risk': round(r['risk'], 4),
             'type': r['precision_type'], 'confidence': round(r['risk'], 4)} for r in accepted]


def load_head(path=DEFAULT_HEAD, weights=None):
    from .model_score import HeadInvalid, HeadMissing
    path = Path(path)
    if not path.is_file():
        raise HeadMissing('CI-trained ensemble head is missing: ' + str(path))
    if path.is_symlink() or any(p.is_symlink() for p in path.parents):
        raise HeadInvalid('ensemble head must not be a symlink')
    try:
        head = json.loads(path.read_text(encoding='utf-8'))
        if (head['schema'] != SCHEMA or head['feature_schema_version'] != model_features.FEATURE_SCHEMA_VERSION
                or head['features'] != list(FEATURE_NAMES)):
            raise ValueError('feature schema/order mismatch; refit the head')
        if head['lexical_sha256'] != file_sha(Path(ranker.__file__).with_name('ranker_weights.json')):
            raise ValueError('lexical ensemble component changed')
        if head['precision_sha256'] != file_sha(Path(precision.__file__).with_name('precision_config.json')):
            raise ValueError('precision policy changed')
        if weights is not None and head['weights_sha256'] != model_features.weights_sha(weights):
            raise ValueError('encoder bundle SHA-256 mismatch (weights/config/tokenizer)')
        if not 0.0 < head['policy']['alpha'] < 1.0:
            raise ValueError('ensemble requires both lexical and model scores')
        if 'pair_verifier' in head:
            from .pair_verifier import verify_files
            verify_files(path, head['pair_verifier'])
        if 'conditional_recall' in head['policy'] or 'type_localization' in head['policy']:
            from .selective_refinement import validate
            validate(head['policy'])
        if set(head['policy']['thresholds']) != set(FAMILIES) or head['policy']['margin'] <= 0.0:
            raise ValueError('missing per-type thresholds or positive margin')
    except (OSError, ValueError, KeyError, TypeError) as error:
        raise HeadInvalid(str(error)) from error
    return head


class Predictor:
    paired = None
    model_predictor = None

    def __init__(self, weights, head_path=DEFAULT_HEAD):
        import os
        self._salt = os.urandom(16)
        self._recent = None
        self.head = load_head(head_path, weights)
        from . import share_calibration
        if share_calibration.FILE.is_file():
            curve = json.loads(share_calibration.FILE.read_text())
            if curve.get('contract_backend') != 'lexical' and (curve['weights_sha256'] != self.head['weights_sha256'] or curve['feature_schema_version'] != self.head['feature_schema_version']):
                from .model_score import HeadInvalid
                raise HeadInvalid('source-mixture curve encoder/feature schema mismatch')
        from .model_runtime import load_bundle
        self.bundle = load_bundle(weights)
        # Match the fitted deterministic CPU feature environment; avoid CPU
        # oversubscription for the small frozen encoder. No statistical change.
        if 'torch' in self.bundle:
            self.bundle['torch'].set_num_threads(1)
        if self.bundle['sha'] != self.head['weights_sha256']:
            from .model_score import HeadInvalid
            raise HeadInvalid('encoder changed during model loading')

        self.model_predictor = None
        if 'specialized-forests' in self.bundle.get('compiled_marker', {}).get('exact_accelerators', []):
            from .exact_forests import compile_forest
            self.model_predictor = compile_forest(self.head['model'])
            self.bundle['exact_lexical_predictor'] = compile_forest(ranker._model()['candidate'])
        self.paired = None
        if 'pair_verifier' in self.head:
            from .pair_verifier import Verifier
            source=self.bundle.get('source_encoder_sha256',self.bundle['sha'])
            self.paired=Verifier(head_path,self.head['pair_verifier'],source)

    def __call__(self, answer, document):
        import time
        start = time.perf_counter()
        from . import share_calibration
        from .answer_risk import attach
        from copy import deepcopy
        key = None
        # Only a single immutable-weight instance can reuse its previous numerical
        # decision. Never retain the caller's text, tokenizer IDs or mutable result.
        if (self.paired is None and isinstance(answer, str) and isinstance(document, str)
                and len(answer) + len(document) <= 100000):
            import hashlib
            key = tuple(hashlib.blake2b(x.encode('utf8'),key=self._salt,digest_size=32).digest()
                        for x in (answer,document))
            old = self._recent
            if old and old[0] == key:
                result = deepcopy(old[1])
                result['ai_share'], share_meta = share_calibration.estimate(answer,document)
                result['meta'].update(share_meta,elapsed_ms=int(1000*(time.perf_counter()-start)),
                                      inference_cache_hit=True)
                return attach(result)
        from .fast_features import feature_table as runtime_feature_table
        table, tokens = runtime_feature_table(self.bundle, answer or '', document or '')
        scored = precision.apply(score_table(table, self.head, self.head['policy']['alpha'], self.model_predictor), answer or '', document or '')
        paired_stats={}
        if self.paired is not None:
            scored,paired_stats=self.paired.apply(scored,answer or '',document or '')
        if self.head['policy'].get('decoder') in ('anchored-claims-v1', 'structured-evidence-v2', 'structured-evidence-v3', 'structured-independent-v4'):
            from .multispan import with_units
            scored = with_units(scored, answer or '')
        spans = decode(scored, self.head['policy'])
        # Ensemble confidence has a different distribution: do not reuse the
        # lexical PAVA. Apply only the matching empirical head calibration.
        calibration = self.head.get('span_calibration')
        if calibration:
            from .span_confidence import probability
            for span in spans:
                span['confidence'] = probability(span['risk'], calibration)
        from . import share_calibration
        ai_share, share_meta = share_calibration.estimate(answer, document)
        result = {'spans': spans, 'ai_share': ai_share,
                  'meta': {'backend': 'ensemble', 'answer_len': len(answer or ''), 'doc_len': len(document or ''),
                           'n_spans': len(spans), 'candidates': len(table['rows']), 'answer_tokens': len(tokens),
                           'feature_schema_version': model_features.FEATURE_SCHEMA_VERSION,
                           'weights_key': self.bundle['sha'][:16], 'elapsed_ms': int(1000*(time.perf_counter()-start)),
                           **share_meta, **({'paired_verifier':paired_stats}if self.paired is not None else {})}}
        result['meta']['inference_cache_hit'] = False
        if key is not None and all(set(s) <= {'start','end','type','risk','confidence'} for s in spans):
            self._recent = (key,deepcopy(result))
        return attach(result)


def verify_ensemble(answer, document, weights, head_path=DEFAULT_HEAD):
    from .model_runtime import ensemble_predictor
    return ensemble_predictor(weights, head_path)(answer, document)
