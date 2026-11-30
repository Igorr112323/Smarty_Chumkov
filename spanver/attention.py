"""Пять числовых признаков на токен ответа — в поставочном stdlib-бэкенде.

Зачем модуль
------------
Раньше три «признака внимания» (doc_attention_share, attention_entropy,
cos_proximity) существовали только в torch-ветке (`spanver/lexfeat.py`),
которая требует transformers и весов предобученной модели. В поставочном
пакете они не вычислялись вообще, то есть пункт ТЗ о признаках внимания был
закрыт только документацией.

Здесь те же три величины считаются на чистом Python, без torch и без сети,
по явно определённому ядру похожести. Это НЕ attention предобученного
трансформера — это распределение внимания токена ответа по токенам документа,
построенное по косинусу символьных n-грамм. Формулировка важна: числа реальные
и воспроизводимые, но их природа лексическая, и называть их «вниманием BERT»
нельзя.

Определения
-----------
Для токена ответа a:
  * сходство с токеном документа d: косинус множеств символьных триграмм;
  * берутся top-k токенов документа по этому сходству (k = TOP_K);
  * веса: softmax(sim / TEMPERATURE) по k выбранным плюс один «фоновый» слот
    с фиксированным сходством BACKGROUND_SIM (чтобы доля внимания на документ
    не была тождественно 1);
  * doc_attention_share — сумма весов по токенам документа (0..1);
  * attention_entropy — энтропия распределения по k+1 слотам, нормированная
    на log(k+1), то есть 0..1;
  * cos_proximity — взвешенный по вниманию косинус токена ответа к центроиду
    выбранных токенов документа (0..1);
  * doc_overlap — 1.0, если токен (или его стем) есть в документе, иначе 0.0;
  * uncertainty — 1.0, если рядом с токеном есть маркер неуверенности.

Публичный контракт
------------------
`token_attention(answer, document)` -> list[dict] с полями
`start, end, token, doc_attention_share, attention_entropy, cos_proximity,
doc_overlap, uncertainty`.

`span_attention(answer, document, start, end)` -> dict с mean/max по токенам
фрагмента (агрегация та же, что описана в README для модельного режима).

Сложность: O(len(answer_tokens) * TOP_K + индексация документа), поэтому
пригодна для 50 000 и 2 000 000 знаков.
"""

import math
from functools import lru_cache

from .module import (
    NEGATION_WORDS,
    TOKEN_RE,
    UNCERTAINTY_WORDS,
    marker_offsets,
    stem,
    tokens,
)

FEATURE_NAMES = (
    "doc_attention_share",
    "attention_entropy",
    "cos_proximity",
    "doc_overlap",
    "uncertainty",
)
TOP_K = 8
TEMPERATURE = 0.25
BACKGROUND_SIM = 0.0
NGRAM = 3
MAX_DOC_TOKENS = 40000


def char_ngrams(text, size=NGRAM):
    normalized = " " + (text or "").lower().strip() + " "
    if len(normalized) <= size:
        return frozenset([normalized]) if normalized.strip() else frozenset()
    return frozenset(normalized[index : index + size] for index in range(len(normalized) - size + 1))


def cosine(first, second):
    if not first or not second:
        return 0.0
    smaller, larger = (first, second) if len(first) <= len(second) else (second, first)
    shared = sum(1 for gram in smaller if gram in larger)
    if not shared:
        return 0.0
    return shared / math.sqrt(len(first) * len(second))


def centroid(vectors):
    """Центроид множества n-грамм: словарь грамм -> накопленный вес."""
    total = {}
    for weight, grams in vectors:
        if not grams:
            continue
        share = weight / len(grams)
        for gram in grams:
            total[gram] = total.get(gram, 0.0) + share
    return total


def cosine_to_dense(grams, dense):
    if not grams or not dense:
        return 0.0
    norm_dense = math.sqrt(sum(value * value for value in dense.values()))
    if not norm_dense:
        return 0.0
    shared = sum(dense[gram] for gram in grams if gram in dense)
    if not shared:
        return 0.0
    return min(1.0, shared / (math.sqrt(len(grams)) * norm_dense))


