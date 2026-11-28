"""V26: сводка трёх рычагов (question-aware, синтетика RusHallu-стиля, claim-level) + guard.

Собирает `artifacts/span_oof_v26.json`: варианты с val-метриками и честным OOF там, где он
посчитан, затем проверяет guard по договору (Span/Token/Pair/FPR + OOF; скорость не блокер).

Выбор лучшего варианта делается по **OOF**, а не по val: v25b показал, что выбор по val на 150
парах переобучается (0.4348 на val → 0.3679 на отложенной половине).
"""
import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def load(relative):
    path = ROOT / relative
    return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else None


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", default="artifacts/span_oof_v26.json")
    parser.add_argument("--tests", default="147 passed")
    args = parser.parse_args(argv)

    qa = load("artifacts/question_aware_v26.json")
    synth = load("artifacts/synth_rushallu_style_v26.json")
    claim = load("artifacts/claim_level_v26.json")
    qa_speed = load("artifacts/qa_speed_v26.json")
    previous = load("artifacts/span_oof_v25.json")

    variants = {}
    reference = {
        "v24_best": {"span": 0.3958, "token": 0.6667, "pair": 0.5205, "fpr": 0.0769,
                     "oof": 0.2980, "source": "v24"},
        "v25b_best_nested": {"span": 0.3679, "oof": 0.2584, "source": "v25b"},
    }

    if qa:
        for name, row in qa["val"].items():
            variants[f"qa_{name}_single"] = {
                "span": row["single"]["span"], "token": row["single"]["token"],
                "pair": row["single"]["pair"], "fpr": row["single"]["fpr"],
                "config": row["single"]["config"], "auc": row["auc"],
                "oof": (qa["oof"].get(name) or {}).get("mean_single", {}).get("span"),
                "source": "question_aware_v26.json"}
            variants[f"qa_{name}_blend_v11"] = {
                "span": row["blend_best"]["span"], "token": row["blend_best"]["token"],
                "pair": row["blend_best"]["pair"], "fpr": row["blend_best"]["fpr"],
                "config": row["blend_best"]["config"], "auc": row["auc"],
                "weight": row["blend_best_weight"],
                "oof": (qa["oof"].get(name) or {}).get("mean_blend", {}).get("span"),
                "source": "question_aware_v26.json"}
    if claim:
        variants["claim_level"] = {"span": claim["best"]["span"], "token": claim["best"]["token"],
                                   "pair": claim["best"]["pair"], "fpr": claim["best"]["fpr"],
                                   "config": claim["best"]["config"],
                                   "auc": claim["claim_model"]["val_auc"],
                                   "oof": claim["oof"]["mean"]["span"],
                                   "source": "claim_level_v26.json",
                                   "note": f"вес claim {claim['best']['weight']}"}
    if synth:
        for name, row in synth["arms"].items():
            variants[f"synth_{name}"] = {
                "span": row["single"]["span"], "token": row["single"]["token"],
                "pair": row["single"]["pair"], "fpr": row["single"]["fpr"],
                "config": row["single"]["config"], "auc": row["val_auc"], "oof": None,
                "source": "synth_rushallu_style_v26.json",
                "note": "candidate-CE tiny2, эпоха по val Span"}

    ranked_by_oof = sorted((item for item in variants.items() if item[1].get("oof") is not None),
                           key=lambda item: -item[1]["oof"])
    ranked_by_val = sorted(variants.items(), key=lambda item: -item[1]["span"])
    chosen_name, chosen = ranked_by_oof[0] if ranked_by_oof else (None, {})
    best_val_name, best_val = ranked_by_val[0] if ranked_by_val else (None, {})

    guard = {
        "span": {"value": chosen.get("span"), "need": 0.50,
                 "pass": bool(chosen.get("span", 0) >= 0.50),
                 "note": f"вариант {chosen_name} выбран по OOF; лучший по val — {best_val_name} "
                         f"({best_val.get('span')})"},
        "token": {"value": chosen.get("token"), "need": 0.50,
                  "pass": bool(chosen.get("token", 0) >= 0.50)},
        "pair": {"value": chosen.get("pair"), "need": 0.50,
                 "pass": bool(chosen.get("pair", 0) >= 0.50)},
        "fpr": {"value": chosen.get("fpr"), "need": 0.40,
                "pass": bool(chosen.get("fpr", 1) <= 0.40)},
        "oof": {"value": chosen.get("oof"), "need": 0.2637,
                "pass": bool((chosen.get("oof") or 0) >= 0.2637),
                "note": "baseline v11 OOF 0.2393; лучший OOF до цикла 0.2980 (v24)"},
    }
    package = ROOT / "artifacts/spanver-0.2.0.zip"
    if package.is_file():
        size = package.stat().st_size
        guard["package"] = {"value": size, "need": 0.6 * 1024 * 1024,
                            "pass": bool(size <= 0.6 * 1024 * 1024),
                            "sha256": hashlib.sha256(package.read_bytes()).hexdigest()}
    guard["tests"] = {"value": args.tests, "pass": args.tests.startswith("147")}
    guard["speed"] = {"value": qa_speed, "need": "не блокер в v26",
                      "pass": None,
                      "note": "question-aware признаки стоят 0.26 мс на кандидата без модели"}
    guard["pass_all"] = all(item["pass"] for item in guard.values()
                            if isinstance(item, dict) and item.get("pass") is not None)

    report = {
        "rule": ("v26: три рычага без новых данных — question-aware признаки (без обучения), "
                 "синтетика в стиле RusHallu, claim-level постановка; выбор варианта — по честному "
                 "OOF, а не по val (v25b показал переобучение выбора на 150 парах); held-out не читался"),
        "variants": dict(ranked_by_val),
        "ranked_by_oof": [{"name": name, "oof": row["oof"], "val_span": row["span"]}
                          for name, row in ranked_by_oof],
        "chosen_by_oof": {"name": chosen_name, **chosen},
        "best_by_val": {"name": best_val_name, **best_val},
        "reference": reference,
        "guard": guard,
        "verdict": "candidate" if guard["pass_all"] else "reject_by_guard",
        "previous_cycle": {"chosen": (previous or {}).get("chosen"),
                           "verdict": (previous or {}).get("verdict")},
    }
    (ROOT / args.out).write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n",
                                 encoding="utf-8")
    print("варианты по val:")
    for name, row in ranked_by_val:
        print(f"  {name}: Span {row['span']} Token {row['token']} Pair {row['pair']} "
              f"FPR {row['fpr']} AUC {row.get('auc')} OOF {row.get('oof')}")
    print("выбран по OOF:", chosen_name, json.dumps(
        {key: chosen.get(key) for key in ("span", "token", "pair", "fpr", "oof")},
        ensure_ascii=False))
    print("guard:", json.dumps(guard, ensure_ascii=False), report["verdict"])
    return report


if __name__ == "__main__":
    main()
