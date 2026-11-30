"""V29: сколько именно нужно, чтобы добрать Span до 0.50 — разложение дефицита.

Восстанавливает продукт v26 question-aware на val (549 gold-пар → GBDT 52 признака), проверяет,
что контрольная цифра Span 0.4248 воспроизводится, и считает три вещи:

1) разложение ошибок по причинам (нет кандидата / сосед IoU 0.3–0.5 / ниже порога / гейт /
   вытеснен другим спаном / не тот спан);
2) потолки инженерии при неизменном ранжировании: оракульный порог, открытый гейт,
   мульти-спан, всё вместе — с соблюдением бюджета FPR ≤ 0.40;
3) потолок идеального ранжирования того же пула (чего стоит именно качество скора).

Всё считается только на val (150 пар). Test не используется.
"""
import argparse
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

import numpy as np
from sklearn.metrics import roc_auc_score

import fpr_sweep_v23 as V
import question_aware_v26 as Q
import train_rank_v27 as R

CACHE = ROOT / "artifacts/cache_v28"
CONFIG_V26 = {"mode_cut": 0.7, "gate": 0.5, "threshold": 0.15, "max_spans": 2,
              "local_threshold": 0.3, "local_max_spans": 1, "nms_iou": 0.1}
PARAMS_V26 = {"max_iter": 250, "learning_rate": 0.06, "max_depth": 4, "min_samples_leaf": 12}


def iou(a_start, a_end, b_start, b_end):
    inter = max(0, min(a_end, b_end) - max(a_start, b_start) + 1)
    union = (a_end - a_start + 1) + (b_end - b_start + 1) - inter
    return inter / union if union > 0 else 0.0


def match(predicted, gold):
    """Жадное сопоставление предсказанных и золотых спанов по IoU ≥ 0.5."""
    used_gold, matched = set(), 0
    for span in predicted:
        best, best_index = 0.0, None
        for index, truth in enumerate(gold):
            if index in used_gold:
                continue
            value = iou(span["start"], span["end"], truth["start"], truth["end"])
            if value > best:
                best, best_index = value, index
        if best >= 0.5:
            used_gold.add(best_index)
            matched += 1
    return matched, used_gold


def sweep_config(pairs, tables, risk_key, base_config, gates, spans, thresholds):
    """Перебор порогов при фиксированных остальных параметрах; лучший результат в бюджете FPR."""
    best, best_any = None, None
    for gate in gates:
        for max_spans in spans:
            for threshold in thresholds:
                config = dict(base_config, gate=gate, max_spans=max_spans, threshold=round(threshold, 3))
                cell = R.cell_of(pairs, tables, config, risk_key)["independent"]
                row = {"config": config, "span": cell["span"], "fpr": cell["fpr"],
                       "token": cell["token"], "pair": cell["pair"]}
                if best_any is None or row["span"] > best_any["span"]:
                    best_any = row
                if row["fpr"] <= 0.40 and (best is None or (row["span"], row["pair"]) > (best["span"], best["pair"])):
                    best = row
    return best, best_any


def error_breakdown(pairs, tables, config, risk_key):
    by_id = {table["pair_id"]: table for table in tables}
    counts = Counter()
    tp = fp = fn = 0
    for pair in pairs:
        table = by_id[pair["pair_id"]]
        gold = pair.get("spans") or []
        predicted = V.decode(table, config, risk_key, None)
        matched, used = match(predicted, gold)
        tp += matched
        fn += len(gold) - matched
        fp += len(predicted) - matched
        for index, truth in enumerate(gold):
            if index in used:
                continue
            local_mode = table["mode_prob"] >= config["mode_cut"]
            gated_out = (not local_mode) and table["pair_prob"] < config["gate"]
            best_iou, best_row = 0.0, None
            for row in table["rows"]:
                value = iou(row["start"], row["end"], truth["start"], truth["end"])
                if value > best_iou:
                    best_iou, best_row = value, row
            if local_mode and best_iou >= 0.5 and best_row[risk_key] >= config["local_threshold"]:
                counts["fn:вытеснён другим спаном"] += 1
            elif best_iou < 0.3:
                counts["fn:нет кандидата (IoU < 0.3)"] += 1
            elif best_iou < 0.5:
                counts["fn:кандидат-сосед (IoU 0.3–0.5)"] += 1
            elif gated_out:
                counts["fn:гейт пары закрыт"] += 1
            elif best_row[risk_key] < config["threshold"]:
                counts["fn:скор ниже порога"] += 1
            else:
                counts["fn:кандидат есть, выбран другой"] += 1
        for span in predicted:
            if any(iou(span["start"], span["end"], gold[index]["start"], gold[index]["end"]) >= 0.5
                   and index in used for index in range(len(gold))):
                continue
            best = max((iou(span["start"], span["end"], truth["start"], truth["end"])
                        for truth in gold), default=0.0)
            if not gold:
                counts["fp:в паре нет gold"] += 1
            elif best >= 0.3:
                counts["fp:почти-попадание (IoU 0.3–0.5)"] += 1
            else:
                counts["fp:не тот фрагмент"] += 1
    return {"tp": tp, "fp": fp, "fn": fn, "gold_spans": tp + fn, "predicted_spans": tp + fp,
            "precision": round(tp / max(tp + fp, 1), 4), "recall": round(tp / max(tp + fn, 1), 4),
            "span_f1": round(2 * tp / max(2 * tp + fp + fn, 1), 4), "reasons": dict(counts)}


