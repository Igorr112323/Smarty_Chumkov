"""Локальный ранкер кандидатов (чистый Python, без внешних зависимостей).

Default D1: fresh ranker на approved train и явно объявленных train-derived
microclaims; модель/пороги выбираются только по val. Ни question, ни legacy
v26 не подменяют чистый default. Исторический decoder сохранён для component
experiments; tools/train_detector_ranker.py воспроизводит поставленные веса.
"""

import json
import math
import re
from pathlib import Path

GATE = 0.50
THRESHOLD = 0.60
MAX_SPANS = 1
NMS_IOU = 0.10
FEATURE_COUNT = 37
PAIR_FEATURE_COUNT = 9
MODE_FEATURE_COUNT = 11
CUE_RE = re.compile(
    r"(считается|многие|некоторые|существует мнение|известно|по данным|по мнению|"
    r"по версии|утверждают|исследователи|по словам|согласно)",
    re.I,
)

NOINFO_RE = re.compile(
    r"(нет (информации|данных|сведений|прямого ответа)|"
    r"не (содержится|указано|упоминается|представлено|удалось найти)|"
    r"невозможно (определить|ответить|установить)|"
    r"отсутствует (информация|сведения)|"
    r"в (предоставленных|представленных) (документах|текстах))",
    re.I,
)

_WEIGHTS = None


def _model():
    global _WEIGHTS
    if _WEIGHTS is None:
        path = Path(__file__).resolve().with_name("ranker_weights.json")
        _WEIGHTS = json.loads(path.read_text(encoding="utf-8"))
    return _WEIGHTS


V26_FILE = "ranker_weights_v26.zlib"
_V26 = None


def _v26():
    """Модель v26 question-aware (52 признака, деревья) — если файл весов поставлен."""
    global _V26
    if _V26 is None:
        path = Path(__file__).resolve().with_name(V26_FILE)
        if not path.is_file():
            _V26 = {}
        else:
            from . import tree_model

            meta, models = tree_model.unpack(path.read_bytes())
            _V26 = dict(meta, models=models, trees=models["v26"]["trees"])
    return _V26


def v26_available():
    return bool(_v26().get("trees"))


def _v26_raw(payload, row):
    """Сырой логит: baseline + сумма листьев деревьев (обход по порогам)."""
    from . import tree_model

    return tree_model.predict(payload["models"]["v26"], row)


def _v26_risk(payload, question, answer, document, start, end, fragment, features37):
    from .question_features import question_features

    extra = question_features(question, answer, document, fragment, start)
    return sigmoid(_v26_raw(payload, list(features37) + extra))


def sigmoid(value):
    value = max(-30.0, min(30.0, value))
    if value < -30.0:
        return 0.0
    if value > 30.0:
        return 1.0
    return 1.0 / (1.0 + math.exp(-value))


def _logit(features, params, expected):
    if len(features) != expected or len(params["w"]) != expected:
        raise ValueError(f"ranker: ожидается {expected} признаков")
    total = params["b"]
    for value, weight, mean, scale in zip(features, params["w"], params["mu"], params["sd"]):
        total += weight * ((value - mean) / scale if scale else 0.0)
    return sigmoid(total)


def _grams(text, size=5):
    normalized = " " + re.sub(r"\s+", " ", (text or "").lower()) + " "
    return {normalized[i : i + size] for i in range(max(0, len(normalized) - size + 1))}


