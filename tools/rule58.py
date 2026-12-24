"""Series 58: champion rule53 + span veto t_span = 0.35 + narrow-product-span extension lever2 (tools/rule58.py).

Selection of wave 58 (docs/reports/release58/plan.md, preregistered sha c1b4049140bd70ddba7ffc09273351578dd77f409830a35aa725a96fc6c7a204,
written before any run). The customer chose option A of the wave-57 alternatives: relax the tokens-F1
gate from ">= rule53, tolerance 0" to ">= rule53 - 0.002" -- the single declared relaxation of the
series, sized exactly to the measured price of the candidate. Grid: lever2 {on, off} x max_spans
{1, 2, 3} x t_loc2 {0.805, 0.90} x t_span {0.30, 0.35} over rule53 = 24 configurations.

Rule58 = l2[on]/ms[1]/tl2[0.900]/t_span[0.35] (t_loc2 is irrelevant: with max_spans = 1 the additive
sentence add-on is empty). In product form, identical to rule53 everywhere except two changes:

  1. span precision veto t_span = 0.35 instead of 0.30 (product spans with sentence weight w_sent < 0.35
     are dropped; localisation sentence candidates must have composite score >= t_loc = 0.805 and
     >= t_span = 0.35);
  2. lever2 = on: each surviving product span lying STRICTLY inside a C1 answer sentence is extended to
     the bounds of the shortest containing sentence (wave-56 proxy lever, never measured on the held
     part before).

Order of operations (identical to the laboratory configuration): veto t_span -> narrow-span
extension -> composite sentence localisation (t_loc = 0.805, max_spans = 1) -> merge M-adjacent(G=1,
B=None). Champion branches (empty/add-side, u < 0.14 veto, whole-answer extent) are unchanged.

Modes:
  open  measure baseline and references 42b/43b/44/46/47/48/53/57 plus the 58 rule on the two open slices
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
from tools import rule57  # noqa: E402

VETO = 0.14
T_WHOLE = 0.82
P_THRESH = 0.70
T_LOC = 0.805
MERGE_G = 1
MERGE_B = None
T_SPAN = 0.35
LEVER2 = True
PACKAGE_SHA = rule42.PACKAGE_SHA
METHOD_ID = "series58-tspan035-plus-narrow-extension-v1"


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
    return min(int(a["end"]), int(b["end"])) - max(int(a["start"]), int(b["start"])) + 1 > 0


def top_risk_span(spans):
    return rule44.top_risk_span(spans)


def c1_sentences(answer, document):
    """C1 answer sentences with composite score and pure wu (identical to the laboratory features)."""
    score = DocScore(document)
    doc_nums = rule43b.numbers(document)
    sents = []
    for (l, r, text) in rule44.answer_sentences(answer):
        sents.append(dict(l=l, r=r, score=rule47.sentence_score(score, document, text, doc_nums),
                          pure=score.wu(text)))
    return sents


def extend_narrow(prod, sents):
    """Extend each product span strictly inside a C1 sentence to that sentence's bounds (shortest container)."""
    out = []
    for sp in prod:
        a, b = int(sp["start"]), int(sp["end"])
        cont = [(s["r"] - s["l"], s["l"], s["r"]) for s in sents
                if s["l"] <= a and b <= s["r"] and (a, b) != (s["l"], s["r"])]
        if cont:
            _, l, r = min(cont)
            ns = dict(sp)
            ns["start"], ns["end"] = int(l), int(r)
            out.append(ns)
        else:
            out.append(dict(sp))
    return out


def transform(spans, answer, document, t_span=T_SPAN, lever2=LEVER2, merge_g=MERGE_G, merge_b=MERGE_B):
    """Champion pipeline with span veto t_span = 0.35 and narrow-product-span extension lever2."""
    alen = len(answer)
    if not spans:
        if rule43b.add_side_fires(answer, document):
            return [dict(start=0, end=alen - 1, risk=0.5, type="unsupported_addition", confidence=0.5)]
        return []
    score = DocScore(document)
    u = score.wu(answer)
    if u < VETO:
        return []
    pshare = rule47.pshare_of(spans, answer)
    if u >= T_WHOLE or pshare >= P_THRESH:
        expanded = rule44.whole_span_from_product(spans, answer)
        return [expanded] if expanded is not None else []
    sents = c1_sentences(answer, document)
    wsent = [rule48.span_weight(sents, int(s["start"]), int(s["end"])) for s in spans]
    prod = [dict(s) for i, s in enumerate(spans) if wsent[i] >= t_span]
    if lever2 and prod:
        prod = extend_narrow(prod, sents)
    cands = [s for s in sents if s["score"] >= T_LOC and s["score"] >= t_span]
    cands.sort(key=lambda x: (-x["score"], x["l"], x["r"]))
    seen, uniq = set(), []
    for cd in cands:
        key = (cd["l"], cd["r"])
        if key not in seen:
            seen.add(key)
            uniq.append(cd)
    chosen = []
    lp = [(int(p["start"]), int(p["end"])) for p in prod]
    for cd in uniq[:1]:
        c2 = (cd["l"], cd["r"])
        if any(_overlaps(dict(start=c2[0], end=c2[1]), dict(start=s[0], end=s[1])) for s in lp):
            continue
        chosen.append(c2)
    if prod:
        attrs = top_risk_span(prod)
    else:
        attrs = dict(risk=0.5, type="unsupported_addition", confidence=0.5)
    items = [dict(s) for s in prod]
    for (l, r) in chosen:
        items.append(dict(start=l, end=r, risk=attrs["risk"], type=attrs["type"],
                          confidence=attrs["confidence"]))
    return rule53.merge_adjacent(items, merge_g, merge_b)


