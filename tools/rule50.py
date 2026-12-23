"""Series 50: extension-precision wave selecting the span-veto working point t_span = 0.35
over rule48 (tools/rule50.py).

Champion of the series is rule 48 (held-351 after ten measurements, all disclosed in
docs/reports/release50/README.md): fragments coverage 0.4756, tokens 0.4848/0.3756, answers
0.6472/0.3140. Wave 49 (independent second veto) was an honest negative and was rejected.

Wave-50 levers (selected on open slices only, see docs/reports/release50/plan.md):
  L1  extension-precision trigger grid (families OR/AND/wgate/short/pgate over t_whole and
      p_share, 128 configs): tightening the "whole-answer" expansion cuts false spans but
      loses more true spans than false ones (e.g. t_whole 0.85 & pshare 0.80 suppresses 27
      pairs and removes 86 FP tokens at the cost of 243 TP tokens on g3) -- every trigger
      variant violates the champion-protection constraint "no contract row below rule48 on
      both open slices". Honest negative for the main lever.
  L2  clause narrowing (narrow margin grid) in bundle with the triggers and t_span: never
      feasible (narrowing drops coverage below the champion). Honest negative.
  U1  lesson of wave 49 registered as a rule: diagnostic configurations never enter the
      selection even when their criterion is higher.
  U2  lesson of wave 49 registered as a rule: the span veto must stay active within
      [0.25, 0.45]; without it answers FPR flies up (wave 49: 0.3961 held vs 0.3140).

Chosen configuration (differs coordinate-wise from tools/rule48.py on 2 open pairs, both
g3 negatives: sber000511 product span (80,192) with w_sent 0.3125, sber000557 product span
(37,77) with w_sent 0.3000 -- pure false flags removed, no TP lost anywhere):
  everything equal to rule48 (veto wu < 0.14; add side = 43b; u >= 0.82 or pshare >= 0.70 ->
  whole-answer expansion untouched by the span veto; composite sentence localisation
  t_loc = 0.805, max_spans = 1, pad = 0), except the span-veto working point
  t_span = 0.30 -> 0.35. On open slices: val rows identical to rule48; g3 improves on all
  five contract rows (coverage 0.5726 -> 0.5751, tokens 0.5961/0.3477 -> 0.5968/0.3462,
  answers 0.6561/0.2865 -> 0.6591/0.2809). D1 = 4/5 (better than the champion's 3/5).

Contract rows (hard constraints): fragments coverage F1, tokens F1/FPR, answers F1/FPR.
Reference-only rows (not used in selection): 1:1 coverage, strict IoU >= 0.5.

Modes:
  open  measure baseline, 42b, 43b, 44, 46, 47, 48 and the 50 rule on the two open slices
  dry   same, writing the evidence JSON file
  once  reconstruct held-351 in memory from the pinned git blob, verify digests, measure once,
        write only aggregate counters.
"""
import argparse
import datetime
import hashlib
import json
import sys
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools import rule42  # noqa: E402
from tools import rule42b  # noqa: E402
from tools import rule43b  # noqa: E402
from tools import rule44  # noqa: E402
from tools import rule46  # noqa: E402
from tools import rule47  # noqa: E402
from tools import rule48  # noqa: E402

VETO_THRESHOLD = 0.14
T_WHOLE = 0.82
P_THRESHOLD = 0.70
PAD = 0
T_LOC = 0.805
T_LOW = None
SCORE_MODE = "comp"
MAX_SPANS = 1
WEIGHT_NUM = 0.10
T_SPAN = 0.35
ADD_FRAC = rule43b.ADD_FRAC
ADD_MIN_NUMS = rule43b.ADD_MIN_NUMS
PACKAGE_SHA = rule42.PACKAGE_SHA
METHOD_ID = "series50-extension-precision-tspan-035-v1"


def now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


def sha(content_bytes):
    return hashlib.sha256(content_bytes).hexdigest()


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


def ranking_sentences(score, answer, document, t_loc=T_LOC, t_low=T_LOW, max_spans=MAX_SPANS,
                      score_mode=SCORE_MODE):
    return rule47.ranking_sentences(score, answer, document, t_loc=t_loc, t_low=t_low,
                                    max_spans=max_spans, score_mode=score_mode)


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


def transform(spans, answer, document, veto=VETO_THRESHOLD, t_whole=T_WHOLE,
              p_threshold=P_THRESHOLD, t_loc=T_LOC, t_low=T_LOW, max_spans=MAX_SPANS,
              score_mode=SCORE_MODE, pad=PAD, t_span=T_SPAN):
    """Series 43b gate + extent/pshare expansion + span veto (t_span = 0.35) + composite
    sentence localisation + padding. Whole-answer expansions are never touched by the span
    veto (as in rule47/48)."""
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
    for (l, r, text) in rule44.answer_sentences(answer):
        v = sentence_score(score, document, text, doc_nums)
        if score_mode == "pure":
            v = score.wu(text)
        sents.append(dict(l=l, r=r, score=v))
    # --- precision: span veto on product spans (point-localisation branch only) ---
    prod = [dict(s) for s in spans]
    if t_span is not None:
        prod = [s for s in prod
                if span_weight(sents, int(s["start"]), int(s["end"])) >= t_span]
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


