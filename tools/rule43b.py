"""Series 43b: bilateral gate + add-side rule over the frozen compact product (tools/rule43b.py).

Continuation of series 43 (negative, commit 48246f2) under the *amended* condition (b):
fragments F1 delta on the partial-gold subset of gold_v3 must be >= 0 in every
doc-isolated fold, strictly > 0 in at least one, and the subset total must beat the
frozen baseline 0.2.3.

Rule (selected on open slices only, see docs/reports/release43b/plan.md):
  u = unsupported_share(answer, document)       (same score as tools/rule42.py)

  if frozen product returned no spans ("add side", unmarked pairs only):
      if numbers(answer) is non-empty and ALL numbers of the answer are absent
         from the document (fraction 1.0, min 1 number):
             return [whole-answer span  (start=0, end=len(answer)-1, risk=0.5)]
      return []
  else ("gate side", product flagged the pair):
      if u <  0.14:  return []                        # veto: document supports the answer
      if u >= 0.84:  return [whole-answer span]       # whole-answer extent, top-risk attributes
      return product spans unchanged                  # point error

Nothing is ever added to clean pairs on the gate side: the veto and expansion branches
require a frozen-product flag; the add side only fires where the product returned [].
The frozen product spanver.product.verify(..., backend='compact') is untouched; spanver/,
weights, package.sha256, docs/protocol.md, data/ and the evaluator are untouched.

Modes:
  open  measure baseline, series-42b reference and the 43b rule on the two open slices
  dry   same, writing the evidence JSON file
  once  reconstruct held-351 in memory from the pinned git blob, verify digests,
        measure once, write only aggregate counters.

Run with the pinned environment:
  PYTHONHASHSEED=0 /tmp/venv_pin/bin/python -m tools.rule43b dry --out out/rule43b
  PYTHONHASHSEED=0 /tmp/venv_pin/bin/python -m tools.rule43b once --out out/rule43b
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

from tools import rule42  # noqa: E402
from tools import rule42b  # noqa: E402

VETO_THRESHOLD = 0.14      # wu < 0.14 -> veto (selected on open slices + 5 doc-isolated folds)
WHOLE_THRESHOLD = 0.84     # wu >= 0.84 -> whole-answer extent
ADD_FRAC = 1.0             # add side: fraction of answer numbers absent from the document
ADD_MIN_NUMS = 1           # add side: minimum count of answer numbers
PACKAGE_SHA = rule42.PACKAGE_SHA
METHOD_ID = "series43b-bilateral-gate-add-v1"

WORDNUM = {"один": 1, "одна": 1, "одно": 1, "два": 2, "две": 2, "три": 3, "четыре": 4, "пять": 5,
           "шесть": 6, "семь": 7, "восемь": 8, "девять": 9, "десять": 10, "десяток": 10,
           "сотня": 100, "сто": 100, "тысяча": 1000, "тысячи": 1000, "миллион": 1000000,
           "миллионы": 1000000, "миллиард": 1000000000}
NUM_RE = re.compile(r"(?<![\w.,])\d+(?:[.,]\d+)?(?![\w])")
_LETTERS_RE = re.compile(r"[а-яё]+")


def now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


def sha(content_bytes):
    return hashlib.sha256(content_bytes).hexdigest()


def norm_num(s):
    s = s.replace(",", ".").strip("0").rstrip(".")
    return s or "0"


def numbers(text):
    """Numbers of a text: arabic tokens (normalised , -> .) and Russian word numerals."""
    out = set()
    for m in NUM_RE.finditer(text):
        out.add(norm_num(m.group()))
    for w in _LETTERS_RE.findall(text.lower()):
        if w in WORDNUM:
            out.add(str(WORDNUM[w]))
    return out


def unsupported_share(answer, document):
    return rule42.unsupported_share(answer, document)


def top_risk_span(spans):
    return sorted(spans, key=lambda s: (-float(s.get("risk", 0.0)), int(s["start"]), int(s["end"])))[0]


def whole_span_from_product(spans, answer):
    """Whole-answer span keeping type/risk/confidence of the top-risk product span."""
    if not answer or not spans:
        return None
    whole = dict(top_risk_span(spans))
    whole["start"] = 0
    whole["end"] = len(answer) - 1
    return whole


def add_side_fires(answer, document, frac=ADD_FRAC, min_nums=ADD_MIN_NUMS):
    """All numbers of the answer are absent from the document (fraction >= frac, count >= min_nums)."""
    ans = numbers(answer)
    if len(ans) < min_nums or not ans:
        return False
    absent = ans - numbers(document)
    return len(ans) > 0 and (len(absent) / len(ans)) >= frac


def add_side_span(answer):
    if not answer:
        return None
    return dict(start=0, end=len(answer) - 1, risk=0.5, type="unsupported_addition", confidence=0.5)


def transform(spans, answer, document, veto=VETO_THRESHOLD, whole=WHOLE_THRESHOLD,
              add_frac=ADD_FRAC, add_min_nums=ADD_MIN_NUMS):
    """Gate side (veto / whole / keep) on flagged pairs, add side on unmarked pairs."""
    if not spans:
        if add_side_fires(answer, document, add_frac, add_min_nums):
            span = add_side_span(answer)
            if span is not None:
                return [span]
        return []
    u = unsupported_share(answer, document)
    if u < veto:
        return []
    if u >= whole:
        expanded = whole_span_from_product(spans, answer)
        if expanded is not None:
            return [expanded]
    return list(spans)


def transform_42b(spans, answer, document):
    return rule42b.transform(spans, answer, document)


def raw_predictor_for(verify):
    return rule42.raw_predictor_for(verify)


def load_open_rows():
    return rule42.load_open_rows()


def load_held_rows():
    return rule42.load_held_rows()


def measure(rows, raw_predictor, label):
    """One pass over rows: frozen baseline, series-42b reference and the 43b rule; counters only."""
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

    def ref42b(pair):
        return transform_42b(cached(pair), pair["model_output"], pair["document_text"])

    def ruled(pair):
        return transform(cached(pair), pair["model_output"], pair["document_text"])

    baseline = r39.metrics(rows, raw)
    ref = r39.metrics(rows, ref42b)
    ruled_res = r39.metrics(rows, ruled)

    def verdicts(m):
        return {k: r39.verdict(m, k) for k in ("span_coverage", "span_coverage_1to1", "span_strict")}

    return dict(label=label, n_pairs=len(rows), baseline=baseline, ref42b=ref, rule=ruled_res,
                baseline_verdicts=verdicts(baseline), ref42b_verdicts=verdicts(ref),
                rule_verdicts=verdicts(ruled_res))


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
    return dict(label=res["label"], n_pairs=res["n_pairs"],
                baseline=summarize_block(res["baseline"]),
                ref42b=summarize_block(res["ref42b"]),
                rule=summarize_block(res["rule"]))


def print_result(res):
    for key in ("baseline", "ref42b", "rule"):
        m = res[key]
        name = {"baseline": "base", "ref42b": "rule42b", "rule": "rule43b"}[key]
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
    parser.add_argument("--out", default="out/rule43b")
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
            rule="if frozen product returned []: add whole-answer span when all numbers of the answer "
                 "are absent from the document; else (flagged pair): drop the flag when wu < 0.14; "
                 "expand its top-risk span to the whole answer when wu >= 0.84; otherwise keep the spans",
            veto_threshold=VETO_THRESHOLD, whole_threshold=WHOLE_THRESHOLD,
            add_rule=dict(frac=ADD_FRAC, min_nums=ADD_MIN_NUMS, span="whole", kind="all_answer_numbers_absent"),
            score="wu = 1 - |answer_stems ∩ window_stems| / |answer_stems|; "
                  "window = top-2 document sentences by IDF-weighted stem overlap / (1+0.012*|stems|); "
                  "numbers = arabic tokens (,'.') normalised and Russian word numerals")
        if opts.mode in ("open", "dry"):
            val, g3 = load_open_rows()
            res_val = measure(val, raw, "val")
            res_g3 = measure(g3, raw, "g3")
            print_result(res_val)
            print_result(res_g3)
            payload = dict(utc=now(), mode=opts.mode, method_id=METHOD_ID,
                           package_sha256=PACKAGE_SHA,
                           configuration=configuration,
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
                       package_sha256=PACKAGE_SHA,
                       configuration=configuration,
                       measurement_note="fourth measurement of the held part; all previous ones disclosed "
                                        "(series 40 baseline + pad40@0.34, series 42 wu<0.08, series 42b "
                                        "wu<0.08 + whole@0.86); wave 43 did not measure held",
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
