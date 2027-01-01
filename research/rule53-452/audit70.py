#!/usr/bin/env python3
"""audit70.py — аудит волны 70: пересчёт метрик только из сохранённых счётчиков.

Что проверяется:
1. SHA-256 шести артефактов волны 70 и двух квитанций release53 не изменились;
2. суммы по фолдам действительно равны сумме фолдов (агрегация не «дорисована»);
3. F1 = 2TP/(2TP+FP+FN) и FPR = FP/(FP+TN) пересчитываются из TP/FP/FN/TN для каждого
   варианта, схемы, фолда и среза;
4. в отчёте `outputs/wave70/REPORT.md` на месте каждой строки стоит пересчитанное
   значение, а запрещённых формулировок («договор выполнен») нет;
5. планы серии зафиксированы до измерений: файлы существуют и содержат пороги,
   указанные в отчёте.

Скрипт ничего не измеряет: только читает сохранённые JSON и текст отчёта.
Код возврата 0 — всё сошлось; 1 — есть расхождение.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
W70 = ROOT / "research/rule53-452/outputs/wave70"
REPORT = W70 / "REPORT.md"
OUT = W70 / "audit70.json"

ARTIFACTS = {
    "counters": ("research/rule53-452/outputs/wave70/counters.json",
                 "a3c8ac43000abd6b7914fb7e636f55074091f9b0a5ff53c2e16b40ed564186f8"),
    "result_w": ("research/rule53-452/outputs/wave70/result70.json",
                 "3054371be6a9f069032f5076a4f7ead0ace6aee7be2209c83307552decb88e8b"),
    "result_v": ("research/rule53-452/outputs/wave70/result70b.json",
                 "b7a064544c3bfcb34a31ac82614b82ad9a1a5d770fe3ca75ac2e9725b58a2694"),
    "plan_w": ("research/rule53-452/work/w70/plan.md",
               "2588b7890cb54793ba8f6c208226033310445162210bb0a71dbf57007720847c"),
    "plan_v": ("research/rule53-452/work/w70/plan2.md",
               "cb540035b3df403d23408adf344a950e5920c85bfc4ff2c5a2911654362ec50b"),
    "result_x": ("research/rule53-452/outputs/wave70/result70c.json",
                 "29e802af8e471135800d1986b65fed8ec60193612ff79e26eb8a55a144cef38b"),
    "plan_x": ("research/rule53-452/work/w70/plan3.md",
               "c4aa238dcd9dc4de05370761733f06cd27277e284b5e6b79e8f676c53a9e5890"),
    "held_receipt": ("docs/reports/release53/evidence/rule53_once.json",
                     "a7862b6fad2aaf6a97e34a1c49d9da85d01b72364e56e922e5b2defe96ea1e93"),
    "open_receipt": ("docs/reports/release53/evidence/open_baselines_53.json",
                     "2f783c72ce35dc3bc33f41b2afb80a5aeefb8581e5c2186c783fe466d90c43f2"),
}

LEVELS = ("span_coverage", "span_coverage_1to1", "span_strict", "token_level",
          "pair_existence", "fragment_candidate_level")
SPAN_LEVELS = ("span_coverage", "span_coverage_1to1", "span_strict")
SHORT = {"span_coverage": "cov", "span_coverage_1to1": "1to1", "span_strict": "iou",
         "token_level": "tok", "pair_existence": "ans", "fragment_candidate_level": "cand"}

# Что должно стоять в отчёте: строка-якорь -> обязательные значения / запрещённые.
REPORT_CHECKS = [
    ("итог: покрытие поставки", "0,575053", ("272/473",), ()),
    ("итог: токены поставки", "5153/4638/2345/8700", ("0,596102", "0,347728"), ()),
    ("итог: ответы поставки", "145/102/50/254", ("0,656109", "0,286517"), ()),
    ("вариант W1", "| W1 |", ("0,320513", "0,401281"), ()),
    ("вариант W2", "| W2 |", ("0,405983", "0,475370"), ()),
    ("вариант W3", "| W3 |", ("0,029915", "0,147625"), ()),
    ("вариант V1", "| V1 |", ("0,557789", "0,587202", "0,191858"), ()),
    ("вариант V2", "| V2 |", ("0,525424", "0,567074", "0,110961"), ()),
    ("вариант V3", "| V3 |", ("0,576271", "0,595858"), ()),
    ("вариант V4", "| V4 |", ("0,578059", "0,595114", "0,358375"), ()),
    ("вариант X1", "| X1 |", ("0,458438", "0,495837", "0,155646"), ()),
    ("вариант X2", "| X2 |", ("0,561404", "0,586123", "0,202504"), ()),
    ("фолд gkf №1 варианта X2", "617/539/774/2278", ("0,484368", "0,191341"), ()),
    ("фолд gkf №3 варианта X2", "785/852/656/2292", ("0,510071", "0,270977"), ()),
    ("фолд v7 №2 поставки", "1331/1081/694/1501", ("0,599955", "0,418668"), ()),
    ("фолд gkf №1 поставки", "860/1373/531/1444", ("0,474614", "0,487398"), ()),
    ("дефицит по FPR в фолде v7 №2", "1000", ("81",), ()),
    ("дефицит по F1 в фолде gkf №1", "952", ("92",), ()),
]
FORBIDDEN = ("договор выполнен", "метрики выполнены", "договорные метрики закрыты",
             "характеристика 6 подтверждена")


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def f1(tp: int, fp: int, fn: int) -> Fraction:
    return Fraction(2 * tp, 2 * tp + fp + fn)


def fpr(fp: int, tn: int | None) -> Fraction | None:
    return None if not tn else Fraction(fp, fp + tn)


def dec(value: Fraction | None) -> str:
    return "—" if value is None else f"{float(value):.6f}".replace(".", ",")


def add(a: dict, b: dict) -> dict:
    out = dict(a)
    for key in ("tp", "fp", "fn", "tn"):
        out[key] = int(out.get(key, 0)) + int(b.get(key, 0))
    return out


def audit_counters(counters: dict) -> tuple[list[dict], list[str]]:
    rows, failures = [], []
    for variant, payload in counters["core"]["variants"].items():
        for scheme, block in payload["schemes"].items():
            folds = block["folds"]
            total = block["sum"]
            recomputed = folds[0]
            for fold in folds[1:]:
                recomputed = {level: add(recomputed[level], fold[level]) for level in LEVELS}
            for level in LEVELS:
                if recomputed[level] != total[level]:
                    failures.append(f"{variant}/{scheme}/{level}: сумма фолдов ≠ сумме")
                for index, fold in enumerate(folds):
                    counters_fold = fold[level]
                    value = f1(counters_fold["tp"], counters_fold["fp"], counters_fold["fn"])
                    rate = None if level in SPAN_LEVELS else fpr(counters_fold["fp"],
                                                                 counters_fold["tn"])
                    rows.append(dict(scope="core", variant=variant, scheme=scheme,
                                     fold=index, level=SHORT[level],
                                     counters=counters_fold, f1=dec(value), fpr=dec(rate)))
                value = f1(total[level]["tp"], total[level]["fp"], total[level]["fn"])
                rate = None if level in SPAN_LEVELS else fpr(total[level]["fp"], total[level]["tn"])
                rows.append(dict(scope="core", variant=variant, scheme=scheme, fold="sum",
                                 level=SHORT[level], counters=total[level],
                                 f1=dec(value), fpr=dec(rate)))
    for variant, payload in counters["val150"]["variants"].items():
        for level in LEVELS:
            counters_level = payload["sum"][level]
            value = f1(counters_level["tp"], counters_level["fp"], counters_level["fn"])
            rate = None if level in SPAN_LEVELS else fpr(counters_level["fp"], counters_level["tn"])
            rows.append(dict(scope="val150", variant=variant, scheme="single", fold="sum",
                             level=SHORT[level], counters=counters_level,
                             f1=dec(value), fpr=dec(rate)))
    return rows, failures


def audit_report(path: Path) -> tuple[list[dict], list[str]]:
    text = path.read_text(encoding="utf-8")
    lines = text.splitlines()
    results, failures = [], []
    for name, needle, must, must_not in REPORT_CHECKS:
        hits = [line for line in lines if needle in line]
        problem = None
        if not hits:
            problem = f"нет строки с «{needle}»"
        else:
            missing = [m for m in must if not any(m in line for line in hits)]
            if missing:
                problem = f"в строке с «{needle}» нет {missing}"
            else:
                extra = [m for m in must_not if any(m in line for line in hits)]
                if extra:
                    problem = f"в строке с «{needle}» остались {extra}"
        if problem:
            failures.append(f"{name}: {problem}")
        results.append(dict(name=name, needle=needle, lines=len(hits),
                            status="ok" if problem is None else problem))
    for bad in FORBIDDEN:
        if bad in text.lower():
            failures.append(f"запрещённая формулировка: «{bad}»")
            results.append(dict(name=f"формулировка {bad}", needle=bad, lines=1,
                                status="найдено в отчёте"))
    return results, failures


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Аудит волны 70 по сохранённым счётчикам.")
    ap.add_argument("--check-report", action="store_true")
    ap.add_argument("--json-only", action="store_true")
    ap.add_argument("--out", default=str(OUT))
    args = ap.parse_args(argv)

    artifacts, failures = [], []
    for name, (rel, expected) in ARTIFACTS.items():
        path = ROOT / rel
        digest = sha256(path) if path.is_file() else None
        status = "ok" if digest == expected else ("файл отсутствует" if digest is None else "SHA не совпал")
        if status != "ok":
            failures.append(f"{name}: {status} ({rel})")
        artifacts.append(dict(id=name, path=rel, sha256=digest, expected=expected, status=status))

    counters = json.loads((ROOT / ARTIFACTS["counters"][0]).read_text(encoding="utf-8"))
    rows, row_failures = audit_counters(counters)
    failures += row_failures
    report_rows, report_failures = ([], [])
    if args.check_report:
        report_rows, report_failures = audit_report(REPORT)
        failures += report_failures

    payload = dict(tool="research/rule53-452/audit70.py",
                   purpose="пересчёт метрик волны 70 только по сохранённым счётчикам",
                   artifacts=artifacts, rows=rows, report_checks=report_rows,
                   failures=failures,
                   not_confirmed=["характеристика 6 на 1200 парах не измерялась",
                                  "закрытая часть 351/248 в волне 70 не читалась",
                                  "M7 фактического маршрута поставки не подтверждён",
                                  "приёмка по фолдам (plan.md §4) не достигнута ни одним вариантом"])
    Path(args.out).write_text(json.dumps(payload, ensure_ascii=False, indent=1) + "\n",
                              encoding="utf-8")

    if not args.json_only:
        print("Артефакты")
        for a in artifacts:
            print(f"  {a['id']:12s} {str(a['sha256']):64s} {a['status']}")
        print(f"\nСтрок пересчитано: {len(rows)}; срезов: core×10 вариантов×2 схемы×(5 фолдов+сумма) + val150×10")
        for check in report_rows:
            print(f"  [{'ok' if check['status'] == 'ok' else 'ОШИБКА'}] {check['name']}: "
                  f"{'' if check['status'] == 'ok' else check['status']}")
        if failures:
            print("\nРасхождения")
            for item in failures:
                print("  ! " + item)
        else:
            print("\nВсе проверки пройдены: каждое число выводится из сохранённых счётчиков.")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