def features(text, start, end, answer, document, doc_tokens, doc_grams, *, answer_token_count=None, document_stems=None, document_lower=None):
    """Признаки кандидата: 16 базовых + 21 дополнительный (без query_text)."""
    from .module import STOPWORDS, feature_vector, stem, tokens

    base, support = feature_vector(
        text, len(answer), doc_tokens, None, document_stems, doc_grams, start, len(document)
    )
    toks = tokens(text)
    unique = {token.lower() for token in toks}
    missing = sum(1 for token in unique if token not in doc_tokens and stem(token) not in doc_tokens)
    five = _grams(text)
    covered_five = len(five & doc_grams) / len(five) if five else 0.0
    capitals = sum(1 for token in toks if token[:1].isupper())
    digits = sum(char.isdigit() for char in text)
    stop = sum(1 for token in unique if token in STOPWORDS) / len(unique) if unique else 0.0
    extra = [
        support,
        1.0 - support,
        len(unique) / max(1, len(toks)),
        math.log1p(len(toks)),
        math.log1p(len(text)),
        missing / max(1, len(unique)),
        capitals / max(1, len(toks)),
        digits / max(1, len(text)),
        stop,
        float(bool(NOINFO_RE.search(text))),
        float(text.strip().lower() in (document_lower if document_lower is not None else (document or "").lower())),
        covered_five,
        len(five & doc_grams),
        len(toks) / max(1, answer_token_count if answer_token_count is not None else len(tokens(answer))),
        (len(answer) - end - 1) / max(1, len(answer)),
        base[3],
        base[5],
        base[7],
        base[11],
        base[12],
        base[14],
    ]
    return base + extra


class FeatureContext:
    """Per-pair sufficient statistics; no global/user-text cache or truncation.

    The only position-dependent columns of features() are 14, 30 and 36.
    Repeated sentence text can share the other columns, without changing the
    feature order, fitted weights, thresholds, candidate universe or decoder.
    """
    def __init__(self, answer, document, context=None):
        from .module import document_context, tokens

        self.answer, self.document = answer, document
        self.context = context if context is not None else document_context(document)
        self.answer_token_count = len(tokens(answer))
        self.document_lower = document.lower()
        self.cache = {}

    def vector(self, text, start, end):
        values = self.cache.get(text)
        if values is None:
            values = features(text, 0, len(text) - 1, self.answer, self.document, self.context[0], self.context[2],
                              answer_token_count=self.answer_token_count, document_stems=self.context[1],
                              document_lower=self.document_lower)
            if len(self.cache) < 512 and len(text) <= 4096:
                self.cache[text] = values
        result = list(values)
        result[14] = result[36] = start / len(self.answer) if self.answer else 0.0
        result[30] = (len(self.answer) - end - 1) / max(1, len(self.answer))
        return result


def pair_features(rows, scores, answer):
    """Агрегаты по кандидатам для гейта пары.

    `rows` — либо словари с ключом `features` (рантайм), либо векторы признаков
    (обучение). Это одна и та же функция для train и inference.
    """
    vectors = [row["features"] if isinstance(row, dict) else row for row in rows]
    values = scores or [0.0]
    ordered = sorted(values)
    top3 = ordered[-min(3, len(ordered)) :]
    return [
        float(max(values)),
        float(sum(top3) / len(top3)),
        float(sum(value > 0.5 for value in values)),
        float(len(values)),
        float(sum(value > 0.2 for value in values)),
        float(sum(values) / len(values)),
        float(len(answer) > 500),
        max((row[28] for row in vectors), default=0.0),
        float(sum(1 for row in vectors if row[26] > 0.5)),
    ]


def iou(left_start, left_end, right_start, right_end):
    intersection = min(left_end, right_end) - max(left_start, right_start) + 1
    if intersection <= 0:
        return 0.0
    union = max(left_end, right_end) - min(left_start, right_start) + 1
    return intersection / union if union else 0.0


def mode_features(scored, answer, document):
    """Признаки выбора режима декодирования: global (RusHallu) или local (mFAVA)."""
    length = len(answer or "")
    local = [item for item in scored if not (item["start"] == 0 and item["end"] == length - 1)]
    whole = [item for item in scored if item["start"] == 0 and item["end"] == length - 1]
    probabilities = sorted((item["risk"] for item in local), reverse=True)
    cues = len(CUE_RE.findall(answer or ""))
    mean_length = sum(item["end"] - item["start"] + 1 for item in local) / len(local) if local else 0.0
    return [
        float(length),
        float(len(document or "")),
        float(len(scored)),
        float(len(local)),
        max(probabilities) if probabilities else 0.0,
        float(sum(value > 0.4 for value in probabilities)),
        float(sum(value > 0.5 for value in probabilities)),
        max((item["risk"] for item in whole), default=0.0),
        float(cues),
        cues / max(1.0, length / 1000.0),
        mean_length,
    ]