def fn_diagnostics(pairs, tables, config, risk_key):
    """Для каждого промаха: есть ли правильный кандидат, какой у него скор и какое место в паре."""
    by_id = {table["pair_id"]: table for table in tables}
    rows = []
    for pair in pairs:
        table = by_id[pair["pair_id"]]
        gold = pair.get("spans") or []
        predicted = V.decode(table, config, risk_key, None)
        matched, used = match(predicted, gold)
        for index, truth in enumerate(gold):
            if index in used:
                continue
            best_iou, best_row = 0.0, None
            for row in table["rows"]:
                value = iou(row["start"], row["end"], truth["start"], truth["end"])
                if value > best_iou:
                    best_iou, best_row = value, row
            ranked = sorted(table["rows"], key=lambda item: -item[risk_key])
            place = next((position + 1 for position, row in enumerate(ranked) if row is best_row), None)
            rows.append({"best_iou": round(best_iou, 3), "risk": round(best_row[risk_key], 4),
                         "place": place, "candidates": len(table["rows"]),
                         "pair_prob": round(table["pair_prob"], 3),
                         "mode_prob": round(table["mode_prob"], 3),
                         "above_threshold": best_row[risk_key] >= config["threshold"]})
    risks = sorted(item["risk"] for item in rows)
    places = [item["place"] for item in rows if item["place"]]
    return {
        "count": len(rows),
        "risk_median": round(float(np.median(risks)), 4) if risks else None,
        "risk_max": round(max(risks), 4) if risks else None,
        "share_above_threshold": round(sum(item["above_threshold"] for item in rows) / max(len(rows), 1), 3),
        "share_ranked_first": round(sum(1 for item in places if item == 1) / max(len(places), 1), 3),
        "share_ranked_top2": round(sum(1 for item in places if item <= 2) / max(len(places), 1), 3),
        "detail": rows,
    }


def bootstrap_ci(pairs, tables, config, risk_key, rounds=2000, seed=17):
    """Бутстрэп по парам: интервал Span F1 при 54 золотых спанах — цена маленькой val."""
    rng = np.random.RandomState(seed)
    by_id = {table["pair_id"]: table for table in tables}
    per_pair = []
    for pair in pairs:
        table = by_id[pair["pair_id"]]
        gold = pair.get("spans") or []
        predicted = V.decode(table, config, risk_key, None)
        matched, _ = match(predicted, gold)
        per_pair.append((matched, len(predicted) - matched, len(gold) - matched))
    values = []
    for _ in range(rounds):
        picks = rng.randint(0, len(per_pair), len(per_pair))
        tp = sum(per_pair[i][0] for i in picks)
        fp = sum(per_pair[i][1] for i in picks)
        fn = sum(per_pair[i][2] for i in picks)
        values.append(2 * tp / max(2 * tp + fp + fn, 1))
    values = np.asarray(values)
    return {"mean": round(float(values.mean()), 4),
            "ci95": [round(float(np.percentile(values, 2.5)), 4), round(float(np.percentile(values, 97.5)), 4)],
            "share_below_050": round(float((values < 0.5).mean()), 3), "rounds": rounds}


