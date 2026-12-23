"""Series 53: merging touching predicted spans (G = 1) over rule48 (tools/rule53.py).

Champion of the series is rule 48 (held-351, nine measurements; delivery since wave 48):
fragments coverage 0.4756, tokens 0.4848/0.3756, answers 0.6472/0.3140. Wave 52b measured
rule52 (merge B = 200): fragments 0.4843 (better) but tokens 0.4821/0.3859 (worse) -- delivery
stayed on rule48.

Wave-53 lever (selected on open slices only, docs/reports/release53/plan.md):
  M  merging adjacent predicted spans of one answer, as post-processing of the rule48 output,
     with a fine-grained grid: G in {None, 0, 1, 2, 3, 5, 10, 20}, B in {None, 0, 1, 2, 3, 10,
     20, 30, 50, 80, 100, 150, 200} x {span veto t_span 0.30 / None} x {veto shield off / neg}.
     Criterion (customer choice): crit_f1 = min(cov - 0.50, tokf - 0.50) on val150 and gold_v3
     551. Hard gates (lesson of 52b transfer): tokens F1 >= rule48 on both open slices, tolerance
     0; tokens FPR <= rule48 + 0.001 on both slices; answers F1 >= 0.58, FPR <= 0.37; D1 >= 3 with
     3/5 allowed as a warning with fold deltas. Tie rule: full equality of the criterion -> the
     differing merge config wins and is measured; coordinate-identical to rule48 is the same
     config (no measurement).
  Customer decision during the wave, BEFORE the measurement (recorded verbatim in
  docs/reports/release53/README.md): «соприкасающиеся» = no words between the spans (gap <= 3
  chars); the enumerated values were extended with the zone {1, 2, 3}. In the data there are no
  pairs with gap 0; three open pairs are separated by a single whitespace character (' ' or '\n'),
  i.e. no words between them.

Chosen configuration (differs coordinate-wise from tools/rule48.py on 3 open pairs: 1 val + 2 g3;
the merge adds ZERO words -- the gap characters are whitespace only):
  everything equal to rule48 (veto wu < 0.14; add side = 43b; u >= 0.82 or pshare >= 0.70 ->
  whole-answer expansion untouched by the span veto; span veto t_span = 0.30 active; composite
  sentence localisation t_loc = 0.805, max_spans = 1, pad = 0), plus post-processing merge
  M-adjacent(G = 1, B = None): merge adjacent predicted spans of one answer iff
  cur.start - prev.end - 1 <= 1 (i.e. only whitespace between them). On open slices: val coverage
  0.6400 -> 0.6465, other val rows identical to rule48; g3 coverage 0.5726 -> 0.5751, tokens and
  answers rows identical to rule48 (zero added words); crit_f1 0.072632 -> 0.075053 (strictly
  better, +0.002421). D1 = 3/5 (warning with fold deltas: folds 1 and 4 fail exactly as for the
  champion, deltas 0; folds 0 and 2 improve coverage within the fold).

Contract rows (hard constraints): fragments coverage F1, tokens F1/FPR, answers F1/FPR.
Reference-only rows (not used in selection): 1:1 coverage, strict IoU >= 0.5.

Modes:
  open  measure baseline, 42b, 43b, 44, 46, 47, 48 and the 53 rule on the two open slices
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

MERGE_G = 1
MERGE_B = None
PACKAGE_SHA = rule42.PACKAGE_SHA
METHOD_ID = "series53-merge-touching-G1-v1"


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


def merge_adjacent(spans, G=MERGE_G, B=MERGE_B):
    """M-adjacent(G, B): merge adjacent predicted spans of one answer (plan release52 §1)."""
    if len(spans) < 2:
        return [dict(s) for s in spans]
    ordered = sorted((dict(x) for x in spans), key=lambda x: (int(x["start"]), int(x["end"])))
    out = [ordered[0]]
    added = 0
    for cur in ordered[1:]:
        prev = out[-1]
        gap = int(cur["start"]) - int(prev["end"]) - 1
        do = (G is not None and gap <= G) or (B is not None and added + max(0, gap) <= B)
        if do:
            added += max(0, gap)
            merged = dict(prev)
            merged["start"] = int(prev["start"])
            merged["end"] = max(int(prev["end"]), int(cur["end"]))
            best = prev
            if float(cur.get("risk", 0.0)) > float(prev.get("risk", 0.0)):
                best = cur
            merged["risk"] = best.get("risk", merged.get("risk"))
            merged["type"] = best.get("type", merged.get("type"))
            merged["confidence"] = best.get("confidence", merged.get("confidence"))
            out[-1] = merged
        else:
            out.append(cur)
    return out


def transform(spans, answer, document, merge_g=MERGE_G, merge_b=MERGE_B):
    """Full champion pipeline (tools.rule48.transform) + merge post-processing M-adjacent."""
    return merge_adjacent(rule48.transform(spans, answer, document), merge_g, merge_b)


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
    """One pass over rows: baseline and references 42b/43b/44/46/47/48 plus the 53 rule; counters only."""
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
                 tn=m["pair_existence"]["tn"], f1=m["pair_existence"]["f1"], fpr=m["pair_existence"]["fpr"]),
    )


def summarize(res):
    out = dict(label=res["label"], n_pairs=res["n_pairs"],
               baseline=summarize_block(res["baseline"]), rule=summarize_block(res["rule"]))
    for key in ("ref42b", "ref43b", "ref44", "ref46", "ref47", "ref48"):
        out[key] = summarize_block(res[key])
    return out


def print_result(res):
    for key, name in (("baseline", "base"), ("ref42b", "rule42b"), ("ref43b", "rule43b"),
                      ("ref44", "rule44"), ("ref46", "rule46"), ("ref47", "rule47"),
                      ("ref48", "rule48"), ("rule", "rule53")):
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
    parser.add_argument("--out", default="out/rule53")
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
            rule="series-48 pipeline (veto wu<0.14, add-side all-numbers-absent, whole-answer extent if "
                 "wu>=0.82 OR pshare>=0.70, span precision veto t_span=0.30 active, composite sentence "
                 "localisation t_loc=0.805 max_spans=1 pad=0) + post-processing merge M-adjacent(G=1, "
                 "B=None) of the predicted spans of one answer",
            merge_rule="M-adjacent(G, B): left-to-right greedy pass over spans sorted by (start, end); "
                       "adjacent pair merged iff (G is not None and gap <= G) or (B is not None and "
                       "added + max(0, gap) <= B); gap = cur.start - prev.end - 1; merged attrs: "
                       "risk = max risk among parts (ties -> first part), type/confidence of that part",
            merge_g=MERGE_G, merge_b=MERGE_B,
            champion_thresholds=dict(veto=0.14, t_whole=0.82, p_threshold=0.70, t_span=0.30, t_loc=0.805,
                                     max_spans=1, pad=0),
            selection_note="wave 53 (docs/reports/release53/plan.md): criterion crit_f1 = min(cov-0.50, "
                           "tokf-0.50) on val150 and gold_v3 551 (customer choice); customer decision "
                           "during the wave before the measurement: «соприкасающиеся» = no words between "
                           "the spans (gap <= 3), zone G,B in {1,2,3} added to the enumerated values; "
                           "winner adj[G1,BNone] strictly better than rule48 (0.075053 vs 0.072632), "
                           "tokens and answers rows identical (zero added words); gates G1a/G1b/G1c pass "
                           "with zero token deltas; D1 = 3/5 (warning with fold deltas, folds 1 and 4)",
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
                       measurement_note="thirteenth measurement of the held part; all previous ones disclosed "
                                        "(series 40 baseline + pad40@0.34; 42 wu<0.08; 42b wu<0.08 + "
                                        "whole@0.86; 43b wu<0.14 + whole@0.84 + all-numbers-absent cca827e; "
                                        "44 sentence wu>=0.805 nonov ms=1 84a2c12; 45 identical to 44 "
                                        "bc0286a; 46 composite a=0.10 2 pairs differ from 44 a2e38b7, held "
                                        "equals 44; 47 extent/pshare 29 open pairs differ 29b2029; 48 span "
                                        "veto t_span=0.30 cea5461 delivered; 49 independent second veto OR "
                                        "d849d81 negative; 50 t_span=0.35 291fea8 negative; 52 merge B=200 "
                                        "over rule48 -- fragments better, tokens worse, delivery stayed 48). "
                                        "Wave 53 selected rule53 (merge M-adjacent G=1: touching spans, "
                                        "whitespace-only gap) on open slices; it differs from rule48 on 3 "
                                        "open pairs (1 val + 2 g3) and adds zero words.",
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
