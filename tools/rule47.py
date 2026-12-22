"""Series 47: multi-fragment lever (not used) + extent/pshare expansion over the frozen product (tools/rule47.py).

Continuation of series 46 (negative on held-351; held rows equal rule 44). State on held-351
after seven measurements (all disclosed in docs/reports/release47/README.md):
fragments coverage 0.4515 < 0.50; tokens F1 0.4663 < 0.50 (FPR 0.3811 <= 0.40); answers closed
(F1 0.6316 >= 0.50, FPR 0.3720 <= 0.40).

Wave-47 levers (selected on open slices only, see docs/reports/release47/plan.md):
  A. multi-fragments from unused multi-gold annotated pairs under strict hash-only isolation:
     after isolation only 1 new multi-gold pair remains (< 30 threshold) -> lever A NOT used,
     max_spans = 1 fixed.
  B. extent / pshare / padding family:
       whole-answer extent when u >= t_whole (0.82; was 0.84 in 43b/44/46), OR when the product's
       character coverage of the answer pshare >= p_threshold (0.70; previously rejected, re-tested
       under the contract-rows-only constraints); padding 0 (all pads 10..60 infeasible);
  C. two sentence thresholds t_loc / t_low with hard mismatch: t_low = None (rejected).

Chosen configuration (differs coordinate-wise from tools/rule46.py on 29 open pairs: 5 val + 24 g3):
  veto wu < 0.14; add side = 43b (unmarked pairs, all numbers absent -> whole span);
  if u >= 0.82 or pshare >= 0.70 -> whole-answer span [0, len-1] with top-risk product attrs;
  else composite sentence localisation (score = wu(sentence) - 0.10*[number absent from document],
  nonov, max_spans = 1, t_loc = 0.805), pad = 0.

Contract rows (hard constraints): fragments coverage F1, tokens F1/FPR, answers F1/FPR.
Reference-only rows (not used in selection): 1:1 coverage, strict IoU >= 0.5.

Modes:
  open  measure baseline, 42b, 43b, 44, 46 and the 47 rule on the two open slices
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

VETO_THRESHOLD = 0.14
T_WHOLE = 0.82
P_THRESHOLD = 0.70
PAD = 0
T_LOC = 0.805
T_LOW = None
SCORE_MODE = "comp"
MAX_SPANS = 1
WEIGHT_NUM = 0.10
ADD_FRAC = rule43b.ADD_FRAC
ADD_MIN_NUMS = rule43b.ADD_MIN_NUMS
PACKAGE_SHA = rule42.PACKAGE_SHA
METHOD_ID = "series47-extent-pshare-working-point-v1"


def now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


def sha(content_bytes):
    return hashlib.sha256(content_bytes).hexdigest()


class DocScore(rule44.DocScore):
    """Same deterministic wu scorer as tools.rule42.unsupported_share."""


def pshare_of(spans, answer):
    """Character coverage of the answer by the union of product spans (0..1)."""
    if not answer:
        return 0.0
    length = len(answer)
    covered = set()
    for s in spans:
        a = max(0, int(s["start"]))
        b = min(length - 1, int(s["end"]))
        if b >= a:
            covered.update(range(a, b + 1))
    return len(covered) / length


def sentence_score(score, document, text, doc_numbers):
    """Composite sentence score: wu minus 0.10 if the sentence has a number absent from the document."""
    wu = score.wu(text)
    penalty = WEIGHT_NUM if (rule43b.numbers(text) - doc_numbers) else 0.0
    return wu - penalty


def hard_mismatch(score, document, text, doc_numbers):
    """Hard mismatch with the document: foreign number or flipped negation vs top-2 window."""
    if rule43b.numbers(text) - doc_numbers:
        return True
    window = rule46.window_texts(document, score, text)
    return rule46.has_neg(text) != rule46.has_neg(window)


def ranking_sentences(score, answer, document, t_loc=T_LOC, t_low=T_LOW, max_spans=MAX_SPANS,
                      score_mode=SCORE_MODE):
    doc_nums = rule43b.numbers(document)
    rows = []
    for (l, r, text) in rule44.answer_sentences(answer):
        v = sentence_score(score, document, text, doc_nums)
        if score_mode == "pure":
            v = score.wu(text)
        rows.append(dict(l=l, r=r, score=v))
    ordered = [x for x in rows if x["score"] >= t_loc]
    if t_low is not None:
        extra = [x for x in rows if x not in ordered and x["score"] >= t_low
                 and x["score"] < t_loc
                 and hard_mismatch(score, document, answer[x["l"]:x["r"] + 1], doc_nums)]
        ordered = ordered + extra
    ordered.sort(key=lambda x: (-x["score"], x["l"], x["r"]))
    return ordered[:max_spans]


def apply_padding(coords, alen, pad):
    out = []
    for a, b in coords:
        if a == 0 and b == alen - 1:
            out.append((a, b))
        else:
            out.append((max(0, a - pad), min(alen - 1, b + pad)))
    return sorted(set(out))


def transform(spans, answer, document, veto=VETO_THRESHOLD, t_whole=T_WHOLE,
              p_threshold=P_THRESHOLD, t_loc=T_LOC, t_low=T_LOW, max_spans=MAX_SPANS,
              score_mode=SCORE_MODE, pad=PAD):
    """Series 43b gate + extent/pshare expansion + composite sentence localisation + padding."""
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
                    expanded["start"], expanded["end"] = coords[0][0], coords[-1][1] if len(coords) == 1 else expanded["end"]
            return [expanded]
    passing = ranking_sentences(score, answer, document, t_loc=t_loc, t_low=t_low,
                                max_spans=max_spans, score_mode=score_mode)
    chosen = []
    lp = [(int(p["start"]), int(p["end"])) for p in spans]
    for c in passing:
        cand = (int(c["l"]), int(c["r"]))
        if any(rule44.overlaps(dict(start=cand[0], end=cand[1]), dict(start=s[0], end=s[1])) for s in lp):
            continue
        if any(rule44.overlaps(dict(start=cand[0], end=cand[1]), dict(start=s[0], end=s[1])) for s in chosen):
            continue
        chosen.append(cand)
    attrs = rule44.top_risk_span(spans)
    items = [dict(s) for s in spans]
    for l, r in chosen:
        items.append(dict(start=l, end=r, risk=attrs["risk"], type=attrs["type"], confidence=attrs["confidence"]))
    if not pad:
        return items
    # padding: extend every non-whole span by pad, merge identical coordinates keeping highest risk
    merged = {}
    for it in items:
        a, b = int(it["start"]), int(it["end"])
        if not (a == 0 and b == len(answer) - 1):
            a, b = max(0, a - pad), min(len(answer) - 1, b + pad)
        key = (a, b)
        if key not in merged or float(it.get("risk", 0.0)) > float(merged[key].get("risk", 0.0)):
            merged[key] = dict(it, start=a, end=b)
    return sorted(merged.values(), key=lambda s: (-float(s.get("risk", 0.0)), int(s["start"]), int(s["end"])))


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
    """One pass over rows: baseline and references 42b/43b/44/46 plus the 47 rule; counters only."""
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
    return dict(label=label, n_pairs=len(rows), baseline=baseline, rule=ruled_res,
                ref42b=ref42, ref43b=ref43, ref44=ref44, ref46=ref46,
                baseline_verdicts=verdicts(baseline), rule_verdicts=verdicts(ruled_res),
                ref44_verdicts=verdicts(ref44), ref46_verdicts=verdicts(ref46))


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
                 tn=m["pair_existence"]["tn"], f1=m["pair_existence"]["f1"], fpr=m["pair_existence"]["fpr"]),
    )


def summarize(res):
    out = dict(label=res["label"], n_pairs=res["n_pairs"],
               baseline=summarize_block(res["baseline"]), rule=summarize_block(res["rule"]))
    for key in ("ref42b", "ref43b", "ref44", "ref46"):
        out[key] = summarize_block(res[key])
    return out


def print_result(res):
    for key, name in (("baseline", "base"), ("ref42b", "rule42b"), ("ref43b", "rule43b"),
                      ("ref44", "rule44"), ("ref46", "rule46"), ("rule", "rule47")):
        m = res[key]
        print(f'{res["label"]:6s} {name:7s} coverage {m["span_coverage"]["f1"]:.4f} '
              f'({m["span_coverage"]["tp"]}/{m["span_coverage"]["fp"]}/{m["span_coverage"]["fn"]}) '
              f'1to1 {m["span_coverage_1to1"]["f1"]:.4f} strict {m["span_strict"]["f1"]:.4f} '
              f'({m["span_strict"]["tp"]}/{m["span_strict"]["fp"]}/{m["span_strict"]["fn"]}) '
              f'tok {m["token_level"]["f1"]:.4f}/{m["token_level"]["fpr"]:.4f} '
              f'({m["token_level"]["tp"]}/{m["token_level"]["fp"]}/{m["token_level"]["fn"]}/{m["token_level"]["tn"]}) '
              f'ans {m["pair_existence"]["f1"]:.4f}/{m["pair_existence"]["fpr"]:.4f} '
              f'({m["pair_existence"]["tp"]}/{m["pair_existence"]["fp"]}/{m["pair_existence"]["fn"]}/{m["pair_existence"]["tn"]})',
              flush=True)


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=("open", "dry", "once"))
    parser.add_argument("--out", default="out/rule47")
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
        configuration = dict(
            rule="series-43b gate (veto wu<0.14, add-side all-numbers-absent) + whole-answer extent if "
                 "wu(answer)>=0.82 OR product character coverage of the answer pshare>=0.70 + composite "
                 "sentence localisation (score=wu-0.10*[foreign number], nonov, max_spans=1, t_loc=0.805, "
                 "t_low=None), pad=0; lever A (multi-fragments) not used (1 eligible pair < 30)",
            veto_threshold=VETO_THRESHOLD, t_whole=T_WHOLE, p_threshold=P_THRESHOLD, pad=PAD,
            t_loc=T_LOC, t_low=T_LOW, score_mode=SCORE_MODE, max_spans=MAX_SPANS,
            weights=dict(a=WEIGHT_NUM, b=0.0, c=0.0),
            pshare_definition="|union of product spans clipped to [0,len-1]| / len(answer)",
            add_rule=dict(frac=ADD_FRAC, min_nums=ADD_MIN_NUMS, span="whole", kind="all_answer_numbers_absent"),
            contract_rows_only="hard constraints: fragments coverage F1, tokens F1/FPR, answers F1/FPR; "
                               "1:1 and strict IoU are reference-only")
        if opts.mode in ("open", "dry"):
            val, g3 = load_open_rows()
            res_val = measure(val, raw, "val")
            res_g3 = measure(g3, raw, "g3")
            print_result(res_val)
            print_result(res_g3)
            payload = dict(utc=now(), mode=opts.mode, method_id=METHOD_ID,
                           package_sha256=PACKAGE_SHA, configuration=configuration,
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
        payload = dict(utc=now(), mode="once", method_id=METHOD_ID,
                       package_sha256=PACKAGE_SHA, configuration=configuration,
                       measurement_note="eighth measurement of the held part; all previous ones disclosed "
                                        "(series 40 baseline + pad40@0.34; 42 wu<0.08; 42b wu<0.08 + whole@0.86; "
                                        "43b wu<0.14 + whole@0.84 + all-numbers-absent cca827e; 44 sentence "
                                        "wu>=0.805 nonov ms=1 84a2c12; 45 identical to 44 bc0286a; 46 composite "
                                        "a=0.10 2 pairs differ from 44 a2e38b7, held equals 44); wave 43 did not "
                                        "measure held. The chosen wave-47 configuration differs from rule46 on "
                                        "29 open pairs (5 val + 24 g3).",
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