def score_candidates(answer, document, *, context=None, use_mode=True):
    """The actual fitted scorer/gates, separated from threshold/boundary decoding.

    Threshold selection consumes these SAME rows, not a surrogate model. No
    gold labels or split IDs are accepted by the runtime scorer.
    """
    from .module import document_context, sentence_spans
    from .claims import candidate_spans
    from .local_ranker import logistic, predict_trees

    weights = _model()
    if weights.get("schema") == "d1-ranker-v1":
        from .fresh_ranker import score_candidates as fresh_score
        return fresh_score(answer, document, weights, context)
    use_mode = use_mode and "mode" in weights and "local_hgb" in weights
    text = answer or ""
    if not text:
        return {"rows": [], "gate_probability": 0.0, "gate": 1.0, "config": {}, "local_mode": False}
    doc = document or ""
    context = context if context is not None else document_context(doc)
    feature_context = FeatureContext(text, doc, context)
    scored = []
    for start, end, fragment in candidate_spans(text):
        x = feature_context.vector(fragment, start, end)
        scored.append(
            {"start": start, "end": end, "text": fragment, "features": x}
        )
    local_mode = False
    if use_mode:
        for item in scored:
            item["risk"] = _logit(item["features"], weights["cand"], FEATURE_COUNT)
        mode_probability = logistic(mode_features(scored, text, doc), weights["mode"], MODE_FEATURE_COUNT)
        local_mode = mode_probability >= weights.get("mode_cut", 0.70)
    if local_mode:
        config = weights["local_config"]
        # A one-sentence claim is both "local" and the whole answer. Removing
        # it used to erase the only candidate carrying its number/entity
        # mismatch. Only suppress the synthetic whole of MULTIPLE sentences.
        if len(sentence_spans(text)) > 1:
            scored = [item for item in scored if not (item["start"] == 0 and item["end"] == len(text) - 1)]
        for item in scored:
            item["risk"] = predict_trees(weights["local_hgb"], item["features"])
        gate_probability = 1.0
        gate = -1.0
    else:
        for item in scored:
            item["risk"] = _logit(item["features"], weights["cand"], FEATURE_COUNT)
        config = weights.get("config", {})
        gate = config.get("gate", GATE)
        gate_probability = _logit(
            pair_features(scored, [item["risk"] for item in scored], text),
            weights["pair"],
            PAIR_FEATURE_COUNT,
        )
    return {"rows": scored, "gate_probability": gate_probability, "gate": gate,
            "config": config, "local_mode": local_mode}


def decode_candidates(table, *, gate=None, threshold=None, max_spans=None, nms_iou=None, collect_support=False,
                      type_thresholds=None, margin=0.0):
    """Pure product decoder, also used verbatim by the val sweep and trainer."""
    from .module import confidence, predict_type

    scored, config = table["rows"], table["config"]
    gate_probability = table["gate_probability"]
    gate = table["gate"] if gate is None else gate
    support_map = {(item["start"], item["end"]): item["features"][16] for item in scored}
    if not scored:
        return ([], {}) if collect_support else []
    if gate_probability < gate:
        return ([], support_map) if collect_support else []
    threshold = config.get("threshold", THRESHOLD) if threshold is None else threshold
    max_spans = config.get("max_spans", MAX_SPANS) if max_spans is None else max_spans
    nms_iou = config.get("nms_iou", NMS_IOU) if nms_iou is None else nms_iou
    order = sorted(range(len(scored)), key=lambda index: (-scored[index]["risk"], scored[index]["start"]))
    accepted = []
    for index in order:
        candidate = scored[index]
        if type_thresholds is None:
            if candidate['risk'] < threshold:
                break
        else:
            family = candidate.get('precision_type')
            if family not in type_thresholds:
                raise ValueError('missing decision threshold for precision type: ' + str(family))
            if candidate['risk'] < type_thresholds[family] + margin:
                # A later, lower-risk candidate of another type may still pass.
                # Per-type decisions must never use the scalar threshold break.
                continue
        if any(
            iou(candidate["start"], candidate["end"], other["start"], other["end"]) > nms_iou
            for other in accepted
        ):
            continue
        accepted.append(candidate)
        if len(accepted) >= max_spans:
            break
    result = []
    for item in accepted:
        result.append(
            {
                "start": item["start"],
                "end": item["end"],
                "risk": round(item["risk"], 4),
                "type": item.get("precision_type") or predict_type(item["text"], 0.0),
                "confidence": confidence(item["risk"]),
            }
        )
    if collect_support:
        return result, support_map
    return result


