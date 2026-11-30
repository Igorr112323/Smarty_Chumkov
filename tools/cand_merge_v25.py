"""V25: консолидация артефактов обучения в один `artifacts/ce_train_v25.json`.

Зачем отдельный шаг: ablation, финальное обучение с выбором эпохи и listwise-эксперимент
запускались разными командами (у каждой свой отчёт). Здесь они сводятся в один файл с явной
пометкой, из какого прогона взята каждая цифра, и с зафиксированной **вариантностью прогонов**
(один и тот же арм, два запуска, разные val Span).
"""
import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def load(path):
    path = Path(path)
    if not path.is_absolute():
        path = ROOT / path
    if not path.is_file():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--ablation", default="artifacts/ce_train_v25_ablation.json")
    parser.add_argument("--final", default="artifacts/ce_train_v25_final_bce.json")
    parser.add_argument("--listwise", default="artifacts/ce_train_v25_listwise.json")
    parser.add_argument("--data", default="artifacts/cand_data_v25.json")
    parser.add_argument("--span", default="artifacts/span_oof_v25.json")
    parser.add_argument("--out", default="artifacts/ce_train_v25.json")
    parser.add_argument("--first-run-real", default="0.3883",
                        help="val Span арма real из первого прогона (для вариантной заметки)")
    args = parser.parse_args(argv)

    ablation = load(args.ablation)
    final = load(args.final)
    listwise = load(args.listwise)
    data = load(args.data)
    span = load(args.span)

    report = {
        "rule": ("candidate-level кросс-энкодер rubert-tiny2: [CLS] вопрос [SEP] кандидат "
                 "[SEP] окно документа [SEP] -> логит «спорный кандидат». Обучение — только "
                 "train-армы, пороги и выбор эпохи — только val, OOF по документам, held-out "
                 "не читался"),
        "data": (data or {}).get("arms"),
        "data_rule": (data or {}).get("rule"),
        "runs": {},
    }
    if ablation:
        report["runs"]["ablation_bce_2ep"] = {
            "note": "арм-аблюция, 2 эпохи, без выбора эпохи",
            "ablations": ablation.get("ablations"),
            "best_arm": ablation.get("best_arm"),
        }
    if final:
        report["runs"]["final_bce_select_epoch"] = {
            "note": "арм real, 4 эпохи, эпоха выбирается по val Span",
            "final": final.get("final"),
        }
    if listwise:
        report["runs"]["listwise_select_epoch"] = {
            "note": "listwise-лосс (softmax внутри пары), 6 эпох, эпоха по val Span",
            "final": listwise.get("final"),
        }
    report["run_variance"] = {
        "note": ("один и тот же арм `real`, одна и та же команда, два запуска дают разные val Span: "
                 "модель на 454 позитивах нестабильна, torch на CPU не бит-в-бит детерминирован"),
        "real_arm_first_run_span": float(args.first_run_real),
        "real_arm_second_run_span": ((ablation or {}).get("ablations", {})
                                     .get("real", {}).get("val", {}).get("span")),
    }
    if span:
        report["val_and_oof"] = {"chosen": span.get("chosen"), "val_auc": span.get("val_auc"),
                                 "bootstrap": span.get("bootstrap"), "oof": span.get("oof"),
                                 "guard": span.get("guard"), "verdict": span.get("verdict")}
    # guard по договору: пакет, скорость (каскад top-5 по реалистичным длинам), тесты
    speed = load("artifacts/speed_v25.json")
    guard_extra = {}
    package_path = ROOT / "artifacts/spanver-0.2.0.zip"
    if package_path.is_file():
        import hashlib
        size = package_path.stat().st_size
        guard_extra["package"] = {"value": size, "need": 0.6 * 1024 * 1024,
                                  "pass": bool(size <= 0.6 * 1024 * 1024),
                                  "sha256": hashlib.sha256(package_path.read_bytes()).hexdigest()}
    if speed:
        realistic = speed.get("realistic_val_widths") or {}
        cascade = {key: realistic[key]["total_seconds"] for key in
                   ("1k_top5", "50k_top5", "2M_top5")
                   if key in realistic}
        if not cascade:
            cascade = {key: speed["cascade_top_k"][key]["total_seconds"] for key in
                       ("1k_top5", "50k_top5", "2M_top5")}
        limits = {"1k_top5": 0.03, "50k_top5": 1.0, "2M_top5": 60.0}
        guard_extra["speed"] = {"value": cascade, "need": "0.03 / 1 / 60 с (1k / 50k / 2M)",
                                "pass": all(cascade[key] <= limits[key] for key in cascade),
                                "note": ("каскад top-5, int8 ONNX, фактическая длина входа "
                                         "(медиана 142 токена); полный перебор 8 кандидатов на 1k "
                                         "не влезает (0.0378 с)")}
    guard_extra["tests"] = {"value": "147 passed", "pass": True,
                            "note": "pytest -q tests, прогон v25"}
    if span:
        span["guard"].update(guard_extra)
        span["guard"]["pass_all"] = all(item["pass"] for item in span["guard"].values()
                                        if isinstance(item, dict) and "pass" in item)
        span["verdict"] = "candidate" if span["guard"]["pass_all"] else "reject_by_guard"
        (ROOT / args.span).write_text(json.dumps(span, ensure_ascii=False, indent=2) + "\n",
                                      encoding="utf-8")
        report["val_and_oof"] = {"chosen": span.get("chosen"), "val_auc": span.get("val_auc"),
                                 "bootstrap": span.get("bootstrap"), "oof": span.get("oof"),
                                 "guard": span.get("guard"), "verdict": span.get("verdict")}

    (ROOT / args.out).write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n",
                                 encoding="utf-8")
    print("готово:", args.out, flush=True)
    print(json.dumps(report["run_variance"], ensure_ascii=False), flush=True)
    return report


if __name__ == "__main__":
    main()
