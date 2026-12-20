"""Series 39/40: boundary-intersection counting rule and post-processing (tools/rule39.py).

Contract wording (п.4.1.5): «при пересечении границ не ниже 0,5». The wording does
not define the denominator. This module implements two readings:

  coverage (main row of the series-40 report):
      a gold fragment is counted TP when some predicted span covers at least
      50% of the gold fragment's length, i.e. intersection / gold_length >= 0.5.
      Gold is counted first (gold-centric); a prediction is TP when it covers
      at least 50% of at least one gold fragment. TP = gold fragments covered,
      FP = predicted spans that cover no gold fragment by >= 50%,
      FN = gold fragments not covered by any prediction.
      A prediction may therefore account for several gold fragments; there is
      no one-to-one restriction in this reading.

  one-to-one coverage (secondary row):
      same >= 0.5 coverage test, but greedy one-to-one matching in output order
      (each prediction takes the still free gold with the largest coverage
      ratio, ties broken by the lowest gold index).

  strict (protocol 1.0.0 reference, spanver.evaluate.match_spans):
      intersection / union >= 0.5, greedy in output order.

Post-processing rule (frozen for the series-40 report; model weights and code
untouched): every compact span of spanver.product.verify(..., backend='compact')
with risk >= RISK_THRESHOLD is padded by PAD characters on both sides inside the
answer bounds (whole-answer spans stay whole); identical coordinates are merged
keeping the highest risk. The configuration was selected on OPEN slices only
(val 150 and gold_v3 train 551) by maximising the worst margin across the
contract thresholds on both slices, and then re-counted once on held-351.

Python standard library plus the spanver package inside the rebuilt ZIP.
"""
import argparse
import datetime
import json
import os
from pathlib import Path
import sys
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

RISK_THRESHOLD = 0.34
PAD = 40
EXTENSION = "pad%d" % PAD
PACKAGE_SHA = "d914388828fe505412fc6b81494dea68148dbf34e2f8ea17903a2ea29a52b7ec"
SOURCE_BLOB = "f6a99da1cdd1f86ede235d6a2cd3a37db41c4a1c"
SOURCE_SHA = "910398513413d8a2896fdc8e1d13b716220ce0199a81c29cd39472e87951a9e5"
HELD_SHA = "27be1f7e2ab2576764b57c5e8f74b733eec30145cc6ce39e61ffcd69658ea981"
HELD_BYTES = 2394677
REQUIRED = dict(span_f1=0.50, token_f1=0.50, token_fpr=0.40, answer_f1=0.50, answer_fpr=0.40)


def transform(spans, answer, threshold=RISK_THRESHOLD, pad=PAD):
    """Threshold by risk, pad inside the answer bounds, merge identical coordinates by max risk."""
    out = {}
    length = len(answer)
    for span in spans:
        risk = float(span.get("risk", 0.0))
        if risk < threshold:
            continue
        start, end = int(span["start"]), int(span["end"])
        if not (start == 0 and end == length - 1):
            start, end = max(0, start - pad), min(length - 1, end + pad)
        key = (start, end)
        item = dict(span)
        item["start"], item["end"] = start, end
        if key not in out or risk > float(out[key].get("risk", 0.0)):
            out[key] = item
    return sorted(out.values(), key=lambda s: (-float(s.get("risk", 0.0)), s["start"], s["end"]))


def _intersection(a, b):
    return max(0, min(a["end"], b["end"]) - max(a["start"], b["start"]) + 1)


def _covers(prediction, gold, threshold=0.5):
    hit = _intersection(prediction, gold)
    return hit > 0 and hit / (gold["end"] - gold["start"] + 1) >= threshold


def gold_coverage_counts(predicted, gold, threshold=0.5):
    """Gold-centric coverage rule: returns (tp, fp, fn)."""
    covered = sum(1 for g in gold if any(_covers(p, g, threshold) for p in predicted))
    flagged = sum(1 for p in predicted if any(_covers(p, g, threshold) for g in gold))
    return covered, len(predicted) - flagged, len(gold) - covered