@lru_cache(maxsize=8)
def _document_index(document):
    """Индекс документа: токены, их n-граммы и обратный индекс грамма -> токены.

    Кэш на 8 документов: в типичном сценарии (страница веб-интерфейса, батч
    проверок одного документа) индекс строится один раз.
    """
    raw = tokens(document or "")
    if len(raw) > MAX_DOC_TOKENS:
        raw = raw[:MAX_DOC_TOKENS]
    lowered = [token.lower() for token in raw]
    grams = [char_ngrams(token) for token in lowered]
    inverted = {}
    for index, item in enumerate(grams):
        for gram in item:
            bucket = inverted.get(gram)
            if bucket is None:
                inverted[gram] = [index]
            elif len(bucket) < 64:
                bucket.append(index)
    stems = frozenset(stem(token) for token in lowered)
    return lowered, grams, inverted, stems, frozenset(lowered)


def _attention_row(answer_grams, doc_lowered, doc_grams, inverted):
    """Распределение внимания одного токена ответа по токенам документа."""
    if not answer_grams or not doc_grams:
        return 0.0, 0.0, 0.0
    scores = {}
    for gram in answer_grams:
        for index in inverted.get(gram, ()):  # ограничено при построении индекса
            scores[index] = scores.get(index, 0) + 1
    if not scores:
        return 0.0, 0.0, 0.0
    ranked = sorted(scores.items(), key=lambda item: (-item[1], item[0]))[:TOP_K]
    similarities = []
    for index, shared in ranked:
        denominator = math.sqrt(len(answer_grams) * max(1, len(doc_grams[index])))
        similarities.append(min(1.0, shared / denominator) if denominator else 0.0)
    exponent = [math.exp(value / TEMPERATURE) for value in similarities]
    exponent.append(math.exp(BACKGROUND_SIM / TEMPERATURE))
    total = sum(exponent)
    weights = [value / total for value in exponent]
    share = sum(weights[:-1])
    entropy = -sum(weight * math.log(weight) for weight in weights if weight > 0)
    normalizer = math.log(len(weights)) if len(weights) > 1 else 1.0
    row = 0.0
    for weight, grams in zip(weights[:-1], (doc_grams[index] for index, _ in ranked)):
        row += weight / max(1e-9, 1.0 - weights[-1])
        _ = grams
    dense = centroid(
        [(weight, doc_grams[index]) for weight, (index, _shared) in zip(weights[:-1], ranked)]
    )
    proximity = cosine_to_dense(answer_grams, dense)
    return share, (entropy / normalizer if normalizer else 0.0), proximity


def token_attention(answer, document):
    """Пять признаков на каждый токен ответа. Без torch, без сети."""
    text = answer or ""
    doc_lowered, doc_grams, inverted, doc_stems, doc_lower_set = _document_index(document or "")
    markers = marker_offsets(text, UNCERTAINTY_WORDS)
    _ = NEGATION_WORDS  # оставлены в модуле для совместимости с module.token_features
    rows = []
    for match in TOKEN_RE.finditer(text):
        token = match.group(0)
        start, end = match.span()
        lowered = token.lower()
        grams = char_ngrams(lowered)
        share, entropy, proximity = _attention_row(grams, doc_lowered, doc_grams, inverted)
        overlap = 1.0 if (lowered in doc_lower_set or stem(lowered) in doc_stems) else 0.0
        uncertain = 1.0 if any(left - 25 <= start <= right + 25 for left, right in markers) else 0.0
        rows.append(
            {
                "start": start,
                "end": end,
                "token": token,
                "doc_attention_share": round(share, 6),
                "attention_entropy": round(entropy, 6),
                "cos_proximity": round(proximity, 6),
                "doc_overlap": overlap,
                "uncertainty": uncertain,
            }
        )
    return rows


def span_attention(answer, document, start, end, rows=None):
    """Агрегация по фрагменту: mean и max каждого признака."""
    rows = token_attention(answer, document) if rows is None else rows
    inside = [row for row in rows if row["start"] >= start and row["end"] <= end + 1]
    if not inside:
        return {name: {"mean": 0.0, "max": 0.0} for name in FEATURE_NAMES}
    result = {}
    for name in FEATURE_NAMES:
        values = [row[name] for row in inside]
        result[name] = {
            "mean": round(sum(values) / len(values), 6),
            "max": round(max(values), 6),
        }
    return result


def attention_vector(aggregated):
    """10 чисел для головки: mean и max по пяти признакам, в порядке FEATURE_NAMES."""
    vector = []
    for name in FEATURE_NAMES:
        vector.append(aggregated[name]["mean"])
    for name in FEATURE_NAMES:
        vector.append(aggregated[name]["max"])
    return vector
