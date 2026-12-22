"""Series 45: clause-level wu + multi-span localization over the frozen compact product.

Continuation of series 44 (tools/rule44.py, fifth held measurement: fragments 0.4515,
tokens 0.4663, answers 0.6316/0.3720 on held-351). Wave 45 adds two levers on top of
the 43b base gate (veto wu<0.14, whole-answer extent wu>=0.84, add-side all-numbers-absent):

  lever 1  clause-level wu: each C1 sentence is split into clauses by [,;:—–]
           (each part stripped, kept if len >= 10, inclusive absolute coordinates);
           clause wu is the same deterministic scorer applied to the clause text.
  lever 2  multi-span: max_spans may be 2 or 3; selection objective on the open slices
           maximises min(delta_F1 partial-gold, delta_F1 multi-gold) of gold_v3-551.

Selected on open slices only (val-150 + gold_v3-551), see docs/reports/release45/plan.md:
  variant nonov, max_spans 1, t_loc 0.805, t_cl None (clauses switched off).

Result of the selection: every clause threshold (t_cl != None) fails the hard
constraints on the open slices (narrow clause spans lose gold fragments: g3 coverage
0.5044 at t_cl=0.85 vs 0.5400 with t_cl=None), and max_spans 2-3 never improves the
primary criterion. The selected configuration coincides with series 44 on every open
pair (0 coordinate differences on 150 + 551 pairs), so the sixth held measurement
reproduces the fifth by construction.

Rule (base gate = series 43b):
  if frozen product returned no spans (unmarked pair):
      if all numbers of the answer are absent from the document: [whole-answer span]
      return []
  else (flagged pair):
      if wu(answer) < 0.14:  return []
      if wu(answer) >= 0.84: return [whole-answer span, top-risk product attributes]
      candidates = C1 sentences with wu >= t_loc  plus  clauses with wu >= t_cl
      sort (-wu, left, right), dedupe coordinates, take first max_spans,
      drop those overlapping a product span or an already accepted candidate;
      return product spans + accepted candidates (attributes from top-risk product span)

Modes:
  open  measure baseline, 42b, 43b, 44 and the 45 rule on the two open slices
  dry   same, writing the evidence JSON file
  once  reconstruct held-351 in memory from the pinned git blob, verify digests,
        measure once, write only aggregate counters.

Run with the pinned environment:
  PYTHONHASHSEED=0 /tmp/venv_pin/bin/python -m tools.rule45 dry --out out/rule45
  PYTHONHASHSEED=0 /tmp/venv_pin/bin/python -m tools.rule45 once --out out/rule45
"""
import argparse
import datetime
import hashlib
import json
import re
import sys
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from spanver.protocol_candidates import SENTENCE_RE, MIN_FRAGMENT  # noqa: E402
from tools import rule42  # noqa: E402
from tools import rule42b  # noqa: E402
from tools import rule43b  # noqa: E402
from tools import rule44  # noqa: E402

VETO_THRESHOLD = rule43b.VETO_THRESHOLD    # 0.14 (series 43b)
WHOLE_THRESHOLD = rule43b.WHOLE_THRESHOLD  # 0.84 (series 43b)
T_LOC = 0.805                              # sentence-level wu threshold (selected in wave 44, kept)
T_CL = None                                # clause threshold: selected None (clauses off)
MAX_SPANS = 1                              # selected 1 (multi-span lever rejected on open slices)
VARIANT = "nonov"                          # slice top max_spans, then drop overlapping
ADD_FRAC = rule43b.ADD_FRAC
ADD_MIN_NUMS = rule43b.ADD_MIN_NUMS
CLAUSE_SPLIT_RE = re.compile(r"[,;:—–]")
PACKAGE_SHA = rule42.PACKAGE_SHA
METHOD_ID = "series45-clause-wu-multispan-v1"


def now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


def sha(content_bytes):
    return hashlib.sha256(content_bytes).hexdigest()


class DocScore(rule44.DocScore):
    """Same deterministic wu scorer as tools.rule42.unsupported_share."""


def answer_sentences(text):
    return rule44.answer_sentences(text)


def clause_spans(text, sentences=None, minlen=MIN_FRAGMENT):
    """Split each C1 sentence into clauses by [,;:—–]; strip, keep len >= minlen, inclusive coords."""
    if sentences is None:
        sentences = answer_sentences(text)
    out = []
    for (sl, sr, st) in sentences:
        pos = 0
        parts = []
        for m in CLAUSE_SPLIT_RE.finditer(st):
            parts.append((pos, m.start()))
            pos = m.end()
        parts.append((pos, len(st)))
        for a, b in parts:
            piece = st[a:b]
            stripped = piece.strip()
            if len(stripped) < minlen:
                continue
            off = piece.find(stripped)
            l = sl + a + (off if off >= 0 else 0)
            out.append((l, l + len(stripped) - 1, stripped))
    return out


def happens(candidates, spans, max_spans, answer):
    """Sort (-wu, left, right), dedupe coordinates, slice max_spans, drop overlapping."""
    ordered = sorted(candidates, key=lambda c: (-c["wu"], c["l"], c["r"]))
    seen = set()
    uniq = []
    for c in ordered:
        key = (c["l"], c["r"])
        if key in seen:
            continue
        seen.add(key)
        uniq.append(c)
    accepted = []
    for c in uniq[:max_spans]:
        cand = dict(start=int(c["l"]), end=int(c["r"]))
        if any(rule44.overlaps(cand, dict(start=int(s["start"]), end=int(s["end"]))) for s in spans):
            continue
        if any(rule44.overlaps(cand, dict(start=int(a["l"]), end=int(a["r"]))) for a in accepted):
            continue
        accepted.append(c)
    return accepted