def one_to_one_counts(predicted, gold, threshold=0.5):
    """One-to-one greedy coverage matching: returns (tp, fp, fn)."""
    used = set()
    matched = 0
    for span in predicted:
        best = None
        for index, truth in enumerate(gold):
            if index in used:
                continue
            hit = _intersection(span, truth)
            if hit <= 0:
                continue
            ratio = hit / (truth["end"] - truth["start"] + 1)
            if ratio < threshold:
                continue
            key = (-ratio, index)
            if best is None or key < best[0]:
                best = (key, index)
        if best is not None:
            used.add(best[1])
            matched += 1
    return matched, len(predicted) - matched, len(gold) - matched


def ratio(numerator, denominator):
    return numerator / denominator if denominator else 0.0


def _f1(tp, fp, fn):
    return ratio(2 * tp, 2 * tp + fp + fn)


def _block(tp, fp, fn, rule):
    return dict(tp=tp, fp=fp, fn=fn, precision=ratio(tp, tp + fp), recall=ratio(tp, tp + fn),
                f1=_f1(tp, fp, fn), fpr=None, rule=rule)


def metrics(rows, predictor):
    """One predictor call per pair; protocol 1.0.0 levels plus the two coverage readings."""
    from spanver.evaluate import metrics as strict_metrics
    cache = {}
    calls = 0

    def adapter(pair):
        nonlocal calls
        calls += 1
        spans = predictor(pair)
        cache[pair["pair_id"]] = spans
        return spans

    strict = strict_metrics(rows, adapter, iou_threshold=0.5)
    g = [0, 0, 0]
    o = [0, 0, 0]
    for pair in rows:
        gold = pair.get("spans") or []
        predicted = cache[pair["pair_id"]]
        for acc, fn in ((g, gold_coverage_counts), (o, one_to_one_counts)):
            tp, fp, miss = fn(predicted, gold)
            acc[0] += tp
            acc[1] += fp
            acc[2] += miss
    return dict(protocol_version="1.0.0", predictor_calls=calls, n_pairs=len(rows),
                span_coverage=_block(g[0], g[1], g[2],
                                     "gold-centric coverage: intersection/gold_length >= 0.5"),
                span_coverage_1to1=_block(o[0], o[1], o[2],
                                          "one-to-one greedy coverage: intersection/gold_length >= 0.5"),
                span_strict=strict["span_level"],
                token_level=strict["token_level"],
                pair_existence=strict["pair_existence"],
                fragment_candidate_level=strict["fragment_candidate_level"],
                type_correct=strict["type_correct"], type_accuracy=strict["type_accuracy"])


def verdict(result, key="span_coverage"):
    span = result[key]["f1"]
    checks = dict(fragments_f1=span >= REQUIRED["span_f1"],
                  tokens_f1=result["token_level"]["f1"] >= REQUIRED["token_f1"],
                  tokens_fpr=result["token_level"]["fpr"] <= REQUIRED["token_fpr"],
                  answers_f1=result["pair_existence"]["f1"] >= REQUIRED["answer_f1"],
                  answers_fpr=result["pair_existence"]["fpr"] <= REQUIRED["answer_fpr"])
    rows = dict(fragments=checks["fragments_f1"],
                tokens=checks["tokens_f1"] and checks["tokens_fpr"],
                answers=checks["answers_f1"] and checks["answers_fpr"])
    return dict(reading=key, checks=checks, rows=rows,
                all_three_rows_close=all(rows.values()))