def rescore_table(table, family="ranker"):
    """Share the model path's existing lexical signal without loading a head.

    This is an explicitly val-selected interim score family, not a trained
    model-head prediction. Pair/mode probabilities remain the fitted ones.
    """
    if family == "ranker":
        return table
    if family != "shared_lexical":
        raise ValueError("unknown detector score family: " + str(family))
    from .module import score
    return {**table, "rows": [dict(item, risk=score(item["features"][:16])) for item in table["rows"]]}


_DECODER_CONFIG = None


def decoder_config():
    global _DECODER_CONFIG
    if _DECODER_CONFIG is None:
        path = Path(__file__).resolve().with_name("decoder_config.json")
        payload = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}
        _DECODER_CONFIG = payload.get("parameters", payload)
    return _DECODER_CONFIG


_TYPE_CONFIG = None


def type_config():
    global _TYPE_CONFIG
    if _TYPE_CONFIG is None:
        payload = json.loads(Path(__file__).with_name('type_thresholds.json').read_text(encoding='utf-8'))
        _TYPE_CONFIG = payload['parameters']
    return _TYPE_CONFIG


def select_spans(answer, document, gate=None, threshold=None, max_spans=None, nms_iou=None,
                 collect_support=False, question=None, context=None):
    """Default product scorer plus a separately val-selected operating point.

    Explicit arguments retain the historical no-mode two-stage decoder. The
    saved default operating point does not silently disable the fitted mode.
    """
    # A query must not silently reactivate historical v26 weights after the
    # clean document+answer ranker has replaced them.
    fresh_active = _model().get("schema") == "d1-ranker-v1"
    v26 = _v26() if question is not None and not fresh_active else {}
    if v26.get("trees") and question is not None:
        return _select_spans_v26(v26, answer, document, question, collect_support,
                                 gate, threshold, max_spans, nms_iou)
    explicit = any(value is not None for value in (gate, threshold, max_spans, nms_iou))
    saved = {} if explicit else decoder_config()
    table = rescore_table(score_candidates(answer, document, context=context, use_mode=not explicit and saved.get("mode_policy") != "global"), saved.get("score_family", "ranker"))
    if fresh_active and not explicit:
        from .precision import apply as precision_filter
        table = precision_filter(table, answer or '', document or '')
        from .multispan import lexical_config, decode as joint_decode, with_units
        joint = lexical_config()
        if joint is not None:
            from .span_confidence import probability
            spans = joint_decode(with_units(table, answer or ''), joint['policy'])
            for span in spans:
                span['confidence'] = probability(span['risk'], joint['span_calibration'])
            support = {(row['start'], row['end']): row['features'][16] for row in table['rows']}
            return (spans, support) if collect_support else spans
    gate = saved.get("gate", gate)
    if saved.get("gate_policy") == "none":
        gate = -1.0
    from . import boundaries
    boundary = {} if explicit else boundaries.config()
    policy = type_config() if fresh_active and not explicit else {}
    selected = decode_candidates(table, gate=gate, threshold=saved.get("threshold", threshold),
                                 max_spans=boundary.get("max_spans", saved.get("max_spans", max_spans)),
                                 nms_iou=saved.get("nms_iou", nms_iou), collect_support=collect_support,
                                 type_thresholds=policy.get("thresholds"), margin=policy.get("margin", 0.0))
    if explicit or not boundary:
        return selected
    options = {key: boundary[key] for key in ("snap_mode", "merge_gap_tokens", "min_tokens")}
    def finish(spans):
        spans = boundaries.apply(spans, answer, **options)
        if fresh_active:
            from .span_confidence import apply as calibrated_confidence
            spans = calibrated_confidence(spans)
        return spans
    if collect_support:
        spans, support = selected
        return finish(spans), support
    return finish(selected)


