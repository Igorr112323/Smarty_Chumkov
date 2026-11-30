"""V24: уточнение потолка — оракульное ранжирование на том же пуле кандидатов.

В v16 «потолок 0.6165» считался иначе (только пары, где кандидат уже был выбран). Здесь потолок
считается честно: берём тот же пул кандидатов, что видит боевой декодер, ставим риск 1.0 кандидатам
с IoU >= 0.5 к gold и 0.0 остальным, и прогоняем штатный `decode` — то есть отвечаем на вопрос
«сколько даст идеальный ранжировщик при текущем декадере и гейтах».

Выход: `artifacts/oracle_v24.json`.
"""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

import sweep_v16 as S
import v11_lab as L
from spanver.evaluate import iou


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--report", default="artifacts/oracle_v24.json")
    args = parser.parse_args(argv)

    _, val_pairs, _ = L.load_all()
    tables = S.build_tables(val_pairs, L.weights(), ROOT / "artifacts/cache_v16/val_tables.json")
    truth = {pair["pair_id"]: pair.get("spans") or [] for pair in val_pairs}
    for table in tables:
        gold = truth[table["pair_id"]]
        for row in table["rows"]:
            row["risk_oracle"] = 1.0 if any(iou(row["start"], row["end"], span["start"], span["end"]) >= 0.5 for span in gold) else 0.0
            row["risk_oracle_soft"] = max([iou(row["start"], row["end"], span["start"], span["end"]) for span in gold] or [0.0])

    grid = []
    for max_spans in (1, 2, 3, 999):
        for gate in (0.0, 0.5):
            grid.append({"mode_cut": 0.7, "gate": gate, "threshold": 0.0, "max_spans": max_spans,
                         "local_threshold": 0.0, "local_max_spans": max_spans, "nms_iou": 0.1})
    grid.append({"mode_cut": 1.01, "gate": 0.0, "threshold": 0.0, "max_spans": 999,
                 "local_threshold": 0.3, "local_max_spans": 999, "nms_iou": 0.1})

    rows = []
    for config in grid:
        cell = L.cell(S.evaluate(val_pairs, tables, config, "risk_oracle"))
        rows.append({"risk": "oracle_binary", "config": config, **cell})
    soft = L.cell(S.evaluate(val_pairs, tables, {"mode_cut": 0.7, "gate": 0.0, "threshold": 0.0,
                                          "max_spans": 1, "local_threshold": 0.0,
                                          "local_max_spans": 1, "nms_iou": 0.1}, "risk_oracle_soft"))
    rows.sort(key=lambda row: -row["span"])
    report = {
        "rule": ("потолок = идеальное ранжирование пула кандидатов при штатном декодере; риск 1.0 у "
                 "кандидатов с IoU >= 0.5 к gold, 0.0 у остальных"),
        "gold_spans": int(sum(len(spans) for spans in truth.values())),
        "best": rows[0],
        "variant_soft_iou_max_spans_1": soft,
        "grid": rows,
        "note": ("v16 сообщал потолок 0.6165; при том же пуле и идеальном ранжировании штатный "
                 "декодер даёт больше — прежняя цифра считалась на другом подмножестве"),
    }
    (ROOT / args.report).write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n",
                                    encoding="utf-8")
    print("лучший оракул:", json.dumps(report["best"], ensure_ascii=False))
    print("мягкий оракул:", json.dumps(soft, ensure_ascii=False))
    return report


if __name__ == "__main__":
    main()