def transform_48(spans, answer, document):
    return rule48.transform(spans, answer, document)


def transform_47(spans, answer, document):
    return rule47.transform(spans, answer, document)


def transform_46(spans, answer, document):
    return rule46.transform(spans, answer, document)


def transform_44(spans, answer, document):
    return rule44.transform(spans, answer, document)


def transform_43b(spans, answer, document):
    return rule43b.transform(spans, answer, document)


def transform_42b(spans, answer, document):
    return rule42b.transform(spans, answer, document)


def raw_predictor_for(verify):
    return rule42.raw_predictor_for(verify)


def load_open_rows():
    return rule42.load_open_rows()


def load_held_rows():
    return rule42.load_held_rows()


def measure(rows, raw_predictor, label):
    """One pass over rows: baseline and references 42b/43b/44/46/47/48 plus the 50 rule; counters only."""
    import tools.rule39 as r39
    cache = {}

    def raw(pair):
        spans = raw_predictor(pair)
        cache[pair["pair_id"]] = spans
        return spans

    def cached(pair):
        spans = cache.get(pair["pair_id"])
        if spans is None:
            spans = raw(pair)
        return spans

    def ruled(pair):
        return transform(cached(pair), pair["model_output"], pair["document_text"])

    def ruled48(pair):
        return transform_48(cached(pair), pair["model_output"], pair["document_text"])

    def ruled47(pair):
        return transform_47(cached(pair), pair["model_output"], pair["document_text"])

    def ruled46(pair):
        return transform_46(cached(pair), pair["model_output"], pair["document_text"])

    def ruled44(pair):
        return transform_44(cached(pair), pair["model_output"], pair["document_text"])

    def ruled43(pair):
        return transform_43b(cached(pair), pair["model_output"], pair["document_text"])

    def ruled42(pair):
        return transform_42b(cached(pair), pair["model_output"], pair["document_text"])

    def verdicts(m):
        return {k: r39.verdict(m, k) for k in ("span_coverage", "span_coverage_1to1", "span_strict")}

    baseline = r39.metrics(rows, raw)
    ruled_res = r39.metrics(rows, ruled)
    ref42 = r39.metrics(rows, ruled42)
    ref43 = r39.metrics(rows, ruled43)
    ref44 = r39.metrics(rows, ruled44)
    ref46 = r39.metrics(rows, ruled46)
    ref47 = r39.metrics(rows, ruled47)
    ref48 = r39.metrics(rows, ruled48)
    return dict(label=label, n_pairs=len(rows), baseline=baseline, rule=ruled_res,
                ref42b=ref42, ref43b=ref43, ref44=ref44, ref46=ref46, ref47=ref47, ref48=ref48,
                baseline_verdicts=verdicts(baseline), rule_verdicts=verdicts(ruled_res),
                ref48_verdicts=verdicts(ref48))


def summarize_block(m):
    return dict(
        cov=dict(tp=m["span_coverage"]["tp"], fp=m["span_coverage"]["fp"], fn=m["span_coverage"]["fn"],
                 f1=m["span_coverage"]["f1"]),
        cov1to1=dict(tp=m["span_coverage_1to1"]["tp"], fp=m["span_coverage_1to1"]["fp"],
                     fn=m["span_coverage_1to1"]["fn"], f1=m["span_coverage_1to1"]["f1"]),
        strict=dict(tp=m["span_strict"]["tp"], fp=m["span_strict"]["fp"], fn=m["span_strict"]["fn"],
                    f1=m["span_strict"]["f1"]),
        tok=dict(tp=m["token_level"]["tp"], fp=m["token_level"]["fp"], fn=m["token_level"]["fn"],
                 tn=m["token_level"]["tn"], f1=m["token_level"]["f1"], fpr=m["token_level"]["fpr"]),
        ans=dict(tp=m["pair_existence"]["tp"], fp=m["pair_existence"]["fp"], fn=m["pair_existence"]["fn"],
                 tn=m["pair_existence"]["tn"], f1=m["pair_existence"]["f1"], fpr=m["pair_existence"]["fpr"]))


def summarize(res):
    out = {}
    for key in ("baseline", "rule", "ref42b", "ref43b", "ref44", "ref46", "ref47", "ref48"):
        out[key] = summarize_block(res[key])
    return out


