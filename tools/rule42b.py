"""Series 42b (dobilka): claim-substantiation veto + adaptive extent expansion (tools/rule42b.py).

Builds on the confirmed series-42 veto (tools/rule42.py, wu < 0.08) and adds a second
decision on the *same* claim-substantiation score:

  u = unsupported_share(answer, document)   (series-42 score: share of the answer's
      content stems absent from the best document window, top-2 sentences by IDF overlap)
  u <  0.08  -> veto: the document substantially supports the whole answer -> []
  u >= 0.86  -> extent=whole: the whole answer is unsupported by the document ->
                expand the frozen product's top-risk span to the whole answer
  otherwise  -> keep the frozen product's spans unchanged (point-error signal)

Nothing is ever added to clean pairs: both branches require a frozen-product flag.
The frozen product spanver.product.verify(..., backend='compact') is untouched; spanver/,
weights, package.sha256, docs/protocol.md, data/ and the evaluator are untouched.

Modes:
  open  measure baseline, veto-only and the 42b rule on the two open slices
  dry   same, writing the evidence JSON file
  once  reconstruct held-351 in memory from the pinned git blob, verify digests,
        measure once, write only aggregate counters.

Run with the pinned environment:
  PYTHONHASHSEED=0 /tmp/venv_pin/bin/python -m tools.rule42b dry --out out/rule42b
  PYTHONHASHSEED=0 /tmp/venv_pin/bin/python -m tools.rule42b once --out out/rule42b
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

WU_THRESHOLD = rule42.WU_THRESHOLD   # 0.08 (veto; series 42, fold-stable on g3)
EXPAND_THRESHOLD = 0.86              # extent=whole; chosen on gold_v3 551 only, fold-stable (0.84..0.90)
PACKAGE_SHA = rule42.PACKAGE_SHA
METHOD_ID = "series42b-claim-veto-extent-v1"


def now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


def sha(content_bytes):
    return hashlib.sha256(content_bytes).hexdigest()


def unsupported_share(answer, document):
    return rule42.unsupported_share(answer, document)


def top_risk_span(spans):
    return sorted(spans, key=lambda s: (-float(s.get("risk", 0.0)), int(s["start"]), int(s["end"])))[0]


def expand_to_whole(spans, answer):
    """Replace the top-risk product span with a whole-answer span, keeping its type/risk/confidence."""
    if not answer or not spans:
        return None
    whole = dict(top_risk_span(spans))
    whole["start"] = 0
    whole["end"] = len(answer) - 1
    return whole


def transform(spans, answer, document, threshold=WU_THRESHOLD, expand=EXPAND_THRESHOLD):
    """Veto / expand / keep, driven only by the document-supported share of the answer."""
    if not spans:
        return []
    u = unsupported_share(answer, document)
    if u < threshold:
        return []
    if u >= expand:
        whole = expand_to_whole(spans, answer)
        if whole is not None:
            return [whole]
    return list(spans)


def transform_veto_only(spans, answer, document, threshold=WU_THRESHOLD):
    return rule42.transform(spans, answer, document, threshold=threshold)


def raw_predictor_for(verify):
    return rule42.raw_predictor_for(verify)


def load_open_rows():
    return rule42.load_open_rows()


def load_held_rows():
    return rule42.load_held_rows()


def measure(rows, raw_predictor, label):
    """One pass over rows: frozen baseline, veto-only (series 42) and the 42b rule; counters only."""
    import tools.rule39 as r39
    cache = {}

    def raw(pair):
        spans = raw_predictor(pair)
        cache[pair["pair_id"]] = spans
        return spans

    def vetoed(pair):
        raw_spans = cache.get(pair["pair_id"])
        if raw_spans is None:
            raw_spans = raw(pair)
        return transform_veto_only(raw_spans, pair["model_output"], pair["document_text"])

    def ruled(pair):
        raw_spans = cache.get(pair["pair_id"])
        if raw_spans is None:
            raw_spans = raw(pair)
        return transform(raw_spans, pair["model_output"], pair["document_text"])

    baseline = r39.metrics(rows, raw)
    veto = r39.metrics(rows, vetoed)
    ruled = r39.metrics(rows, ruled)

    def verdicts(m):
        return {k: r39.verdict(m, k) for k in ("span_coverage", "span_coverage_1to1", "span_strict")}

    return dict(label=label, n_pairs=len(rows), baseline=baseline, veto_only=veto, rule=ruled,
                baseline_verdicts=verdicts(baseline), veto_only_verdicts=verdicts(veto),
                rule_verdicts=verdicts(ruled))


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
                veto_only=summarize_block(res["veto_only"]),
                rule=summarize_block(res["rule"]))


def print_result(res):
    for key in ("baseline", "veto_only", "rule"):
        m = res[key]
        name = {"baseline": "base", "veto_only": "veto", "rule": "rule42b"}[key]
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
    parser.add_argument("--out", default="out/rule42b")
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
                           wu_threshold=WU_THRESHOLD, expand_threshold=EXPAND_THRESHOLD,
                           configuration=dict(
                               rule="if frozen-product flag: drop it when wu < 0.08; expand its top-risk "
                                    "span to the whole answer when wu >= 0.86; otherwise keep the spans",
                               veto_threshold=WU_THRESHOLD, expand_threshold=EXPAND_THRESHOLD,
                               score="wu = 1 - |answer_stems ∩ window_stems| / |answer_stems|; "
                                     "window = top-2 document sentences by IDF-weighted stem overlap / (1+0.012*|stems|)"),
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
                       wu_threshold=WU_THRESHOLD, expand_threshold=EXPAND_THRESHOLD,
                       measurement_note="third measurement of the held part; all previous ones disclosed "
                                        "(series 40 pad40@0.34, series 42 wu<0.08, plus the frozen baseline rows)",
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
