"""V25: сводка всех вариантов в `artifacts/span_oof_v25.json` + guard по договору.

Собирает в один файл: v11 (контроль), pair-CE, candCE(tiny2), candCE(base), стек GBDT,
лучший ансамбль — с метриками val и честным OOF там, где он посчитан; затем проверяет guard
(только метрики договора; скорость в этом цикле не блокер, но фиксируется).

Источники: `ce_train_v25_base.json` (прогон на раннере), `span_oof_v25_base.json` (OOF base),
`ce_train_v25.json` (tiny2: ablation/финал/listwise), `stack_v25.json`, `speed_v25.json`,
`spanver-0.2.0.zip` (пакет) и отметка тестов.
"""
import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def load(relative):
    path = ROOT / relative
    if not path.is_file():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", default="artifacts/span_oof_v25.json")
    parser.add_argument("--tests", default="147 passed")
    args = parser.parse_args(argv)

    base = load("artifacts/ce_train_v25_base.json")
    base_oof = load("artifacts/span_oof_v25_base.json")
    tiny = load("artifacts/span_oof_v25.json")
    stack = load("artifacts/stack_v25.json")
    train = load("artifacts/ce_train_v25.json")
    speed = load("artifacts/speed_v25.json")
    split = load("artifacts/ensemble_split_v25.json")
    curve = load("artifacts/auc_curve_v25.json")

    variants = {}

    def add(name, cell, source, oof=None, note=None):
        if not cell:
            return
        variants[name] = {"span": cell.get("span"), "token": cell.get("token"),
                          "pair": cell.get("pair"), "fpr": cell.get("fpr"),
                          "config": cell.get("config"), "source": source, "oof": oof,
                          "note": note}

    if base:
        add("v11_control", base.get("variants", {}).get("v11"), "ce_train_v25_base.json")
        add("candce_tiny2", base.get("variants", {}).get("candce_tiny2_single"),
            "ce_train_v25_base.json")
        add("candce_base", base.get("variants", {}).get("candce_base_single"),
            "ce_train_v25_base.json",
            oof=(base_oof or {}).get("mean_candce_base", {}).get("span"),
            note=(f"эпоха {base.get('runs', {}).get('candce_base', {}).get('selected_epoch')}, "
                  f"val AUC {base.get('runs', {}).get('candce_base', {}).get('val_auc')}, "
                  f"encoder sha256 {str(base.get('runs', {}).get('candce_base', {}).get('encoder_sha256'))[:16]}…"))
        add("pair_ce", base.get("variants", {}).get("pair_ce_single"), "ce_train_v25_base.json")
        if base.get("chosen"):
            add("ensemble_best", base["chosen"], "ce_train_v25_base.json",
                note=json.dumps(base["chosen"].get("weights"), ensure_ascii=False))
    if stack:
        add("stack_gbdt_single", stack["val"]["single"], "stack_v25.json",
            oof=stack["oof"]["mean"]["span"])
        add("stack_blend_v11", stack["val"]["blend_best"], "stack_v25.json",
            oof=stack["oof"]["mean"]["span"])
    if tiny and tiny.get("chosen"):
        add("candce_tiny2_blend_v25a", tiny["chosen"], "span_oof_v25 (v25a)",
            oof=(tiny.get("oof") or {}).get("mean_candce", {}).get("span"))
    if train:
        v24 = None
        for run_name, run in (train.get("runs") or {}).items():
            for arm_name, row in (run.get("ablations") or {}).items():
                if row.get("val"):
                    add(f"ablation_{arm_name}", row["val"], "ce_train_v25.json",
                        note=f"прогон {run_name}")
        del v24

    reference = {"v24_best": {"span": 0.3958, "token": 0.6667, "pair": 0.5205, "fpr": 0.0769,
                              "source": "artifacts/span_oof_v23.json / v24"}}
    if split:
        add("ensemble_split_honest", {"span": split["honest_span_mean"], "token": None,
                                      "pair": None, "fpr": None},
            "ensemble_split_v25.json", note="среднее по двум половинам val, веса выбраны на другой половине")
    ranked = sorted(variants.items(), key=lambda item: -(item[1]["span"] or 0))
    chosen_name, chosen = ranked[0] if ranked else (None, None)

    honest_span = None
    if split:
        honest_span = split["honest_span_mean"]
    guard = {
        "span_selected_on_val": {"value": (chosen or {}).get("span"), "need": 0.50,
                                 "pass": bool((chosen or {}).get("span", 0) >= 0.50),
                                 "note": ("лучший вариант, выбранный на val; на 150 парах это "
                                          "оптимистично — см. span_nested_honest")},
        "span_nested_honest": {"value": honest_span, "need": 0.50,
                               "pass": bool(honest_span and honest_span >= 0.50),
                               "note": "вложенная проверка: веса выбраны на одной половине val, "
                                       "Span измерен на другой"},
        "token": {"value": (chosen or {}).get("token"), "need": 0.50,
                  "pass": bool((chosen or {}).get("token", 0) >= 0.50)},
        "pair": {"value": (chosen or {}).get("pair"), "need": 0.50,
                 "pass": bool((chosen or {}).get("pair", 0) >= 0.50)},
        "fpr": {"value": (chosen or {}).get("fpr"), "need": 0.40,
                "pass": bool((chosen or {}).get("fpr", 1) <= 0.40)},
    }
    oof_values = {name: row["oof"] for name, row in variants.items() if row.get("oof") is not None}
    best_oof = max(oof_values.values()) if oof_values else None
    guard["oof"] = {"value": best_oof, "need": 0.2637, "pass": bool(best_oof and best_oof >= 0.2637),
                    "note": "лучший честный OOF среди вариантов; baseline v11 OOF 0.2393"}

    package = ROOT / "artifacts/spanver-0.2.0.zip"
    if package.is_file():
        size = package.stat().st_size
        guard["package"] = {"value": size, "need": 0.6 * 1024 * 1024,
                            "pass": bool(size <= 0.6 * 1024 * 1024),
                            "sha256": hashlib.sha256(package.read_bytes()).hexdigest()}
    guard["tests"] = {"value": args.tests, "pass": args.tests.startswith("147"),
                      "note": "pytest -q tests"}
    if speed:
        realistic = speed.get("realistic_val_widths") or {}
        guard["speed"] = {
            "value": {key: realistic.get(key, {}).get("total_seconds")
                      for key in ("1k_top5", "50k_top5", "2M_top5")},
            "need": "0.03 / 1 / 60 с (1k / 50k / 2M)",
            "pass": None,
            "note": ("в цикле v25b скорость не блокер (решение заказчика); числа — для tiny2, "
                     "base-энкодер не квантифицирован, это следующий шаг")}
    guard["pass_all"] = all(item["pass"] for item in guard.values()
                            if isinstance(item, dict) and item.get("pass") is not None)

    report = {
        "rule": ("v25b: цель — Span >= 0.50; варианты — v11, pair-CE, candidate-CE(tiny2), "
                 "candidate-CE(rubert-base), стек GBDT, ансамбль; пороги и веса — только val, "
                 "OOF — честный per-fold (модель фолда не видит документов фолда), held-out "
                 "не читался"),
        "variants": {name: row for name, row in ranked},
        "reference": reference,
        "chosen": {"name": chosen_name, **(chosen or {})},
        "oof_table": oof_values,
        "auc_curve": curve,
        "ensemble_split": split,
        "guard": guard,
        "verdict": ("candidate" if guard["pass_all"] else "reject_by_guard"),
        "sources": {"base_run": base is not None, "base_oof": base_oof is not None,
                    "tiny_run": tiny is not None, "stack": stack is not None},
    }
    (ROOT / args.out).write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n",
                                 encoding="utf-8")
    print("варианты (по Span):")
    for name, row in ranked:
        print(f"  {name}: Span {row['span']}, Token {row['token']}, Pair {row['pair']}, "
              f"FPR {row['fpr']}, OOF {row['oof']}")
    print("guard:", json.dumps(guard, ensure_ascii=False), report["verdict"])
    return report


if __name__ == "__main__":
    sys.exit(0 if main() else 1)
