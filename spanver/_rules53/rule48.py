from . import rule43b  # noqa: E402

from . import rule44  # noqa: E402

from . import rule47  # noqa: E402

VETO_THRESHOLD = 0.14

T_WHOLE = 0.82

P_THRESHOLD = 0.70

PAD = 0

T_LOC = 0.805

T_LOW = None

SCORE_MODE = "comp"

MAX_SPANS = 1

T_SPAN = 0.30

ADD_FRAC = rule43b.ADD_FRAC

ADD_MIN_NUMS = rule43b.ADD_MIN_NUMS

class DocScore(rule44.DocScore):
    """Same deterministic wu scorer as tools.rule42.unsupported_share."""

def pshare_of(spans, answer):
    """Character coverage of the answer by the union of product spans (0..1)."""
    return rule47.pshare_of(spans, answer)

def sentence_score(score, document, text, doc_numbers):
    """Composite sentence score: wu minus 0.10 if the sentence has a number absent from the document."""
    return rule47.sentence_score(score, document, text, doc_numbers)

def hard_mismatch(score, document, text, doc_numbers):
    """Hard mismatch with the document: foreign number or flipped negation vs top-2 window."""
    return rule47.hard_mismatch(score, document, text, doc_numbers)

def apply_padding(coords, alen, pad):
    return rule47.apply_padding(coords, alen, pad)

def span_weight(sents, start, end):
    """w_sent(s): max score among C1 sentences intersecting s (0 if none)."""
    best = 0.0
    for s in sents:
        if rule44.overlaps(dict(start=s["l"], end=s["r"]), dict(start=start, end=end)):
            if s["score"] > best:
                best = s["score"]
    return best

def _keep65(sents, prod, threshold):
    """Filter using the exact threshold on ordered, disjoint C1 intervals."""
    if threshold <= 0:
        return prod
    left = []
    right = []
    for row in sents:
        if row["score"] >= threshold:
            left.append(row["l"])
            right.append(row["r"])
    if not left:
        return []
    from bisect import bisect_left
    kept = []
    for item in prod:
        a, b = int(item["start"]), int(item["end"])
        i = bisect_left(right, a)
        if a <= b and i < len(left) and left[i] <= b:
            kept.append(item)
    return kept

def transform(spans, answer, document, veto=VETO_THRESHOLD, t_whole=T_WHOLE,
              p_threshold=P_THRESHOLD, t_loc=T_LOC, t_low=T_LOW, max_spans=MAX_SPANS,
              score_mode=SCORE_MODE, pad=PAD, t_span=T_SPAN):
    """Series 43b gate + extent/pshare expansion + span veto (t_span) + composite sentence
    localisation + padding. Whole-answer expansions are never touched by the span veto."""
    if not spans:
        if rule43b.add_side_fires(answer, document, ADD_FRAC, ADD_MIN_NUMS):
            span = rule43b.add_side_span(answer)
            if span is not None:
                return [span]
        return []
    score = DocScore(document)
    u = score.wu(answer)
    if u < veto:
        return []
    whole = (u >= t_whole) or (p_threshold is not None and pshare_of(spans, answer) >= p_threshold)
    if whole:
        expanded = rule44.whole_span_from_product(spans, answer)
        if expanded is not None:
            if pad:
                coords = apply_padding([(int(expanded["start"]), int(expanded["end"]))], len(answer), pad)
                if coords != [(int(expanded["start"]), int(expanded["end"]))]:
                    expanded["start"], expanded["end"] = coords[0][0], (coords[-1][1] if len(coords) == 1
                                                                        else expanded["end"])
            return [expanded]
    doc_nums = rule43b.numbers(document)
    sents = []
    values = {}
    for (l, r, text) in rule44.answer_sentences(answer):
        v = values.get(text)
        if v is None:
            v = sentence_score(score, document, text, doc_nums)
            if score_mode == "pure":
                v = score.wu(text)
            if len(values) < 2048 and len(text) <= 2048:
                values[text] = v
        sents.append(dict(l=l, r=r, score=v))
    # --- precision: span veto on product spans (point-localisation branch only) ---
    prod = [dict(s) for s in spans]
    if t_span is not None:
        prod = _keep65(sents, prod, t_span)
    # --- candidates: sentences passing t_loc (and t_span if set) ---
    cands = []
    for s in sents:
        ok = s["score"] >= t_loc
        if not ok and t_low is not None and s["score"] >= t_low and s["score"] < t_loc:
            text = answer[s["l"]:s["r"] + 1]
            if hard_mismatch(score, document, text, doc_nums):
                ok = True
        if ok and (t_span is None or s["score"] >= t_span):
            cands.append(s)
    if max_spans == 1:
        if cands:
            cands = [min(cands, key=lambda x: (-x["score"], x["l"], x["r"]))]
    else:
        cands.sort(key=lambda x: (-x["score"], x["l"], x["r"]))
    seen = set()
    uniq = []
    for cd in cands:
        key = (cd["l"], cd["r"])
        if key in seen:
            continue
        seen.add(key)
        uniq.append(cd)
    chosen = []
    lp = [(int(p["start"]), int(p["end"])) for p in prod]
    for cd in uniq[:max_spans]:
        c2 = (cd["l"], cd["r"])
        if any(rule44.overlaps(dict(start=c2[0], end=c2[1]), dict(start=s[0], end=s[1])) for s in lp):
            continue
        if any(rule44.overlaps(dict(start=c2[0], end=c2[1]), dict(start=s[0], end=s[1])) for s in chosen):
            continue
        chosen.append(c2)
    if prod:
        attrs = rule44.top_risk_span(prod)
    else:
        attrs = dict(risk=0.5, type="unsupported_addition", confidence=0.5)
    items = [dict(s) for s in prod]
    for l, r in chosen:
        items.append(dict(start=l, end=r, risk=attrs["risk"], type=attrs["type"],
                          confidence=attrs["confidence"]))
    if not items:
        return []
    if not pad:
        return items
    merged = {}
    for it in items:
        a, b = int(it["start"]), int(it["end"])
        if not (a == 0 and b == len(answer) - 1):
            a, b = max(0, a - pad), min(len(answer) - 1, b + pad)
        key = (a, b)
        if key not in merged or float(it.get("risk", 0.0)) > float(merged[key].get("risk", 0.0)):
            merged[key] = dict(it, start=a, end=b)
    return sorted(merged.values(), key=lambda s: (-float(s.get("risk", 0.0)), int(s["start"]), int(s["end"])))

