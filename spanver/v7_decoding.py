# SPDX-License-Identifier: MIT
# Original V7 decoder hypotheses; LICENSE-V7. No model, data or network IO.
"""Bounded span decoding candidates, to be selected on calibration C ONLY.

This is not a type classifier, CRF, trained span head, or product decoder.
The binary model has no per-type posterior: gold types must NEVER be used to
route predictions or choose per-type thresholds. All coordinates remain
inclusive Unicode slices of the unchanged answer.
"""
from itertools import product
from functools import lru_cache
import math
import re

from spanver.v7_token_labels import probability_spans

BASE_DECODER = {"pooling": "subword", "min_span_tokens": 1, "merge_gap_tokens": 0}
# The one-token candidate MUST remain: real number/entity errors can be short.
DECODER_GRID = tuple({"pooling": pooling, "min_span_tokens": length, "merge_gap_tokens": gap}
                     for pooling, length, gap in product(("subword", "word_mean"), (1, 2, 3), (0, 1)))
_SENTENCE_BREAK = re.compile(r"[\r\n.!?;:…]")


def policy_candidates(thresholds):
    """Full bounded C-grid, plus ONE explicit empty endpoint; no T adaptation."""
    return [{"threshold": threshold, "decoder": dict(config)}
            for config in DECODER_GRID for threshold in thresholds if threshold is not None] + [
                {"threshold": None, "decoder": dict(BASE_DECODER)}]


def _config(config):
    if isinstance(config,dict) and set(config)==set(BASE_DECODER)|set(_UNIT_KEYS):
        if (config["pooling"]!="word_mean" or config["merge_scope"] not in {"clause","sentence","paragraph"}
                or config["boundary_scope"] not in {"none","clause","sentence"}
                or type(config["merge_gap_tokens"]) is not int or not 0<=config["merge_gap_tokens"]<=8
                or type(config["min_span_tokens"]) is not int or not 1<=config["min_span_tokens"]<=20
                or type(config["max_span_tokens"]) is not int or not 1<=config["max_span_tokens"]<=256):
            raise ValueError("explicit bounded A-local clause/sentence postprocessing config required")
        return config
    if (not isinstance(config, dict) or set(config) != set(BASE_DECODER)
            or config["pooling"] not in {"subword", "word_mean"}
            or type(config["min_span_tokens"]) is not int or config["min_span_tokens"] < 1
            or type(config["merge_gap_tokens"]) is not int or not 0 <= config["merge_gap_tokens"] <= 1):
        raise ValueError("explicit pooling, positive contract-token minimum and zero/one-token merge gap required")
    return config


def _word_scores(answer, scored):
    """Unicode-character mean within each contractual \\S+ token.

    Max over overlapping byte-fallback pieces FIRST, then a character-weighted
    mean. No punctuation deletion, guessed word normalization or gold boundary
    snapping. The accepted decoder has already checked full nonspace coverage.
    """
    characters = [0.] * len(answer)
    for (start, end), probability in zip(scored["offsets"], scored["probabilities"]):
        for position in range(start, end):
            characters[position] = max(characters[position], probability)
    offsets, probabilities = [], []
    for word in re.finditer(r"\S+", answer):
        start, end = word.span()
        offsets.append((start, end))
        probabilities.append(math.fsum(characters[start:end]) / (end - start))
    return offsets, probabilities


def _merge(answer, spans, max_gap):
    if not max_gap:
        return spans  # Exact historical raw-run candidate is preserved.
    result = []
    for span in spans:
        if result:
            previous = result[-1]
            gap = answer[previous["end"] + 1:span["start"]]
            # A bounded negative gap may be included, but never a sentence/line
            # crossing or silently swallowed punctuation. Its cost enters C FPR.
            boundary = answer[previous["end"]] + gap + answer[span["start"]]
            if not _SENTENCE_BREAK.search(boundary) and len(re.findall(r"\S+", gap)) <= max_gap:
                previous["end"] = span["end"]
                previous["text"] = answer[previous["start"]:previous["end"] + 1]
                continue
        result.append(dict(span))
    return result


_UNIT_KEYS=("merge_scope","boundary_scope","max_span_tokens")
_UNIT_ENDINGS={
    "clause":re.compile(r"(?:[!?…]+|[.,;:](?=\s|$)|[—–](?=\s)|[\r\n]+)"),
    "sentence":re.compile(r"(?:[!?…]+|[.](?=\s|$)|[\r\n]+)"),
    "paragraph":re.compile(r"(?:\r?\n[ \t]*){2,}"),
}


@lru_cache(maxsize=32)
def word_offsets(answer):
    return tuple(match.span() for match in re.finditer(r"\S+",answer))