def print_result(res):
    for label, m in ((f'{res["label"]:6s} base', res["baseline"]),
                     (f'{res["label"]:6s} 42b', res["ref42b"]),
                     (f'{res["label"]:6s} 43b', res["ref43b"]),
                     (f'{res["label"]:6s} 44', res["ref44"]),
                     (f'{res["label"]:6s} 46', res["ref46"]),
                     (f'{res["label"]:6s} 47', res["ref47"]),
                     (f'{res["label"]:6s} 48', res["ref48"]),
                     (f'{res["label"]:6s} rule', res["rule"])):
        print(f'{label} coverage {m["span_coverage"]["f1"]:.4f} '
              f'({m["span_coverage"]["tp"]}/{m["span_coverage"]["fp"]}/{m["span_coverage"]["fn"]}) '
              f'1to1 {m["span_coverage_1to1"]["f1"]:.4f} strict {m["span_strict"]["f1"]:.4f} '
              f'tok {m["token_level"]["f1"]:.4f}/{m["token_level"]["fpr"]:.4f} '
              f'ans {m["pair_existence"]["f1"]:.4f}/{m["pair_existence"]["fpr"]:.4f}', flush=True)


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=("open", "dry", "once"))
    parser.add_argument("--out", default="out/rule50")
    opts = parser.parse_args(argv)
    archive = ROOT / "out/tmpbuild/spanver-0.2.3.zip"
    registry = json.loads((ROOT / "data/frozen_manifest.json").read_bytes())
    if not archive.is_file() or sha(archive.read_bytes()) != PACKAGE_SHA:
        raise SystemExit("package missing or SHA mismatch: build with python3 -m tools.build_package --out out/tmpbuild")
    work = tempfile.TemporaryDirectory()
    try:
        with zipfile.ZipFile(archive) as z:
            z.extractall(work.name)
        sys.path.insert(0, work.name)
        from spanver.product import verify
        raw = raw_predictor_for(verify)
        if opts.mode in ("open", "dry"):
            val, g3 = load_open_rows()
            res_val = measure(val, raw, "val")
            res_g3 = measure(g3, raw, "g3")
            print_result(res_val)
            print_result(res_g3)
            payload = dict(utc=now(), mode=opts.mode, method_id=METHOD_ID,
                           package_sha256=PACKAGE_SHA,
                           configuration=dict(
                               rule="series43b gate + extent/pshare expansion + span veto "
                                    "(t_span = 0.35) + composite sentence localisation",
                               veto_threshold=VETO_THRESHOLD, t_whole=T_WHOLE,
                               p_threshold=P_THRESHOLD, pad=PAD,
                               t_loc=T_LOC, t_low=T_LOW, max_spans=MAX_SPANS,
                               weight_num=WEIGHT_NUM, score_mode=SCORE_MODE, t_span=T_SPAN,
                               add_rule=dict(frac=ADD_FRAC, min_nums=ADD_MIN_NUMS, span="whole",
                                             kind="all_answer_numbers_absent"),
                               pshare_definition="|union of product spans clipped to [0,len-1]| / len(answer)",
                               span_veto="remove product span s when max composite score of C1 "
                                         "sentences intersecting s is < t_span; candidates also need "
                                         "score >= t_span; whole-answer expansions are never vetoed",
                               chosen_vs_rule48="t_span 0.30 -> 0.35; 2 open pairs differ (both g3 "
                                                "negatives: sber000511, sber000557)"),
                           open_slices=dict(val150=dict(summary=summarize(res_val), full=res_val),
                                            gold_v3_551=dict(summary=summarize(res_g3), full=res_g3)))
            if opts.mode == "dry":
                out = ROOT / (opts.out + "_open.json")
                out.parent.mkdir(parents=True, exist_ok=True)
                out.write_text(json.dumps(payload, ensure_ascii=False, indent=1, sort_keys=True) + "\n",
                               encoding="utf-8")
                print("wrote", out)
            return
        rows = load_held_rows()
        res = measure(rows, raw, "held")
        print_result(res)
        payload = dict(utc=now(), mode="once", method_id=METHOD_ID, package_sha256=PACKAGE_SHA,
                       provenance=dict(source_blob=rule42.SOURCE_BLOB, source_sha256=rule42.SOURCE_SHA,
                                       held_sha256=rule42.HELD_SHA, held_bytes=rule42.HELD_BYTES,
                                       manifest_held_sha256=registry["outputs"]["held351_v4.jsonl"]["sha256"],
                                       manifest_held_bytes=registry["outputs"]["held351_v4.jsonl"]["bytes"]),
                       held351=dict(summary=summarize(res), full=res))
        out = ROOT / (opts.out + "_once.json")
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(payload, ensure_ascii=False, indent=1, sort_keys=True) + "\n",
                       encoding="utf-8")
        print("wrote", out)
    finally:
        work.cleanup()


if __name__ == "__main__":
    main()