def f1_needed(gold_spans, tp, fp):
    """Сколько TP нужно для Span 0.50 при текущей точности и при полном recall."""
    precision = tp / max(tp + fp, 1)
    need_recall = 0.5 * precision / max(2 * precision - 0.5, 1e-9)
    full_recall = 2 * precision / (precision + 1)
    return {"current_precision": round(precision, 4),
            "recall_for_050_at_current_precision": round(min(need_recall, 1.0), 4),
            "tp_for_050": int(np.ceil(need_recall * gold_spans)),
            "f1_if_recall_were_1_at_current_precision": round(full_recall, 4)}


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", default="artifacts/deficit_v29.json")
    args = parser.parse_args(argv)

    gold_train, val_gold = R.load_gold()
    val_ids = {pair["pair_id"] for pair in val_gold}
    tables_train = json.loads((CACHE / "gold_train_tables.json").read_text())
    tables_val = [table for table in json.loads((CACHE / "val_tables.json").read_text())
                  if table["pair_id"] in val_ids]
    print(f"gold train {len(gold_train)} пар / таблиц {len(tables_train)}, "
          f"val {len(val_gold)} пар / таблиц {len(tables_val)}", flush=True)

    matrix_train, _, labels_train, _ = Q.build(gold_train, tables_train)
    matrix_val, _, labels_val, keys_val = Q.build(val_gold, tables_val)
    model = Q.fit(matrix_train, labels_train, PARAMS_V26)
    prob_val = model.predict_proba(matrix_val)[:, 1]
    auc = float(roc_auc_score(labels_val, prob_val))
    Q.apply_scores(tables_val, keys_val, prob_val, "risk_qa")

    control = R.cell_of(val_gold, tables_val, CONFIG_V26, "risk_qa")["independent"]
    reproduced = abs(control["span"] - 0.4248) < 1e-4
    print(f"контроль: Span {control['span']} (ожидалось 0.4248), AUC {auc:.4f}, "
          f"воспроизведено: {reproduced}", flush=True)

    breakdown = error_breakdown(val_gold, tables_val, CONFIG_V26, "risk_qa")
    diagnostics = fn_diagnostics(val_gold, tables_val, CONFIG_V26, "risk_qa")
    ci = bootstrap_ci(val_gold, tables_val, CONFIG_V26, "risk_qa")
    thresholds = [round(0.001 + 0.002 * step, 3) for step in range(500)]
    bounds = {}

    best_threshold, best_threshold_any = sweep_config(
        val_gold, tables_val, "risk_qa", CONFIG_V26, gates=[CONFIG_V26["gate"]], spans=[CONFIG_V26["max_spans"]],
        thresholds=thresholds)
    bounds["только порог"] = best_threshold
    bounds["только порог (без бюджета FPR)"] = best_threshold_any

    best_gate, best_gate_any = sweep_config(
        val_gold, tables_val, "risk_qa", CONFIG_V26, gates=[0.0, 0.2, 0.3, 0.4, 0.5, 0.6],
        spans=[CONFIG_V26["max_spans"]], thresholds=thresholds)
    bounds["порог + гейт"] = best_gate
    bounds["порог + гейт (без бюджета FPR)"] = best_gate_any

    best_all, best_all_any = sweep_config(
        val_gold, tables_val, "risk_qa", CONFIG_V26, gates=[0.0, 0.2, 0.3, 0.4, 0.5, 0.6], spans=[1, 2, 3, 4, 5],
        thresholds=thresholds)
    bounds["порог + гейт + мульти-спан"] = best_all
    bounds["порог + гейт + мульти-спан (без бюджета FPR)"] = best_all_any

    # потолок идеального ранжирования того же пула: риск = IoU с лучшим золотым спаном
    by_id = {pair["pair_id"]: pair for pair in val_gold}
    for table in tables_val:
        gold = by_id[table["pair_id"]].get("spans") or []
        for row in table["rows"]:
            row["risk_oracle"] = max((iou(row["start"], row["end"], span["start"], span["end"])
                                      for span in gold), default=0.0)
    oracle, oracle_any = sweep_config(
        val_gold, tables_val, "risk_oracle", CONFIG_V26, gates=[0.0, 0.2, 0.3, 0.4, 0.5, 0.6],
        spans=[1, 2, 3, 4, 5], thresholds=[round(0.1 + 0.01 * step, 2) for step in range(91)])
    bounds["идеальное ранжирование (потолок пула)"] = oracle
    bounds["идеальное ранжирование (без бюджета FPR)"] = oracle_any

    report = {
        "rule": ("дефицит Span разложен на val 150 пар: контроль v26 воспроизведён (Span 0.4248), "
                 "затем измерены потолки инженерии (порог/гейт/мульти-спан — оракульные) и потолок "
                 "идеального ранжирования того же пула кандидатов. Test не использовался, метрики не правились"),
        "control": {"span": control["span"], "token": control["token"], "pair": control["pair"],
                    "fpr": control["fpr"], "auc": round(auc, 4), "config": CONFIG_V26,
                    "reproduced": reproduced},
        "errors": breakdown,
        "false_negatives": {key: value for key, value in diagnostics.items() if key != "detail"},
        "bootstrap": ci,
        "counts_for_target": f1_needed(breakdown["gold_spans"], breakdown["tp"], breakdown["fp"]),
        "bounds": bounds,
        "deficit": {"target": 0.50, "current": control["span"],
                    "gap": round(0.50 - control["span"], 4),
                    "gap_in_spans": f1_needed(breakdown["gold_spans"], breakdown["tp"], breakdown["fp"])},
        "auc_requirement": {"needed_for_span_050": [0.88, 0.90], "current_domain_auc": round(auc, 4),
                            "source": "artifacts/auc_curve_v25.json"},
    }
    (ROOT / args.out).write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print("ошибки:", json.dumps(breakdown, ensure_ascii=False))
    for name, row in bounds.items():
        if row:
            print(f"  {name}: Span {row['span']} / Token {row['token']} / Pair {row['pair']} / FPR {row['fpr']}")
    print("промахи:", json.dumps(report["false_negatives"], ensure_ascii=False))
    print("бутстрэп:", json.dumps(ci, ensure_ascii=False))
    print("до 0.50:", json.dumps(report["counts_for_target"], ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