@lru_cache(maxsize=96)
def input_units(answer,scope):
    """Pure INPUT-derived approximate clauses/sentences; not a learned parser.

    No gold labels/boundaries or punctuation normalization. Decimal points not
    followed by whitespace are not sentence breaks. Paragraph mode explicitly
    permits sentence/line crossings but NEVER a blank-line crossing.
    """
    if scope not in _UNIT_ENDINGS:raise ValueError("explicit input-only unit scope required")
    result=[];start=0
    for boundary in _UNIT_ENDINGS[scope].finditer(answer):
        end=boundary.end()
        a=start
        while a<end and answer[a].isspace():a+=1
        b=end
        while b>a and answer[b-1].isspace():b-=1
        if a<b:result.append((a,b))
        start=end
    a=start;b=len(answer)
    while a<b and answer[a].isspace():a+=1
    while b>a and answer[b-1].isspace():b-=1
    if a<b:result.append((a,b))
    return tuple(result)


def postprocess_spans(answer,spans,config):
    """Merge BEFORE the minimum; every included negative gap costs C/T FPR.

    New candidates may bridge up to8negative words within a declared input
    unit, or snap to a whole input clause/sentence. A-derived size guard bounds
    NEW unions/expansions, not pre-existing long model predictions. Old3-key
    configs retain exact historical merge behavior, including min1/no merge.
    """
    _config(config)
    if "merge_scope" not in config:return _merge(answer,spans,config["merge_gap_tokens"])
    words=word_offsets(answer);cap=config["max_span_tokens"]
    def count(a,b):return sum(x<=b and y>a for x,y in words)
    result=[];units=input_units(answer,config["merge_scope"])
    for span in sorted(spans,key=lambda s:(s["start"],s["end"])):
        current=dict(span)
        if config["boundary_scope"]!="none":
            snap=[(a,b) for a,b in input_units(answer,config["boundary_scope"]) if a<=current["end"] and b>current["start"]]
            if snap:
                a,b=snap[0][0],snap[-1][1]-1
                if count(a,b)<=cap:current.update(start=a,end=b,text=answer[a:b+1])
        if result:
            previous=result[-1];a,b=previous["start"],max(previous["end"],current["end"])
            overlap=current["start"]<=previous["end"]+1
            gap=count(previous["end"]+1,current["start"]-1) if current["start"]>previous["end"]+1 else 0
            same_unit=any(x<=previous["start"] and y>current["end"] for x,y in units)
            if overlap or (same_unit and gap<=config["merge_gap_tokens"] and count(a,b)<=cap):
                previous.update(end=b,text=answer[a:b+1]);continue
        result.append(current)
    return result


def goldstyle_decoder_grid(rows_A):
    """Own-A ONLY size/minimum hypotheses; actual choice remains C-only.

    The complete old12-point grid stays as short-error controls. Nothing is
    estimated from global551, C/T histograms, or an outer refit's A for inner-A.
    """
    from spanver.v7_span_style import span_statistics
    stats=span_statistics(rows_A)["all"]["word_tokens_touched"]
    if any(r.get("split")!="train" for r in rows_A) or not stats["count"]:
        raise ValueError("nonempty own-A TRAIN span-style population required")
    cap=max(32,min(256,math.ceil(stats["quantiles"]["p95"])))
    minimum=max(3,min(20,math.floor(stats["quantiles"]["p25"]/2)))
    lengths=sorted({3,6,10,minimum});configs=[dict(c) for c in DECODER_GRID]
    for scope,gap,length in product(("clause","sentence","paragraph"),(4,8),lengths):
        configs.append({"pooling":"word_mean","min_span_tokens":length,"merge_gap_tokens":gap,
                        "merge_scope":scope,"boundary_scope":"none","max_span_tokens":cap})
    for boundary,length in product(("clause","sentence"),lengths):
        configs.append({"pooling":"word_mean","min_span_tokens":length,"merge_gap_tokens":0,
                        "merge_scope":boundary,"boundary_scope":boundary,"max_span_tokens":cap})
    return tuple(configs),{"fit_population":"own-A only","gold_span_words":stats,
        "input_unit_size_cap_words":cap,"A_p25_half_minimum_candidate":minimum,
        "candidate_count":len(configs),"raw_min1_candidate_preserved":True,
        "per_type_thresholds":False,"C_T_or_global551_used_for_style_fit":False}


def decode_policy(answer, scored, policy):
    config = _config(policy["decoder"])
    threshold = policy["threshold"]
    if threshold is None:
        return []
    offsets, probabilities = scored["offsets"], scored["probabilities"]
    n = len(offsets)
    # Reuse accepted offset/probability/coverage validation and raw decoding.
    spans = probability_spans(answer, offsets, [1] * n, [1] * n, probabilities, threshold=threshold)
    if config["pooling"] == "word_mean":
        offsets, probabilities = _word_scores(answer, scored)
        n = len(offsets)
        spans = probability_spans(answer, offsets, [1] * n, [1] * n, probabilities, threshold=threshold)
    spans = postprocess_spans(answer,spans,config)
    words = word_offsets(answer)
    # Minimum length is evaluated AFTER merging. No expansion to gold spans,
    # no type-specific rescue of a filtered short error using its true label.
    return [span for span in spans if sum(a <= span["end"] and b > span["start"] for a, b in words)
            >= config["min_span_tokens"]]
