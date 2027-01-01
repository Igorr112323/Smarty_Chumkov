#!/usr/bin/env python3
"""audit71.py — аудит волны 71 (обучаемый слой решений) по сохранённым счётчикам.

Проверяет: SHA-256 артефактов, равенство суммы фолдов сохранённой сумме, пересчёт F1/FPR для
каждого варианта/схемы/фолда, наличие пересчитанных чисел в отчёте и отсутствие формулировок о
закрытии договора. Ничего не измеряет.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
W71 = ROOT / "research/rule53-452/outputs/wave71"
REPORT = W71 / "REPORT.md"

ARTIFACTS = {
    "counters": ("research/rule53-452/outputs/wave71/counters.json",
                 "aeccedc4465adb441045348842748c77d458e9c60178dbe5d5462019750d5c24"),
    "result_p": ("research/rule53-452/outputs/wave71/result71.json",
                 "6b848d56844fba5441f78cf414d60a218c87a72b03b7028dc13291ad3f0129a2"),
    "result_q": ("research/rule53-452/outputs/wave71/result71b.json",
                 "ab739803d6cf5923ba0a71e94a138ceb70377e3ddd08f80978da5600b119061e"),
    "plan_p": ("research/rule53-452/work/w71/plan.md",
               "ee84abbc1c7fe717a980a9ea5fff1c68bd8ccbf38bc7817d6d6e5a7f7c41032f"),
    "plan_q": ("research/rule53-452/work/w71/plan2.md",
               "caf7e4cefb48c25adaef1529b8f93197c11b1761d48dc1401f8e602873d65fdf"),
}

LEVELS = ("span_coverage", "span_coverage_1to1", "span_strict", "token_level",
          "pair_existence", "fragment_candidate_level")
SPAN_LEVELS = ("span_coverage", "span_coverage_1to1", "span_strict")

REPORT_CHECKS = [
    ("база v7", "| v7 | base |", ("272/473", "0,575053", "0,596102", "0,347728", "0,656109")),
    ("P1 v7", "| v7 | P1 |", ("250/447", "0,559284", "0,596217", "0,305818")),
    ("P2 v7", "| v7 | P2 |", ("0,536998", "0,576041", "0,333933")),
    ("P3 v7", "| v7 | P3 |", ("0,563758", "0,600296", "0,324336")),
    ("P4 v7", "| v7 | P4 |", ("0,534216", "0,586623", "0,307617")),
    ("P1 gkf", "| gkf | P1 |", ("0,531818", "0,576136", "0,309267")),
    ("фолд v7 №2 базы", "1331/1081/694/1501", ("0,599955", "0,418668")),
    ("фолд gkf №1 базы", "860/1373/531/1444", ("0,474614", "0,487398")),
    ("фолд v7 №0 варианта P1", "20/21/18", ("0,506329", "0,590278")),
    ("фолд v7 №2 варианта P1", "1312/1031/713/1551", ("0,600733", "0,399303")),
]
FORBIDDEN = ("договор выполнен", "метрики закрыты", "характеристика 6 подтверждена",
             "финальное подтверждение получено", "все пороги достигнуты")


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def f1(tp: int, fp: int, fn: int) -> Fraction:
    return Fraction(2 * tp, 2 * tp + fp + fn)


def fpr(fp: int, tn: int | None) -> Fraction | None:
    return None if not tn else Fraction(fp, fp + tn)


def dec(value: Fraction | None) -> str:
    return "—" if value is None else f"{float(value):.6f}".replace(".", ",")


def audit_counters(data: dict) -> tuple[list[dict], list[str]]:
    rows, failures = [], []
    for scheme, policies in data["schemes"].items():
        for name, payload in policies.items():
            folds = payload["folds"]
            total = payload["sum"]
            acc = {level: dict(tp=0, fp=0, fn=0, tn=0) for level in LEVELS}
            for fold in folds:
                for level in LEVELS:
                    for key in ("tp", "fp", "fn", "tn"):
                        acc[level][key] += fold[level][key]
            for level in LEVELS:
                if acc[level] != total[level]:
                    failures.append(f"{scheme}/{name}/{level}: сумма фолдов ≠ сохранённой сумме")
            for index, fold in enumerate(folds):
                for level in LEVELS:
                    c = fold[level]
                    rows.append(dict(scheme=scheme, variant=name, fold=index, level=level,
                                     counters=c, f1=dec(f1(c["tp"], c["fp"], c["fn"])),
                                     fpr=None if level in SPAN_LEVELS else dec(fpr(c["fp"], c["tn"]))))
            for level in LEVELS:
                c = total[level]
                rows.append(dict(scheme=scheme, variant=name, fold="sum", level=level, counters=c,
                                 f1=dec(f1(c["tp"], c["fp"], c["fn"])),
                                 fpr=None if level in SPAN_LEVELS else dec(fpr(c["fp"], c["tn"]))))
    return rows, failures


def audit_report(path: Path) -> tuple[list[dict], list[str]]:
    text = path.read_text(encoding="utf-8")
    lines = text.splitlines()
    results, failures = [], []
    for name, needle, must in REPORT_CHECKS:
        hits = [line for line in lines if needle in line]
        problem = None
        if not hits:
            problem = f"нет строки с «{needle}»"
        else:
            missing = [m for m in must if not any(m in line for line in hits)]
            if missing:
                problem = f"в строке с «{needle}» нет {missing}"
        if problem:
            failures.append(f"{name}: {problem}")
        results.append(dict(name=name, needle=needle, status="ok" if problem is None else problem))
    low = text.lower()
    for bad in FORBIDDEN:
        if bad in low:
            failures.append(f"запрещённая формулировка: «{bad}»")
            results.append(dict(name=f"формулировка {bad}", needle=bad, status="найдено"))
    return results, failures


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Аудит волны 71 по сохранённым счётчикам.")
    ap.add_argument("--check-report", action="store_true")
    ap.add_argument("--json-only", action="store_true")
    ap.add_argument("--out", default=str(W71 / "audit71.json"))
    args = ap.parse_args(argv)

    artifacts, failures = [], []
    for name, (rel, expected) in ARTIFACTS.items():
        path = ROOT / rel
        digest = sha256(path) if path.is_file() else None
        status = "ok" if digest == expected else "SHA не совпал или файла нет"
        if status != "ok":
            failures.append(f"{name}: {status} ({rel})")
        artifacts.append(dict(id=name, path=rel, sha256=digest, expected=expected, status=status))

    data = json.loads((ROOT / ARTIFACTS["counters"][0]).read_text(encoding="utf-8"))
    rows, row_failures = audit_counters(data)
    failures += row_failures
    report_rows, report_failures = ([], [])
    if args.check_report:
        report_rows, report_failures = audit_report(REPORT)
        failures += report_failures

    payload = dict(tool="research/rule53-452/audit71.py", artifacts=artifacts, rows=rows,
                   report_checks=report_rows, failures=failures,
                   not_confirmed=["характеристика 6 на 1200 парах не измерялась",
                                  "закрытая часть 351/248 в волне 71 не читалась",
                                  "val 150 в волне 71 не измерялась",
                                  "приёмка по фолдам не достигнута ни одной политикой"])
    Path(args.out).write_text(json.dumps(payload, ensure_ascii=False, indent=1) + "\n",
                              encoding="utf-8")
    if not args.json_only:
        for a in artifacts:
            print(f"  {a['id']:10s} {str(a['sha256']):64s} {a['status']}")
        print(f"\nСтрок пересчитано: {len(rows)}")
        for check in report_rows:
            print(f"  [{'ok' if check['status'] == 'ok' else 'ОШИБКА'}] {check['name']}"
                  f"{'' if check['status'] == 'ok' else ': ' + check['status']}")
        if failures:
            print("\nРасхождения")
            for item in failures:
                print("  ! " + item)
        else:
            print("\nВсе проверки пройдены.")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
