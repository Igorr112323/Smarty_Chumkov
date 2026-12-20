"""Local development harness for series 39: two matching rules, val only by default.

Rules (both reported, never mixed):
  coverage >= 0.5 : a predicted span matches a gold fragment when it covers at
                    least half of that fragment's characters (one-to-one greedy,
                    best coverage first). Strictly weaker than IoU.
  IoU >= 0.5      : the frozen protocol rule (spanver.evaluate.metrics).

Only aggregate counters are printed. No per-pair dumps.
"""
from __future__ import annotations
import argparse, json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from spanver.evaluate import metrics, covered_tokens, token_positions  # noqa: E402


def read(path):
    with open(path, encoding="utf-8") as handle:
        return [json.loads(line) for line in handle if line.strip()]


def _conf(tp, fp, fn, tn=None):
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    return dict(tp=tp, fp=fp, fn=fn, tn=tn,
                precision=round(precision, 6), recall=round(recall, 6),
                f1=round(2 * tp / (2 * tp + fp + fn) if 2 * tp + fp + fn else 0.0, 6),
                fpr=round(fp / (fp + tn), 6) if tn is not None and fp + tn else (None if tn is None else 0.0))


def coverage_metrics(rows, predictor, threshold=0.5):
    """Same levels as protocol 1.0.0, but span matching by gold coverage."""
    tp = fp = fn = 0
    token_tp = token_fp = token_fn = token_tn = 0
    pair_tp = pair_fp = pair_fn = pair_tn = 0
    universe_tp = universe_fp = universe_fn = universe_tn = 0
    from spanver.protocol_candidates import candidate_spans
    from spanver.evaluate import iou
    for row in rows:
        answer = row.get("model_output") or ""
        gold = row.get("spans") or []
        predicted = predictor(row)
        used = set()
        matched = 0
        for span in predicted:
            best = None
            for index, truth in enumerate(gold):
                if index in used:
                    continue
                inter = min(span["end"], truth["end"]) - max(span["start"], truth["start"]) + 1
                if inter <= 0:
                    continue
                coverage = inter / (truth["end"] - truth["start"] + 1)
                if coverage < threshold:
                    continue
                key = (-coverage, -iou(span["start"], span["end"], truth["start"], truth["end"]), index)
                if best is None or key < best[0]:
                    best = (key, index)
            if best is not None:
                used.add(best[1])
                matched += 1
        tp += matched
        fp += len(predicted) - matched
        fn += len(gold) - matched
        actual_pair = bool(gold)
        predicted_pair = bool(predicted)
        if actual_pair and predicted_pair:
            pair_tp += 1
        elif predicted_pair:
            pair_fp += 1
        elif actual_pair:
            pair_fn += 1
        else:
            pair_tn += 1
        gold_tokens = covered_tokens(answer, [(s["start"], s["end"]) for s in gold])
        predicted_tokens = covered_tokens(answer, [(s["start"], s["end"]) for s in predicted])
        token_tp += len(gold_tokens & predicted_tokens)
        token_fp += len(predicted_tokens - gold_tokens)
        token_fn += len(gold_tokens - predicted_tokens)
        token_tn += len(token_positions(answer)) - len(gold_tokens | predicted_tokens)
        selected = {(s["start"], s["end"]) for s in predicted}
        for start, end, _fragment in candidate_spans(answer):
            actual = any(iou(start, end, s["start"], s["end"]) >= 0.5 for s in gold)
            flagged = (start, end) in selected
            if actual and flagged:
                universe_tp += 1
            elif flagged:
                universe_fp += 1
            elif actual:
                universe_fn += 1
            else:
                universe_tn += 1
    return dict(span=_conf(tp, fp, fn), token=_conf(token_tp, token_fp, token_fn, token_tn),
                answer=_conf(pair_tp, pair_fp, pair_fn, pair_tn),
                candidate=_conf(universe_tp, universe_fp, universe_fn, universe_tn))


def strict_metrics(rows, predictor):
    result = metrics(rows, predictor, iou_threshold=0.5)
    keep = {}
    for name in ("span_level", "token_level", "pair_existence", "fragment_candidate_level"):
        block = result[name]
        keep[{"pair_existence": "answer", "fragment_candidate_level": "candidate",
              "span_level": "span", "token_level": "token"}.get(name, name)] = {
            key: (round(block[key], 6) if isinstance(block[key], float) else block[key])
            for key in ("tp", "fp", "fn", "tn", "precision", "recall", "f1", "fpr")}
    return keep


def quality(table):
    """Boolean per contract requirement, integer comparisons."""
    span, token, answer, cand = table["span"], table["token"], table["answer"], table["candidate"]
    return dict(
        span_f1=2 * span["tp"] >= span["fp"] + span["fn"],
        token_f1=2 * token["tp"] >= token["fp"] + token["fn"],
        token_fpr=5 * token["fp"] <= 2 * (token["fp"] + token["tn"]),
        answer_f1=2 * answer["tp"] >= answer["fp"] + answer["fn"],
        answer_fpr=5 * answer["fp"] <= 2 * (answer["fp"] + answer["tn"]),
        candidate_fpr=5 * cand["fp"] <= 2 * (cand["fp"] + cand["tn"]),
    )


def evaluate(rows, predictor, label=""):
    strict = strict_metrics(rows, predictor)
    cover = coverage_metrics(rows, predictor)
    print(f"== {label}")
    for rule, table in (("coverage>=0.5", cover), ("IoU>=0.5", strict)):
        print(f"  [{rule}] " + " ".join(
            f"{level}: P{table[level]['precision']:.4f} R{table[level]['recall']:.4f} "
            f"F1{table[level]['f1']:.4f} FPR" +
            ("null" if table[level]["fpr"] is None else f"{table[level]['fpr']:.4f}") +
            f" ({table[level]['tp']}/{table[level]['fp']}/{table[level]['fn']}/{table[level]['tn']})"
            for level in ("span", "token", "answer", "candidate")))
        q = quality(table)
        print(f"    gates: " + " ".join(f"{k}={'PASS' if v else 'FAIL'}" for k, v in q.items()))
    return cover, strict


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", default="val", choices=["val", "held"])
    ap.add_argument("--predictor", default="oracle")
    args = ap.parse_args()
    rows = read(ROOT / "out/data/val.jsonl") if args.split == "val" else None
    if rows is None:
        raise SystemExit("held is opened only through the frozen acceptance procedure")
    if args.predictor == "oracle":
        def predict(row):
            text = row["model_output"] or ""
            return [{"start": s["start"], "end": s["end"]} for s in row["spans"]]
    elif args.predictor == "whole":
        def predict(row):
            text = row["model_output"] or ""
            return [{"start": 0, "end": len(text) - 1}] if row["spans"] else []
    else:
        raise SystemExit("unknown predictor")
    evaluate(rows, predict, f"{args.split}/{args.predictor}")


if __name__ == "__main__":
    main()
