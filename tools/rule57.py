"""Series 57: champion rule53 with span veto t_span = 0.35 + additive second-sentence fragments (tools/rule57.py).

Selection of wave 57 (docs/reports/release57/plan.md, strict gates of wave 56 without relaxation):
  grid: lever2 {on, off} x max_spans {1, 2, 3} x t_loc2 {0.805, 0.90} x t_span {0.26, 0.30, 0.35, 0.40}
  over rule53 = 48 configurations. Strict gates G1-G4 (val150 + gold_v3 551) + G5 D1 >= 3/5.
  Six configurations passed the strict gates; the crit_f1 maximum 0.077495 was reached by
  l2[off]/ms[1]/t_span[0.35] = rule53 with t_span 0.35 -- coordinate-identical to rule54 on all 701
  open pairs (wave 54: t_span 0.32..0.35 are behaviourally identical on open slices) and rule54 was
  already measured on held-351 (14th measurement, negative); t_span 0.35 itself over rule48 was
  measured in wave 50 (11th measurement, negative). Standing constraint: hold-out is measured once
  per candidate -- remeasurement is impossible, so the crit_f1-maximal configuration is withdrawn
  as already measured. The next strict-gate-passing configuration that is new and not identical to
  any measured rule is l2[off]/ms[2]/t_loc2[0.90]/t_span[0.35] (crit_f1 0.076271, D1 = 4/5) --
  it is measured once as the fifteenth measurement of the held part.

Rule (everything else identical to rule53):
  base   = rule53 pipeline with span veto t_span = 0.35 instead of 0.30 + merge M-adjacent(G=1, B=None)
  add-on = additive sentence fragments over the base: C1 answer sentences (rule44.answer_sentences)
           with composite score (rule47.sentence_score) >= t_loc2 = 0.90, sorted by descending sentence
           wu (rule48.DocScore.wu) with (left, right) tie-break, added non-overlapping with the base
           and each other, up to max_spans = 2 sentence spans on the output (at most max_spans - L
           added, L = base spans exactly matching a C1 sentence); added spans are NOT merged; their
           attributes come from the highest-risk base span (default risk 0.5 / unsupported_addition /
           confidence 0.5 when the base is empty).

Modes:
  open  measure baseline and references 42b/43b/44/46/47/48/53/54 plus the 57 rule on the two open slices
  dry   same, writing the evidence JSON file
  once  reconstruct held-351 in memory from the pinned git blob, verify digests,
        measure once, write only aggregate counters.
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
from tools import rule54  # noqa: E402

MERGE_G = 1
MERGE_B = None
T_SPAN = 0.35
T_LOC2 = 0.90
MAX_SPANS = 2
PACKAGE_SHA = rule42.PACKAGE_SHA
METHOD_ID = "series57-tspan035-plus-sentence-addon-v1"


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


def _overlaps(a, b):
    return min(a["end"], b["end"]) - max(a["start"], b["start"]) + 1 > 0


def top_risk_span(spans):
    return rule44.top_risk_span(spans)


def base_transform(spans, answer, document, t_span=T_SPAN):
    """Rule53 pipeline with span veto t_span + merge M-adjacent(G=1, B=None)."""
    return rule53.merge_adjacent(rule48.transform(spans, answer, document, t_span=t_span),
                                 MERGE_G, MERGE_B)


def add_sentence_fragments(base, answer, document, t_loc2=T_LOC2, max_spans=MAX_SPANS):
    """Additive sentence fragments over the base (wave 57 plan §2, same as wave 56)."""
    if max_spans <= 1:
        return list(base)
    sents = []
    score = DocScore(document)
    doc_nums = rule43b.numbers(document)
    for (l, r, text) in rule44.answer_sentences(answer):
        sents.append(dict(l=l, r=r, pure=score.wu(text),
                          score=rule47.sentence_score(score, document, text, doc_nums)))
    sent_coords = {(s["l"], s["r"]) for s in sents}
    L = sum(1 for b in base if (int(b["start"]), int(b["end"])) in sent_coords)
    quota = max_spans - L
    if quota <= 0:
        return list(base)
    cands = [s for s in sents if s["score"] >= t_loc2]
    cands.sort(key=lambda x: (-x["pure"], x["l"], x["r"]))
    if base:
        attrs = top_risk_span(base)
    else:
        attrs = dict(risk=0.5, type="unsupported_addition", confidence=0.5)
    added = []
    base_iv = [(int(b["start"]), int(b["end"])) for b in base]
    for s in cands:
        if len(added) >= quota:
            break
        iv = (s["l"], s["r"])
        if any(min(iv[1], e) - max(iv[0], st) + 1 > 0 for (st, e) in base_iv):
            continue
        if any(min(iv[1], a[1]) - max(iv[0], a[0]) + 1 > 0 for a in added):
            continue
        added.append(iv)
    out = [dict(b) for b in base]
    for (l, r) in added:
        out.append(dict(start=l, end=r, risk=attrs["risk"], type=attrs["type"],
                        confidence=attrs["confidence"]))
    return out


def transform(spans, answer, document, t_span=T_SPAN, t_loc2=T_LOC2, max_spans=MAX_SPANS):
    """Champion pipeline with span veto t_span = 0.35 + additive sentence fragments (score >= 0.90)."""
    base = base_transform(spans, answer, document, t_span=t_span)
    return add_sentence_fragments(base, answer, document, t_loc2=t_loc2, max_spans=max_spans)


def transform_53(spans, answer, document):
    return rule53.transform(spans, answer, document)


def transform_54(spans, answer, document):
    return rule54.transform(spans, answer, document)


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
    """One pass over rows: baseline and references 42b/43b/44/46/47/48/53/54 plus the 57 rule; counters only."""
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

    def ruled54(pair):
        return transform_54(cached(pair), pair["model_output"], pair["document_text"])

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
    ref54 = r39.metrics(rows, ruled54)
    return dict(label=label, n_pairs=len(rows), baseline=baseline, rule=ruled_res,
                ref42b=ref42, ref43b=ref43, ref44=ref44, ref46=ref46, ref47=ref47, ref48=ref48,
                ref53=ref53, ref54=ref54,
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
    for key in ("ref42b", "ref43b", "ref44", "ref46", "ref47", "ref48", "ref53", "ref54"):
        out[key] = summarize_block(res[key])
    return out


def print_result(res):
    for key, name in (("baseline", "base"), ("ref42b", "rule42b"), ("ref43b", "rule43b"),
                      ("ref44", "rule44"), ("ref46", "rule46"), ("ref47", "rule47"),
                      ("ref48", "rule48"), ("ref53", "rule53"), ("ref54", "rule54"),
                      ("rule", "rule57")):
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
    parser.add_argument("--out", default="out/rule57")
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
                 "merge M-adjacent(G=1, B=None)) with the span precision veto t_span = 0.35 instead of "
                 "0.30, plus an additive second-sentence fragment add-on: C1 answer sentences with "
                 "composite score >= 0.90, sorted by descending sentence wu (tie-break left, right), "
                 "added non-overlapping with the base and each other, up to max_spans = 2 sentence spans "
                 "on the output, not merged",
            merge_rule="M-adjacent(G, B): left-to-right greedy pass over spans sorted by (start, end); "
                       "adjacent pair merged iff (G is not None and gap <= G) or (B is not None and "
                       "added + max(0, gap) <= B); gap = cur.start - prev.end - 1",
            merge_g=MERGE_G, merge_b=MERGE_B, t_span=T_SPAN, t_loc2=T_LOC2, max_spans=MAX_SPANS,
            champion_thresholds=dict(veto=0.14, t_whole=0.82, p_threshold=0.70, t_loc=0.805,
                                     max_spans=1, pad=0, t_span_champion=0.30),
            selection_note="wave 57 (docs/reports/release57/plan.md): criterion crit_f1 = min(cov-0.50, "
                           "tokf-0.50) on val150 and gold_v3 551; strict gates of wave 56 without "
                           "relaxation: tokens FPR <= 0.383, tokens F1 >= rule53 (tolerance 0), answers "
                           "F1 >= 0.58 FPR <= 0.37, all five rows not lower than rule53 on both open "
                           "slices, D1 >= 3 (3/5 allowed with warning and fold deltas). The proxy levers "
                           "of wave 56 (narrow-span extension lever2 and additive sentence fragments) "
                           "combined with span veto t_span passed the strict gates only through "
                           "configurations WITHOUT the proxy levers: l2[off]/ms[1]/t_span[0.35] reached "
                           "the crit_f1 maximum 0.077495 but is coordinate-identical to rule54 on all "
                           "701 open pairs (wave 54: t_span 0.32..0.35 behaviourally identical on open "
                           "slices) and rule54 was already measured (14th measurement, negative); "
                           "t_span 0.35 over rule48 was measured in wave 50 (11th, negative). Standing "
                           "constraint: hold-out measured once per candidate. The measured candidate is "
                           "the next strict-gate-passing configuration that is new: "
                           "l2[off]/ms[2]/t_loc2[0.90]/t_span[0.35] (crit_f1 0.076271 vs champion "
                           "0.075053, D1 = 4/5, differs from rule53 on 4 open pairs, not identical to "
                           "any measured rule).",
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
                       measurement_note="fifteenth measurement of the held part; all previous ones "
                                        "disclosed (series 40 baseline + pad40@0.34; 42; 42b; 43b; 44; 45; "
                                        "46; 47; 48 cea5461; 49 negative; 50 negative; 52 merge B=200 "
                                        "negative on tokens; 53 merge G=1 -- fragments better at zero "
                                        "token price, delivered; 54 t_span 0.32 negative). Wave 57 "
                                        "selected l2[off]/ms[2]/t_loc2[0.90]/t_span[0.35] on open "
                                        "slices (strict gates passed; the crit_f1-maximal t_span 0.35 "
                                        "alone is identical on open slices to the already measured and "
                                        "rejected rule54 and was withdrawn by the once-per-candidate "
                                        "constraint).",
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