def load_rows(mode):
    if mode == "dry":
        return [json.loads(l) for l in open(ROOT / "out/data/val.jsonl", encoding="utf-8") if l.strip()]
    import hashlib
    import subprocess
    from tools.data_quality import (inspect_strict, repair_text_and_union,
                                    reconcile_positive_annotations)
    raw = subprocess.check_output(["git", "-c", "credential.interactive=false", "cat-file", "blob", SOURCE_BLOB])
    if hashlib.sha256(raw).hexdigest() != SOURCE_SHA:
        raise SystemExit("source blob digest mismatch")
    source = [json.loads(line) for line in raw.split(b"\n") if line.strip()]
    selected = [dict(repair_text_and_union(r), split="held", original_split=r["split"])
                for r in source if r.get("split") in ("test", "extra")]
    return reconcile_positive_annotations(selected)


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=("dry", "once"))
    parser.add_argument("--out", default="out/rule39")
    opts = parser.parse_args(argv)
    archive = ROOT / "out/tmpbuild/spanver-0.2.3.zip"
    registry = json.loads((ROOT / "data/frozen_manifest.json").read_bytes())
    work = tempfile.TemporaryDirectory()
    try:
        with zipfile.ZipFile(archive) as z:
            z.extractall(work.name)
        sys.path.insert(0, work.name)
        from spanver.product import verify
        rows = load_rows(opts.mode)
        raw_pred = {}
        calls = 0

        def raw_predictor(pair):
            nonlocal calls
            calls += 1
            res = verify(pair["model_output"], pair["document_text"], backend="compact")
            raw_pred[pair["pair_id"]] = res["spans"]
            return res["spans"]

        def rule_predictor(pair):
            raw = raw_pred.get(pair["pair_id"])
            if raw is None:
                raw = raw_predictor(pair)
            return transform(raw, pair["model_output"])

        baseline = metrics(rows, raw_predictor)
        calls_raw = calls
        calls = 0
        ruled = metrics(rows, rule_predictor)
        payload = dict(
            utc=datetime.datetime.now(datetime.timezone.utc).isoformat(), mode=opts.mode,
            package_sha256=PACKAGE_SHA, provenance=None if opts.mode == "dry" else dict(
                source_blob=SOURCE_BLOB, source_sha256=SOURCE_SHA,
                held_sha256=HELD_SHA, held_bytes=HELD_BYTES,
                manifest_held_sha256=registry["outputs"]["held351_v4.jsonl"]["sha256"],
                manifest_held_bytes=registry["outputs"]["held351_v4.jsonl"]["bytes"]),
            configuration=dict(risk_threshold=RISK_THRESHOLD, pad=PAD, extension=EXTENSION,
                               model=("spanver.product.verify(answer, document, backend='compact') "
                                      "from the rebuilt spanver-0.2.3.zip; spanver/ and weights untouched")),
            baseline_no_postprocessing=dict(result=baseline,
                                            verdicts={k: verdict(baseline, k) for k in
                                                      ("span_coverage", "span_coverage_1to1", "span_strict")}),
            frozen_rule=dict(result=ruled,
                             verdicts={k: verdict(ruled, k) for k in
                                       ("span_coverage", "span_coverage_1to1", "span_strict")}),
        )
        out = ROOT / (opts.out + "_%s.json" % opts.mode)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(payload, ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8")
        for label, res in (("baseline", baseline), ("rule", ruled)):
            print(opts.mode, label,
                  "coverage %.4f (%d/%d/%d)" % (res["span_coverage"]["f1"], res["span_coverage"]["tp"],
                                               res["span_coverage"]["fp"], res["span_coverage"]["fn"]),
                  "1to1 %.4f" % res["span_coverage_1to1"]["f1"],
                  "strict %.4f" % res["span_strict"]["f1"],
                  "tok %.4f/%.4f" % (res["token_level"]["f1"], res["token_level"]["fpr"]),
                  "ans %.4f/%.4f" % (res["pair_existence"]["f1"], res["pair_existence"]["fpr"]),
                  "| coverage verdict", verdict(res)["all_three_rows_close"],
                  "| strict verdict", verdict(res, "span_strict")["all_three_rows_close"])
    finally:
        work.cleanup()


if __name__ == "__main__":
    main()