def transform_53(spans, answer, document):
    return rule53.transform(spans, answer, document)


def transform_57(spans, answer, document):
    return rule57.transform(spans, answer, document)


def transform_54(spans, answer, document):
    from tools import rule54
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
    """One pass over rows: baseline and references 42b/43b/44/46/47/48/53/57 plus the 58 rule; counters only."""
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

    def ruled57(pair):
        return transform_57(cached(pair), pair["model_output"], pair["document_text"])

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
    ref57 = r39.metrics(rows, ruled57)
    return dict(label=label, n_pairs=len(rows), baseline=baseline, rule=ruled_res,
                ref42b=ref42, ref43b=ref43, ref44=ref44, ref46=ref46, ref47=ref47, ref48=ref48,
                ref53=ref53, ref57=ref57,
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
    for key in ("ref42b", "ref43b", "ref44", "ref46", "ref47", "ref48", "ref53", "ref57"):
        out[key] = summarize_block(res[key])
    return out


def print_result(res):
    for key, name in (("baseline", "base"), ("ref42b", "rule42b"), ("ref43b", "rule43b"),
                      ("ref44", "rule44"), ("ref46", "rule46"), ("ref47", "rule47"),
                      ("ref48", "rule48"), ("ref53", "rule53"), ("ref57", "rule57"),
                      ("rule", "rule58")):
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
    parser.add_argument("--out", default="out/rule58")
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
                 "merge M-adjacent(G=1, B=None)) with two changes: (1) span precision veto t_span = 0.35 "
                 "instead of 0.30; (2) lever2 = on -- each surviving product span lying strictly inside a "
                 "C1 answer sentence is extended to the bounds of the shortest containing sentence "
                 "(applied after the veto, before the localisation sentence choice)",
            merge_rule="M-adjacent(G, B): left-to-right greedy pass over spans sorted by (start, end); "
                       "adjacent pair merged iff (G is not None and gap <= G) or (B is not None and "
                       "added + max(0, gap) <= B); gap = cur.start - prev.end - 1",
            merge_g=MERGE_G, merge_b=MERGE_B, t_span=T_SPAN, lever2=LEVER2,
            champion_thresholds=dict(veto=0.14, t_whole=0.82, p_threshold=0.70, t_loc=0.805,
                                     max_spans=1, pad=0, t_span_champion=0.30),
            selection_note="wave 58 (docs/reports/release58/plan.md, preregistered before any run): the "
                           "customer chose option A of the wave-57 alternatives -- relax the tokens-F1 "
                           "gate from '>= rule53, tolerance 0' to '>= rule53 - 0.002', the single "
                           "declared relaxation of the series, sized exactly to the measured price of "
                           "the candidate. Grid lever2 {on,off} x max_spans {1,2,3} x t_loc2 {0.805,0.90} "
                           "x t_span {0.30,0.35} over rule53 = 24 configurations. Strict reading (FPR "
                           "rows not worse than rule53) passed only lever2=off configurations, all of "
                           "which are coordinate-identical to already measured rules 53/54/57; the main "
                           "reading fixed in the plan before any run (F1 rows not worse than rule53 "
                           "except the declared tokens-F1 relaxation, FPR rows under the contract "
                           "ceilings 0.383/0.37) passed 10 configurations, and after withdrawing those "
                           "identical to measured rules the crit_f1 maximum 0.077495 was reached only by "
                           "l2[on]/ms[1]/tl2[*]/ts[0.35] (wave41 +0.0377 -- the preference criterion of "
                           "the customer, D1 = 3/5 allowed with warning and fold deltas). It differs "
                           "from rule53 on 21 open pairs and is coordinate-identical to none of the 15 "
                           "measured configurations (checked on 701 open pairs and 900 wave41 pairs).",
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
                       measurement_note="sixteenth measurement of the held part; all previous ones "
                                        "disclosed (series 40 baseline + pad40@0.34; 42; 42b; 43b; 44; 45; "
                                        "46; 47; 48 cea5461; 49 negative; 50 negative; 52 merge B=200 "
                                        "negative on tokens; 53 merge G=1 -- delivered; 54 t_span 0.32 "
                                        "negative; 57 t_span 0.35 + sentence add-on negative). Wave 58 "
                                        "selected l2[on]/ms[1]/t_span[0.35] (narrow-product-span "
                                        "extension lever2 + span veto 0.35) on open slices after the "
                                        "customer declared the single tokens-F1 relaxation 0.002.",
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
