#!/usr/bin/env python3
"""audit76.py — аудит волны 76 (новая базовая модель: L/H, S/M1/M2/HS, A1/A2) по сохранённым счётчикам.

Проверяет: SHA-256 артефактов, равенство суммы фолдов сохранённой сумме для всех вариантов трёх серий и
обеих схем, пересчёт F1/FPR, совпадение провалов с `fold_failures.json`, отсутствие варианта без
нарушений (отчёт это и утверждает), наличие пересчитанных чисел в отчёте и отсутствие формулировок о
закрытии договора. Ничего не измеряет, к закрытой части не обращается.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / "research/rule53-452/outputs/wave76"
REPORT = BASE / "REPORT.md"

SERIES = ("76", "76b", "76c")
ARTIFACTS = {
    "plan76": ("research/rule53-452/work/w76/plan.md",
               "8a0cdf06de7b51517daac15c8b74288b6ded6a3d02d4a769d426234c578f8843"),
    "plan76b": ("research/rule53-452/work/w76/plan2.md",
                "5909a183aef677e0a33ddd67fa7040f361f0fc98304ab8fc988da596019468e5"),
    "plan76c": ("research/rule53-452/work/w76/plan3.md",
                "21dbe9efc8e418abc63fe1a502143e159a4b09f4eae1b7a5f678edb5d71a24a0"),
    "result76": ("research/rule53-452/outputs/wave76/result76.json",
                 "1d814ce20653b795404da0b70e330ef15ce07f0de05a5ba19b4a87246fc69b07"),
    "result76b": ("research/rule53-452/outputs/wave76/result76b.json",
                  "b014eec63cadec660bd12d16e7727a3c96ff1dd9e061739372edca2c6524d731"),
    "result76c": ("research/rule53-452/outputs/wave76/result76c.json",
                  "5aa6ecf848741bbb8ec690c971f0022df319fea5b7bf456e40f6db51bce58039"),
    "diagnostics": ("research/rule53-452/outputs/wave76/diagnostics.json",
                    "28ff3bcb0a6cd81e95b6bd2a395120ea7db56ee1d023b24b7874d039240733b9"),
    "failures": ("research/rule53-452/outputs/wave76/fold_failures.json",
                 "b7fbbcadb1ac82e87f5b498c36e18ce8fd67cebd1d9a60b54acd8e71d8aeec46"),
    "report": ("research/rule53-452/outputs/wave76/REPORT.md",
               "cbd283900bf220e680e627694b26b99f860ce2e85a73e3ec315e3de610a6abc5"),
}

LEVELS = ("span_coverage", "span_coverage_1to1", "span_strict", "token_level",
          "pair_existence", "fragment_candidate_level")
SPAN_LEVELS = ("span_coverage", "span_coverage_1to1", "span_strict")
GATES = dict(cov=Fraction(1, 2), tok_f1=Fraction(1, 2), tok_fpr=Fraction(2, 5),
             ans_f1=Fraction(1, 2), ans_fpr=Fraction(2, 5))

REPORT_CHECKS = [
    ("база v7", "| 76 | v7 | base |", ("0,575053", "136/124/77", "0,596102", "0,347728", "5153/4638/2345/8700")),
    ("L v7", "| 76 | v7 | L |", ("0,070513", "44/991/169", "0,568889", "0,240741")),
    ("H v7", "| 76 | v7 | H |", ("0,537549", "0,593402", "0,369621")),
    ("S v7", "| 76b | v7 | S |", ("0,176155", "0,600152", "0,333558", "0,654292", "0,266854")),
    ("M1 gkf", "| 76b | gkf | M1 |", ("0,198175", "0,591972", "0,300420")),
    ("HS gkf", "| 76b | gkf | HS |", ("0,550098", "0,594451", "0,387314")),
    ("A1 v7", "| 76c | v7 | A1 |", ("0,548628", "110/78/103", "0,583424", "0,313090",
                                     "4808/4176/2690/9162", "0,613333", "0,182584", "115/65/80/291")),
    ("A1 gkf", "| 76c | gkf | A1 |", ("0,566586", "117/83/96", "0,571310", "0,340606",
                                      "0,606218", "0,207865")),
    ("A2 v7", "| 76c | v7 | A2 |", ("0,085532", "0,572716", "0,280702")),
    ("провал A1 v7 фолд 1", "| v7 | 1 | 0,456", ("НАРУШЕНО", "cov 0.456", "tokF1 0.491", "ansF1 0.423")),
    ("провал A1 gkf фолд 1", "| gkf | 1 | 0,526316", ("0,448933", "0,473908", "НАРУШЕНО")),
    ("диагностика гранулярности", "в 152 из 213 случаях, точно равен предложению — в 101;",
     ("152 из 213", "101")),
    ("потолок оракула", "«оракул по предложениям» даёт покрытие F1 0,389245",
     ("0,389245", "потолок ниже порога 0,50")),
    ("итог: те же фолды", "**Провалы те же фолды.** v7 фолды 1/2/4, gkf фолды 1/3/4",
     ("v7 фолды 1/2/4", "gkf фолды 1/3/4")),
    ("статус", "* Контракт **не подтверждён**: 1200 пар не измерялись", ("1200 пар", "351/248")),
]
FORBIDDEN = ("договор выполнен", "метрики закрыты", "характеристика 6 подтверждена",
             "финальное подтверждение получено", "все пороги достигнуты")


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def f1(tp: int, fp: int, fn: int) -> Fraction:
    return Fraction(2 * tp, 2 * tp + fp + fn)


def fpr(fp: int, tn: int | None) -> Fraction | None:
    return None if not tn else Fraction(fp, fp + tn)


def fold_gate(fold: dict) -> list[str]:
    bad = []
    cov = fold["span_coverage"]
    tok = fold["token_level"]
    ans = fold["pair_existence"]
    cov_f1 = f1(cov["tp"], cov["fp"], cov["fn"])
    tok_f1 = f1(tok["tp"], tok["fp"], tok["fn"])
    tok_fpr = fpr(tok["fp"], tok["tn"])
    ans_f1 = f1(ans["tp"], ans["fp"], ans["fn"])
    ans_fpr = fpr(ans["fp"], ans["tn"])
    if cov_f1 < GATES["cov"]:
        bad.append(f"cov {float(cov_f1):.3f}")
    if tok_f1 < GATES["tok_f1"]:
        bad.append(f"tokF1 {float(tok_f1):.3f}")
    if tok_fpr is not None and tok_fpr > GATES["tok_fpr"]:
        bad.append(f"tokFPR {float(tok_fpr):.3f}")
    if ans_f1 < GATES["ans_f1"]:
        bad.append(f"ansF1 {float(ans_f1):.3f}")
    if ans_fpr is not None and ans_fpr > GATES["ans_fpr"]:
        bad.append(f"ansFPR {float(ans_fpr):.3f}")
    return bad


def dec(value: Fraction | None) -> str:
    return "—" if value is None else f"{float(value):.6f}".replace(".", ",")


def audit_series(series: str, data: dict, saved: dict) -> tuple[list[dict], list[str], dict]:
    rows, failures, recomputed = [], [], {}
    for scheme, variants in data["schemes"].items():
        for name, payload in variants.items():
            folds, total = payload["folds"], payload["sum"]
            acc = {level: dict(tp=0, fp=0, fn=0, tn=0) for level in LEVELS}
            for fold in folds:
                for level in LEVELS:
                    for key in ("tp", "fp", "fn", "tn"):
                        acc[level][key] += fold[level][key]
            for level in LEVELS:
                if acc[level] != total[level]:
                    failures.append(f"76{series}/{scheme}/{name}/{level}: сумма фолдов ≠ сохранённой сумме")
            if len(folds) != 5:
                failures.append(f"76{series}/{scheme}/{name}: фолдов {len(folds)}, ожидалось 5")
            problems = {}
            for index, fold in enumerate(folds):
                bad = fold_gate(fold)
                if bad:
                    problems[f"f{index}"] = bad
                for level in LEVELS:
                    c = fold[level]
                    rows.append(dict(series=series, scheme=scheme, variant=name, fold=index, level=level,
                                     counters=c, f1=dec(f1(c["tp"], c["fp"], c["fn"])),
                                     fpr=None if level in SPAN_LEVELS else dec(fpr(c["fp"], c["tn"]))))
            for level in LEVELS:
                c = total[level]
                rows.append(dict(series=series, scheme=scheme, variant=name, fold="sum", level=level,
                                 counters=c, f1=dec(f1(c["tp"], c["fp"], c["fn"])),
                                 fpr=None if level in SPAN_LEVELS else dec(fpr(c["fp"], c["tn"]))))
            recomputed[f"{scheme}/{name}"] = problems
            declared = saved.get(f"{scheme}/{name}")
            if declared is None:
                failures.append(f"76{series}/{scheme}/{name}: нет записи в fold_failures.json")
            elif declared != problems:
                failures.append(f"76{series}/{scheme}/{name}: провалы не совпали с пересчётом")
    return rows, failures, recomputed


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
    ap = argparse.ArgumentParser(description="Аудит волны 76 по сохранённым счётчикам.")
    ap.add_argument("--check-report", action="store_true")
    ap.add_argument("--json-only", action="store_true")
    ap.add_argument("--out", default=str(BASE / "audit76.json"))
    args = ap.parse_args(argv)

    artifacts, failures = [], []
    for name, (rel, expected) in ARTIFACTS.items():
        path = ROOT / rel
        digest = sha256(path) if path.is_file() else None
        status = "ok" if digest == expected else "SHA не совпал или файла нет"
        if status != "ok":
            failures.append(f"{name}: {status} ({rel})")
        artifacts.append(dict(id=name, path=rel, sha256=digest, expected=expected, status=status))

    saved = json.loads((ROOT / ARTIFACTS["failures"][0]).read_text(encoding="utf-8"))
    rows, clean = [], {}
    for series in SERIES:
        data = json.loads((ROOT / ARTIFACTS[f"result{series}"][0]).read_text(encoding="utf-8"))
        series_rows, series_failures, recomputed = audit_series(series, data, saved.get(series, {}))
        rows += series_rows
        failures += series_failures
        clean[series] = [k for k, v in recomputed.items() if not v]

    if any(clean.values()):
        failures.append(f"вариант без провалов по фолдам: {clean} — отчёт это отрицает")

    report_rows, report_failures = ([], [])
    if args.check_report:
        report_rows, report_failures = audit_report(REPORT)
        failures += report_failures

    payload = dict(tool="research/rule53-452/audit76.py", artifacts=artifacts, rows=rows,
                   variants_without_fold_failures=clean, report_checks=report_rows,
                   failures=failures,
                   not_confirmed=["приёмка по фолдам не достигнута ни одним вариантом волны 76",
                                  "1200 пар не измерялись",
                                  "закрытая часть 351/248 в волне 76 не читалась",
                                  "val 150 в волне 76 не измерялась",
                                  "M7 фактическим маршрутом не подтверждён",
                                  "новая модель не упакована: ZIP/EXE и паритет продукта не проверялись"])
    Path(args.out).write_text(json.dumps(payload, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    if not args.json_only:
        for a in artifacts:
            print(f"  {a['id']:11s} {str(a['sha256']):64s} {a['status']}")
        print(f"\nСтрок пересчитано: {len(rows)}")
        for series, names in clean.items():
            print(f"  серия {series}: вариантов без провалов по фолдам — {names or 'нет'}")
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