def _select_spans_v26(payload, answer, document, question, collect_support,
                      gate=None, threshold=None, max_spans=None, nms_iou=None):
    """Продуктовый путь v26: 52 признака (37 + 15 вопросных) и деревья вместо линейного скора.

    Декодер тот же, что в обучении: mode-гейт по локальной ветке v11, pair-гейт, порог,
    NMS и ограничение числа спанов берутся из конфигурации модели.
    """
    from . import tree_model
    from .module import candidate_spans, document_context, predict_type, confidence
    from .local_ranker import logistic

    text = answer or ""
    if not text:
        return ([], {}) if collect_support else []
    doc = document or ""
    context = document_context(doc)
    doc_tokens, doc_grams = context[0], context[2]
    config = payload.get("config") or {}
    local_config = payload.get("local_config") or {}
    gates = payload.get("gates") or {}
    cand_weights = gates.get("cand") or _model()["cand"]
    pair_weights = gates.get("pair") or _model()["pair"]
    mode_weights = gates.get("mode") or _model()["mode"]
    scored = []
    for start, end, fragment in candidate_spans(text):
        x = features(fragment, start, end, text, doc, doc_tokens, doc_grams)
        scored.append({"start": start, "end": end, "text": fragment, "features": x,
                       # risk_cand — база для mode- и pair-гейтов: в обучении они считались
                       # именно по 37-признаковому v11-скору, а не по скору v26
                       "risk_cand": _logit(x, cand_weights, FEATURE_COUNT),
                       "risk": _v26_risk(payload, question, text, doc, start, end, fragment, x)})
    # mode-гейт видит risk-скор v11: так он обучался (table["mode_prob"] считался по risk_cand)
    mode_scored = [dict(item, risk=item["risk_cand"]) for item in scored]
    mode_probability = logistic(mode_features(mode_scored, text, doc), mode_weights, MODE_FEATURE_COUNT)
    local_mode = mode_probability >= payload.get("mode_cut", 0.70)
    if local_mode:
        # Граница «целого ответа» — как в обученном декодере: end первого кандидата, а не len-1?
        # Да: код цикла брал rows[0]["end"], и это воспроизводится здесь намеренно, иначе спаны
        # local-режима разъезжаются с обучением.
        whole_end = scored[0]["end"] if scored else len(text) - 1
        pool = []
        for start, end, fragment in candidate_spans(text):
            if start == 0 and end == whole_end:
                continue
            x = features(fragment, start, end, text, doc, doc_tokens, doc_grams)
            pool.append({"start": start, "end": end, "text": fragment, "features": x,
                         "risk": sigmoid(tree_model.predict(payload["models"]["local"], x))})
        scored = pool
        gate_probability = 1.0
        gate = -1.0
        threshold = local_config.get("threshold", 0.3) if threshold is None else threshold
        max_spans = local_config.get("max_spans", 1) if max_spans is None else max_spans
        nms_iou = local_config.get("nms_iou", 0.1) if nms_iou is None else nms_iou
    else:
        gate = config.get("gate", 0.5) if gate is None else gate
        gate_probability = _logit(
            pair_features(scored, [item["risk_cand"] for item in scored], text),
            pair_weights,
            PAIR_FEATURE_COUNT,
        )
        threshold = config.get("threshold", 0.15) if threshold is None else threshold
        max_spans = config.get("max_spans", 2) if max_spans is None else max_spans
        nms_iou = config.get("nms_iou", 0.1) if nms_iou is None else nms_iou
    support_map = {(item["start"], item["end"]): item["features"][16] for item in scored}
    if not scored:
        return ([], {}) if collect_support else []
    if gate_probability < gate:
        return ([], support_map) if collect_support else []
    order = sorted(range(len(scored)), key=lambda index: (-scored[index]["risk"], scored[index]["start"]))
    accepted = []
    for index in order:
        if scored[index]["risk"] < threshold:
            break
        candidate = scored[index]
        if any(iou(candidate["start"], candidate["end"], other["start"], other["end"]) > nms_iou
               for other in accepted):
            continue
        accepted.append(candidate)
        if len(accepted) >= max_spans:
            break
    result = [{"start": item["start"], "end": item["end"], "risk": round(item["risk"], 4),
               "type": predict_type(item["text"], 0.0), "confidence": confidence(item["risk"])}
              for item in accepted]
    if collect_support:
        return result, support_map
    return result
