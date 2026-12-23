"""Series 54: span veto t_span = 0.32 over rule53 (tools/rule54.py).

Champion of the series is rule 53 (held-351, 13 measurements; delivery since wave 53):
fragments coverage 0.4777, tokens 0.4848/0.3756, answers 0.6472/0.3140. Wave 54 selected this
rule on open slices only (docs/reports/release54/plan.md).

Wave-54 levers (docs/reports/release54/plan.md):
  A/B  strictly-free span consolidation (remove absorbed spans, merge overlapping spans) on the
       rule53 output. Diagnostics FIRST (customer instruction): 0 nested and 0 overlapping pairs
       in the rule53 output on both open slices; A, B and A+B are coordinate-identical to rule53
       on all 701 open pairs (the G = 1 glue already consolidates every overlap/nesting because
       gap <= 1 includes negative gaps) -- honestly recorded, per instruction moved on to lever 2.
  2    punctuation glue M-punct(L): gap of length <= L with only whitespace/punctuation chars
       (no letters, no digits) -> merge; grid L in {1, 2, 3, 4, 5}; on open slices 0 merges, the
       config is coordinate-identical to rule53.
  3    span veto t_span fine grid 0.26..0.36 (step 0.01) over rule53 -- THE WINNING LEVER.

Chosen configuration (differs coordinate-wise from tools/rule53.py on 2 open g3 pairs: sber000511
and sber000557 -- both negative pairs where rule53 predicted a false positive span whose sentence
weight was 0.3125 and 0.30 respectively; t_span = 0.32 drops both):
  everything equal to rule53 (veto wu < 0.14; add side = 43b; u >= 0.82 or pshare >= 0.70 ->
  whole-answer expansion untouched by the span veto; composite sentence localisation t_loc = 0.805,
  max_spans = 1, pad = 0; merge M-adjacent(G = 1, B = None)), but the span precision veto
  t_span = 0.32 instead of 0.30. On open slices: val all rows identical to rule53; g3 improves on
  EVERY contract row simultaneously: coverage 0.575053 -> 0.577495 (136/124/77 -> 136/122/77),
  tokens F1 0.596102 -> 0.596792 and FPR 0.347728 -> 0.346229 (5153/4638/2345/8700 ->
  5153/4618/2345/8720), answers F1 0.656109 -> 0.659091 and FPR 0.286517 -> 0.280899
  (145/102/50/254 -> 145/100/50/256). crit_f1 0.075053 -> 0.077495 (strictly better, +0.002442).
  D1 = 4/5 (better than the champion's 3/5; fold 4 now passes, fold 1 fails exactly as for the
  champion).

Contract rows (hard constraints): fragments coverage F1, tokens F1/FPR, answers F1/FPR.
Reference-only rows (not used in selection): 1:1 coverage, strict IoU >= 0.5.

Modes:
  open  measure baseline, 42b, 43b, 44, 46, 47, 48, 53 and the 54 rule on the two open slices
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
from tools import rule53  # noqa: E402

MERGE_G = 1
MERGE_B = None
T_SPAN = 0.32
PACKAGE_SHA = rule42.PACKAGE_SHA
METHOD_ID = "series54-span-veto-tspan-032-v1"


def now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


def sha(content_bytes):
    return hashlib.sha256(content_bytes).hexdigest()


class DocScore(rule44.DocScore):
    """Same deterministic wu scorer as tools.rule42.unsupported_share."""


def pshare_of(spans, answer):
    return rule47.pshare_of(spans, answer)


def sentence_score(score, document, text, doc_numbers):
    return rule47.sentence_score(score, document, text, doc_numbers)


def hard_mismatch(score, document, text, doc_numbers):
    return rule47.hard_mismatch(score, document, text, doc_numbers)


def transform(spans, answer, document, merge_g=MERGE_G, merge_b=MERGE_B, t_span=T_SPAN):
    """Champion pipeline with span veto t_span = 0.32 + merge post-processing M-adjacent(G=1)."""
    return rule53.merge_adjacent(rule48.transform(spans, answer, document, t_span=t_span),
                                merge_g, merge_b)


def transform_53(spans, answer, document):
    return rule53.transform(spans, answer, document)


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
    """One pass over rows: baseline and references 42b/43b/44/46/47/48/53 plus the 54 rule; counters only."""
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

    def ruled53(pair):
        return transform_53(cached(pair), pair["model_output"], pair["document_text"])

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
    ref53 = r39.metrics(rows, ruled53)
    return dict(label=label, n_pairs=len(rows), baseline=baseline, rule=ruled_res,
                ref42b=ref42, ref43b=ref43, ref44=ref44, ref46=ref46, ref47=ref47, ref48=ref48,
                ref53=ref53,
                baseline_verdicts=verdicts(baseline), rule_verdicts=verdicts(ruled_res),
                ref53_verdicts=verdicts(ref53))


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
    for key in ("ref42b", "ref43b", "ref44", "ref46", "ref47", "ref48", "ref53"):
        out[key] = summarize_block(res[key])
    return out


def print_result(res):
    for key, name in (("baseline", "base"), ("ref42b", "rule42b"), ("ref43b", "rule43b"),
                      ("ref44", "rule44"), ("ref46", "rule46"), ("ref47", "rule47"),
                      ("ref48", "rule48"), ("ref53", "rule53"), ("rule", "rule54")):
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
    parser.add_argument("--out", default="out/rule54")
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
            rule="rule53 pipeline (veto wu<0.14, add-side all-numbers-absent, whole-answer extent if "
                 "wu>=0.82 OR pshare>=0.70, composite sentence localisation t_loc=0.805 max_spans=1 pad=0, "
                 "merge M-adjacent(G=1, B=None)) with the span precision veto t_span = 0.32 instead of "
                 "0.30",
            merge_rule="M-adjacent(G, B): left-to-right greedy pass over spans sorted by (start, end); "
                       "adjacent pair merged iff (G is not None and gap <= G) or (B is not None and "
                       "added + max(0, gap) <= B); gap = cur.start - prev.end - 1",
            merge_g=MERGE_G, merge_b=MERGE_B, t_span=T_SPAN,
            champion_thresholds=dict(veto=0.14, t_whole=0.82, p_threshold=0.70, t_loc=0.805,
                                     max_spans=1, pad=0, t_span_champion=0.30),
            selection_note="wave 54 (docs/reports/release54/plan.md): criterion crit_f1 = min(cov-0.50, "
                           "tokf-0.50) on val150 and gold_v3 551; hard gates: tokens F1 >= rule53 "
                           "(tolerance 0), tokens FPR <= rule53 + 0.001, answers F1 >= 0.58 FPR <= 0.37, "
                           "all five rows not lower than rule53 on both open slices, D1 >= 3 (3/5 allowed "
                           "with warning and fold deltas). Levers A/B (strictly-free consolidation) and "
                           "punctuation glue M-punct(L) were coordinate-identical to rule53 on all open "
                           "pairs (diagnostics: 0 nested/overlapping spans in the rule53 output). Winner "
                           "is lever 3: t_span = 0.32 (tie chain: simpler transform, then closer to 0.30) "
                           "-- strictly better than rule53 on crit_f1 (0.077495 vs 0.075053) and better on "
                           "every g3 row; D1 = 4/5",
            add_rule=dict(frac=rule43b.ADD_FRAC, min_nums=rule43b.ADD_MIN_NUMS, span="whole",
                          kind="all_answer_numbers_absent"),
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
                       measurement_note="fourteenth measurement of the held part; all previous ones "
                                        "disclosed (series 40 baseline + pad40@0.34; 42; 42b; 43b; 44; 45; "
                                        "46; 47; 48 cea5461; 49 negative; 50 negative; 52 merge B=200 "
                                        "negative on tokens; 53 merge G=1 -- fragments better at zero "
                                        "token price, delivered). Wave 54 selected rule54 (span veto "
                                        "t_span = 0.32 over rule53) on open slices; it differs from rule53 "
                                        "on 2 open g3 pairs (two false-positive predictions dropped on "
                                        "negative pairs).",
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
