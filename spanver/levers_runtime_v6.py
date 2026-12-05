"""Frozen research-only V6 lexical/five-token-channel candidate inference.

Not the product default, not confidence-calibrated and not speed/held accepted.
Baseline feature/cache semantics stay intact; new lexical feature families
change the lexical forest (90% at alpha=.1), not the five required channels.
"""
import hashlib
import json
from pathlib import Path

from . import ensemble, fast_features, fresh_ranker, lexical_v6, model_features, model_runtime, multispan, precision
from .exact_forests import compile_forest
from .local_ranker import logistic

SCHEMA = 'v6-frozen-lexical-token-research-candidate-v1'
ROOT = Path(__file__).resolve().parent.parent


def regular(path):
    path = Path(path)
    if path.is_symlink() or any(p.is_symlink() for p in path.parents) or not path.is_file() or path.stat().st_nlink != 1:
        raise ValueError('research candidate requires regular nonlinked files/parents')
    return path


def digest(path):
    return hashlib.sha256(regular(path).read_bytes()).hexdigest()


def score_table(table, answer, document, idf, families, models, *, predictors=None):
    """Pure full-table route; does not fit, filter candidates early or cache text."""
    lp, hp = predictors or (compile_forest(models['lexical']), compile_forest(models['head']))
    context = lexical_v6.Context(answer, document, idf)
    columns = lexical_v6.columns(families)
    rows = []
    for row in table['rows']:
        feature = context.vector(row['text'], row['start'], row['end']) if columns else []
        lexical = lp(list(row['vector']) + [feature[i] for i in columns])
        head_vector = list(row['head_vector'])
        if len(head_vector) != len(ensemble.FEATURE_NAMES):
            raise ValueError('five-channel runtime vector width differs')
        head_vector[-1] = lexical
        rows.append(dict(row, risk=lexical, head_vector=head_vector))
    gate = logistic(fresh_ranker.pair_features(rows, answer, document), models['gate'], len(fresh_ranker.PAIR_FEATURE_NAMES))
    refreshed = dict(table, rows=rows, gate_probability=gate)
    scored = ensemble.score_table(refreshed, {'model': models['head']}, .1, hp)
    scored = precision.apply(scored, answer, document)
    return multispan.with_units(scored, answer)


class Predictor:
    def __init__(self, directory, weights):
        folder = Path(directory)
        self.manifest = json.loads(regular(folder / 'candidate.json').read_text(encoding='utf-8'))
        m = self.manifest
        if (m.get('schema') != SCHEMA or m.get('runtime_promoted') is not False or m.get('held_opened') is not False
                or m.get('head_features') != list(ensemble.FEATURE_NAMES) or m.get('extra_lexical_schema') != lexical_v6.SCHEMA
                or m.get('policy', {}).get('alpha') != .1 or set(m.get('files_sha256', {})) != {'models.json', 'idf.json'}
                or not {'spanver/lexical_v6.py', 'spanver/levers_runtime_v6.py', 'spanver/model_features.py',
                        'spanver/fresh_ranker.py', 'spanver/claims.py', 'spanver/ensemble.py',
                        'spanver/fast_features.py', 'spanver/precision.py', 'spanver/multispan.py'} <= set(m.get('feature_source_sha256', {}))):
            raise ValueError('invalid frozen V6 research candidate scope/schema')
        for name, expected in m['files_sha256'].items():
            if digest(folder / name) != expected:
                raise ValueError('frozen research model/IDF SHA differs')
        for name, expected in m['feature_source_sha256'].items():
            rel = Path(name)
            if rel.is_absolute() or '..' in rel.parts or not rel.parts or rel.parts[0] != 'spanver':
                raise ValueError('invalid runtime feature source path')
            if digest(ROOT / rel) != expected:
                raise ValueError('frozen research inference source changed: ' + name)
        if digest(ROOT / 'spanver/ranker_weights.json') != m['baseline_lexical_sha256']:
            raise ValueError('baseline cache extractor lexical component changed')
        if model_features.weights_sha(weights) != m['encoder_sha256']:
            raise ValueError('frozen research encoder differs')
        self.models = json.loads(regular(folder / 'models.json').read_text(encoding='utf-8'))
        self.idf = json.loads(regular(folder / 'idf.json').read_text(encoding='utf-8'))
        self.families = m['families']
        cols = lexical_v6.columns(self.families)
        if (self.models['lexical'].get('n_features') != len(fresh_ranker.FEATURE_NAMES) + len(cols)
                or self.models['head'].get('n_features') != len(ensemble.FEATURE_NAMES)):
            raise ValueError('frozen lexical/head forest feature width differs')
        self.predictors = compile_forest(self.models['lexical']), compile_forest(self.models['head'])
        self.bundle = model_runtime.load_bundle(weights)
        if self.bundle['sha'] != m['encoder_sha256']:
            raise ValueError('research encoder changed during loading')
        if 'torch' in self.bundle:
            self.bundle['torch'].set_num_threads(1)
            self.bundle['torch'].use_deterministic_algorithms(True)

    def __call__(self, answer, document):
        table, tokens = fast_features.feature_table(self.bundle, answer, document)
        if tokens and any(len(row['values']) != 5 for row in tokens):
            raise ValueError('all original encoder tokens must receive five real channels')
        scored = score_table(table, answer, document, self.idf, self.families, self.models, predictors=self.predictors)
        return ensemble.decode(scored, self.manifest['policy'])
