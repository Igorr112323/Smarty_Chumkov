"""D1 scratch-trained claim ranker; stdlib inference, no legacy fitted weights.

Feature/risk caches are per input pair, bounded, and position-independent by
construction. Every candidate is still decoded; there is no text truncation.
"""
from .claim_evidence import EvidenceContext, FEATURE_NAMES as EVIDENCE_NAMES
from .claims import candidate_spans
from .local_ranker import predict_trees, logistic
import heapq
import math

SCHEMA = 'd1-ranker-v1'
# Remove position columns and two always-zero legacy columns (lowercased
# capitals; five-grams intersected with FOUR-grams). Refit all remaining weights.
BASE_COLUMNS = tuple(i for i in range(37) if i not in (14, 22, 27, 28, 30, 36))
FEATURE_NAMES = tuple('lexical_' + str(i) for i in BASE_COLUMNS) + EVIDENCE_NAMES
PAIR_FEATURE_NAMES = ('max_risk', 'mean_top3_risk', 'mean_risk', 'fraction_above_half', 'fraction_above_fifth',
                      'log_candidates', 'whole_risk', 'local_max_risk', 'log_answer_chars', 'log_document_chars',
                      'answer_document_ratio', 'no_information_language', 'whole_candidate_available') + tuple('answer_' + name for name in FEATURE_NAMES)


def predict_candidate(model, vector):
    kind = model.get('kind', 'hgb')
    if kind == 'linear':
        return logistic(vector, model['params'], len(FEATURE_NAMES))
    if kind == 'hgb':
        return predict_trees(model, vector)
    raise ValueError('unknown fresh candidate model kind')


def pair_features(rows, answer, document):
    from .ranker import NOINFO_RE
    scores = [row['risk'] for row in rows]
    top = heapq.nlargest(3, scores) or [0.0]
    whole = next((row for row in rows if row['start'] == 0 and row['end'] == len(answer)-1), None)
    if whole:
        vector = whole['vector']
    else:
        # Long inputs have no synthetic whole candidate. Aggregate ALL rows,
        # never run the marker-window tokenizer quadratically on 2M characters.
        vector = [sum(row['vector'][i] for row in rows) / max(1, len(rows)) for i in range(len(FEATURE_NAMES))]
    return [max(scores, default=0.0), sum(top)/len(top), sum(scores)/max(1, len(scores)),
            sum(score >= .5 for score in scores)/max(1, len(scores)), sum(score >= .2 for score in scores)/max(1, len(scores)),
            math.log1p(len(rows)), whole['risk'] if whole else 0.0,
            max((row['risk'] for row in rows if row is not whole), default=0.0),
            math.log1p(len(answer)), math.log1p(len(document)), len(answer)/max(1, len(document)),
            float(bool(NOINFO_RE.search(answer))), float(whole is not None)] + list(vector)


class Context:
    def __init__(self, answer, document, context=None):
        from .ranker import FeatureContext
        self.answer = answer or ''
        self.lexical = FeatureContext(self.answer, document or '', context)
        self.evidence = EvidenceContext(document or '', self.answer)
        self.cache = {}

    def vector(self, fragment, start, end):
        if fragment in self.cache:
            return self.cache[fragment]
        legacy = self.lexical.vector(fragment, start, end)
        legacy[13] = float(len(fragment) == len(self.answer))
        # None of the selected features depends on start/end. This invariant
        # permits exact risk reuse for repeated sentences even in 2M answers.
        vector = [legacy[i] for i in BASE_COLUMNS] + self.evidence.features(fragment)
        value = (vector, legacy[16])
        if len(self.cache) < 512 and len(fragment) <= 4096:
            self.cache[fragment] = value
        return value


def score_candidates(answer, document, weights, context=None):
    if weights.get('schema') != SCHEMA or weights.get('features') != list(FEATURE_NAMES):
        raise ValueError('fresh ranker schema/feature order mismatch')
    text = answer or ''
    feature_context = Context(text, document or '', context)
    rows, risks = [], {}
    for start, end, fragment in candidate_spans(text):
        cached = risks.get(fragment)
        if cached is None:
            vector, support = feature_context.vector(fragment, start, end)
            if len(vector) != len(FEATURE_NAMES):
                raise ValueError('fresh ranker feature width mismatch')
            risk = predict_candidate(weights['candidate'], vector)
            # Decoder consumes support at the legacy index 16; no fabricated
            # model-derived channels or calibration metadata are provided.
            compatibility = [0.0] * 17
            compatibility[16] = support
            cached = (risk, compatibility, vector)
            if len(risks) < 512 and len(fragment) <= 4096:
                risks[fragment] = cached
        risk, compatibility, vector = cached
        rows.append({'start': start, 'end': end, 'text': fragment, 'risk': risk, 'features': compatibility, 'vector': vector})
    gate_probability = logistic(pair_features(rows, text, document or ''), weights['pair'], len(PAIR_FEATURE_NAMES)) if 'pair' in weights else 1.0
    return {'rows': rows, 'gate_probability': gate_probability, 'gate': weights.get('config', {}).get('gate', .5),
            'config': weights.get('config', {'max_spans': 1, 'nms_iou': .1}), 'local_mode': False}