def passing(score, answer, t_loc=T_LOC, t_cl=T_CL, max_spans=MAX_SPANS):
    sents = answer_sentences(answer)
    cands = []
    if t_loc is not None:
        for (l, r, text) in sents:
            w = score.wu(text)
            if w >= t_loc:
                cands.append(dict(l=l, r=r, wu=w))
    if t_cl is not None:
        for (l, r, text) in clause_spans(answer, sents):
            w = score.wu(text)
            if w >= t_cl:
                cands.append(dict(l=l, r=r, wu=w))
    if not cands:
        return []
    return happens(cands, [], max_spans, answer)


def transform(spans, answer, document, veto=VETO_THRESHOLD, whole=WHOLE_THRESHOLD,
              t_loc=T_LOC, t_cl=T_CL, max_spans=MAX_SPANS):
    """Series 43b gate + clause/sentence wu localization (variant nonov)."""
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
    if u >= whole:
        expanded = rule44.whole_span_from_product(spans, answer)
        if expanded is not None:
            return [expanded]
    accepted = passing(score, answer, t_loc=t_loc, t_cl=t_cl, max_spans=max_spans)
    if not accepted:
        return list(spans)
    # re-filter against the actual product spans (passing() had no product spans)
    accepted = [c for c in accepted
                if not any(rule44.overlaps(dict(start=int(c["l"]), end=int(c["r"])), s) for s in spans)]
    if not accepted:
        return list(spans)
    attrs = rule44.top_risk_span(spans)
    return list(spans) + [dict(start=int(c["l"]), end=int(c["r"]), risk=attrs["risk"],
                               type=attrs["type"], confidence=attrs["confidence"]) for c in accepted]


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


def measure(rows, raw_predictor, label, with_refs=True):
    """One pass over rows: baseline, 42b, 43b, 44 references and the 45 rule; counters only."""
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

    def ruled45(pair):
        return transform(cached(pair), pair["model_output"], pair["document_text"])

    def ruled44(pair):
        return transform_44(cached(pair), pair["model_output"], pair["document_text"])

    def ruled43(pair):
        return transform_43b(cached(pair), pair["model_output"], pair["document_text"])

    def ruled42(pair):
        return transform_42b(cached(pair), pair["model_output"], pair["document_text"])

    baseline = r39.metrics(rows, raw)
    ruled_res = r39.metrics(rows, ruled45)

    def verdicts(m):
        return {k: r39.verdict(m, k) for k in ("span_coverage", "span_coverage_1to1", "span_strict")}

    res = dict(label=label, n_pairs=len(rows), baseline=baseline, rule=ruled_res,
               baseline_verdicts=verdicts(baseline), rule_verdicts=verdicts(ruled_res))
    if with_refs:
        ref43 = r39.metrics(rows, ruled43)
        ref44 = r39.metrics(rows, ruled44)
        ref42 = r39.metrics(rows, ruled42)
        res["ref42b"] = ref42
        res["ref43b"] = ref43
        res["ref44"] = ref44
        res["ref42b_verdicts"] = verdicts(ref42)
        res["ref43b_verdicts"] = verdicts(ref43)
        res["ref44_verdicts"] = verdicts(ref44)
    return res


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
    for key in ("ref42b", "ref43b", "ref44"):
        if key in res:
            out[key] = summarize_block(res[key])
    return out


def print_result(res):
    keys = [("baseline", "base"), ("ref42b", "rule42b"), ("ref43b", "rule43b"), ("ref44", "rule44"),
            ("rule", "rule45")]
    for key, name in keys:
        if key not in res:
            continue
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
    parser.add_argument("--out", default="out/rule45")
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
            rule="series-43b gate (veto wu<0.14, whole-answer extent wu>=0.84, add-side all-numbers-absent) "
                 "plus sentence/clause wu localization: on flagged non-vetoed non-whole pairs, candidates = "
                 "C1 sentences with wu >= t_loc plus clauses (split by [,;:—–], strip, min 10 chars) with "
                 "wu >= t_cl; sort (-wu, left, right), take first max_spans, drop those overlapping a product "
                 "span or an accepted candidate (variant nonov)",
            veto_threshold=VETO_THRESHOLD, whole_threshold=WHOLE_THRESHOLD,
            t_loc=T_LOC, t_cl=T_CL, max_spans=MAX_SPANS, variant=VARIANT,
            add_rule=dict(frac=ADD_FRAC, min_nums=ADD_MIN_NUMS, span="whole", kind="all_answer_numbers_absent"),
            score="wu = 1 - |text_stems ∩ window_stems| / |text_stems|; "
                  "window = top-2 document sentences by IDF-weighted stem overlap / (1+0.012*|stems|); "
                  "applied to the whole answer, to each C1 sentence and to each clause separately")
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
        res = measure(rows, raw, "held", with_refs=True)
        print_result(res)
        payload = dict(utc=now(), mode="once", method_id=METHOD_ID,
                       package_sha256=PACKAGE_SHA, configuration=configuration,
                       measurement_note="sixth measurement of the held part; all previous ones disclosed "
                                        "(series 40 baseline + pad40@0.34, series 42 wu<0.08, series 42b "
                                        "wu<0.08 + whole@0.86, series 43b wu<0.14 + whole@0.84 + "
                                        "all-numbers-absent, series 44 sentence wu>=0.805 nonov ms=1); "
                                        "wave 43 did not measure held. The selected wave-45 configuration "
                                        "(t_cl=None, ms=1, t_loc=0.805) coincides with series 44 on every "
                                        "open pair (0 coordinate diffs), so this run reproduces the fifth "
                                        "measurement by construction",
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
