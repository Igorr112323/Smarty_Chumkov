#!/usr/bin/env python3
"""audit75.py — аудит волн 72–75 (постобработка спанов rule53) по сохранённым счётчикам.

Проверяет: SHA-256 артефактов, равенство суммы фолдов сохранённой сумме для всех вариантов четырёх
волн и обеих схем, пересчёт F1/FPR по фолдам, совпадение пересчитанных провалов с сохранённым файлом
`fold_failures.json`, наличие пересчитанных чисел в отчёте и отсутствие формулировок о закрытии
договора. Ничего не измеряет, к закрытой части не обращается.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / "research/rule53-452/outputs"
REPORT = BASE / "wave75/REPORT.md"

WAVES = ("72", "73", "74", "75")
ARTIFACTS = {
    "plan72": ("research/rule53-452/work/w72/plan.md",
               "ecdd2f51d4f2828c5a4763f7f1f05c765a03aff91ef3d179e2762669c9f4846f"),
    "result72": ("research/rule53-452/outputs/wave72/result72.json",
                 "1d80bf7f4d775e83c2c17325b409ebde431ec7f2dc37b99c702565e9e3a95383"),
    "plan73": ("research/rule53-452/work/w73/plan.md",
               "1dd17c352802110c89d1c5001c05138bcf96be55eb8b8e6408911104a08e1031"),
    "result73": ("research/rule53-452/outputs/wave73/result73.json",
                 "539c8cfa737678c002a82bd06c81fa2f653012100badca4b55157abb79753d1d"),
    "plan74": ("research/rule53-452/work/w74/plan.md",
               "afc7f91e7fffb27a8bd63e4fbf708c8d2502329fac50d6ed3a25b8c399118a61"),
    "result74": ("research/rule53-452/outputs/wave74/result74.json",
                 "534eac14e10dcdedc05d65a49e8f91ea2dd743053f396b9cd80a90134bc53150"),
    "plan75": ("research/rule53-452/work/w75/plan.md",
               "c456dabd062ee682452d47d54b64f0ffa2125f66730f44c20a43bcf1a3f41879"),
    "result75": ("research/rule53-452/outputs/wave75/result75.json",
                 "570ec9e4fbe87958c00ad46e51500edc99f1072d3ee154df3b931f82ca295a7a"),
    "failures": ("research/rule53-452/outputs/wave75/fold_failures.json",
                 "311b58ef834075f0c25e76c4f27323d3115d2eeb5bca8c4d5c0476fcfb779723"),
    "report": ("research/rule53-452/outputs/wave75/REPORT.md",
               "3f39942754d4ba4a402a8222088950b5723e13fd28df081e271a7a5d9242d898"),
}

LEVELS = ("span_coverage", "span_coverage_1to1", "span_strict", "token_level",
          "pair_existence", "fragment_candidate_level")
SPAN_LEVELS = ("span_coverage", "span_coverage_1to1", "span_strict")
GATES = dict(cov=Fraction(1, 2), tok_f1=Fraction(1, 2), tok_fpr=Fraction(2, 5),
             ans_f1=Fraction(1, 2), ans_fpr=Fraction(2, 5))

REPORT_CHECKS = [
    ("база v7", "| 72 | v7 | base |", ("0,575053", "136/124/77", "0,596102", "0,347728", "5153/4638/2345/8700")),
    ("S2 v7", "| 72 | v7 | S2 |", ("0,587234", "0,593297", "0,375544")),
    ("S2 gkf", "| 72 | gkf | S2 |", ("0,596195", "0,595966", "0,387764")),
    ("B1 v7", "| 73 | v7 | B1 |", ("0,602972", "0,599573", "0,396611")),
    ("B2 gkf", "| 73 | gkf | B2 |", ("0,611814", "0,613062", "0,398710")),
    ("M1 v7", "| 74 | v7 | M1 |", ("0,597458", "0,591793", "0,391063")),
    ("M1 gkf", "| 74 | gkf | M1 |", ("0,600423", "0,606208", "0,402309")),
    ("K1 v7", "| 75 | v7 | K1 |", ("0,551724", "0,596706", "0,332134", "0,590426", "0,196629")),
    ("K2 gkf", "| 75 | gkf | K2 |", ("0,599057", "0,588657", "0,381916", "0,584615", "0,227528")),
    ("база v7 фолд 2", "| 72 | v7/base | f2: tokFPR 0.419 |", ("f2: tokFPR 0.419",)),
    ("база gkf фолд 1", "| 72 | gkf/base | f1: tokF1 0.475, tokFPR 0.487 |", ("0.475", "0.487")),
    ("пофолдовые провалы 75 v7 K1", "| 75 | v7/K1 |", ("f1: cov 0.421, tokF1 0.342, ansF1 0.353",)),
    ("итог: база нарушает сама", "**база rule53 сама нарушает пофолдовые пороги** — в схеме v7 фолд 2 имеет token-FPR 0,418668",
     ("база rule53 сама нарушает пофолдовые пороги", "0,418668")),
    ("итог: gkf фолд 1", "в схеме gkf фолд 1 имеет token-F1 0,474614 при token-FPR 0,487398",
     ("0,474614", "0,487398")),
    ("итог: K1 v7 фолд 1", "обваливает полноту в v7 фолд 1 (token-F1 0,342045)", ("0,342045",)),
    ("статус", "* Контракт **не подтверждён**: 1200 пар не измерялись", ("1200 пар", "351/248")),
    ("статус: val и M7", "val 150 в волнах 72–75 не измерялась, M7 фактическим маршрутом не подтверждён",
     ("val 150", "M7")),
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
    """Возвращает список нарушений порогов для одного фолда (пусто — фолд в норме)."""
    bad = []
    cov = f1(**{k: fold["span_coverage"][k] for k in ("tp", "fp", "fn")})
    tok = fold["token_level"]
    ans = fold["pair_existence"]
    tok_f1 = f1(tok["tp"], tok["fp"], tok["fn"])
    tok_fpr = fpr(tok["fp"], tok["tn"])
    ans_f1 = f1(ans["tp"], ans["fp"], ans["fn"])
    ans_fpr = fpr(ans["fp"], ans["tn"])
    if cov < GATES["cov"]:
        bad.append(f"cov {float(cov):.3f}")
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


def audit_wave(wave: str, data: dict, saved_failures: dict) -> tuple[list[dict], list[str], dict]:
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
                    failures.append(f"в{wave} {scheme}/{name}/{level}: сумма фолдов ≠ сохранённой сумме")
            if len(folds) != 5:
                failures.append(f"в{wave} {scheme}/{name}: фолдов {len(folds)}, ожидалось 5")
            bad = {}
            for index, fold in enumerate(folds):
                problems = fold_gate(fold)
                if problems:
                    bad[f"f{index}"] = problems
                for level in LEVELS:
                    c = fold[level]
                    rows.append(dict(wave=wave, scheme=scheme, variant=name, fold=index, level=level,
                                     counters=c, f1=dec(f1(c["tp"], c["fp"], c["fn"])),
                                     fpr=None if level in SPAN_LEVELS else dec(fpr(c["fp"], c["tn"]))))
            for level in LEVELS:
                c = total[level]
                rows.append(dict(wave=wave, scheme=scheme, variant=name, fold="sum", level=level,
                                 counters=c, f1=dec(f1(c["tp"], c["fp"], c["fn"])),
                                 fpr=None if level in SPAN_LEVELS else dec(fpr(c["fp"], c["tn"]))))
            recomputed[f"{scheme}/{name}"] = bad
            declared = saved_failures.get(f"{scheme}/{name}")
            if declared is None:
                failures.append(f"в{wave} {scheme}/{name}: нет записи в fold_failures.json")
            elif declared != bad:
                failures.append(f"в{wave} {scheme}/{name}: провалы не совпали с пересчётом")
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
    ap = argparse.ArgumentParser(description="Аудит волн 72–75 по сохранённым счётчикам.")
    ap.add_argument("--check-report", action="store_true")
    ap.add_argument("--json-only", action="store_true")
    ap.add_argument("--out", default=str(BASE / "wave75/audit75.json"))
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
    rows, accepted = [], {}
    for wave in WAVES:
        data = json.loads((ROOT / ARTIFACTS[f"result{wave}"][0]).read_text(encoding="utf-8"))
        wave_rows, wave_failures, recomputed = audit_wave(wave, data, saved.get(wave, {}))
        rows += wave_rows
        failures += wave_failures
        accepted[wave] = {k: not v for k, v in recomputed.items()}

    report_rows, report_failures = ([], [])
    if args.check_report:
        report_rows, report_failures = audit_report(REPORT)
        failures += report_failures

    clean = {wave: [k for k, ok in v.items() if ok] for wave, v in accepted.items()}
    if any(clean.values()):
        failures.append(f"вариант без провалов по фолдам: {clean} — отчёт это отрицает")

    payload = dict(tool="research/rule53-452/audit75.py", artifacts=artifacts, rows=rows,
                   variants_without_fold_failures=clean, report_checks=report_rows,
                   failures=failures,
                   not_confirmed=["приёмка по фолдам не достигнута ни одним вариантом волн 72–75",
                                  "1200 пар не измерялись",
                                  "закрытая часть 351/248 в волнах 72–75 не читалась",
                                  "val 150 в волнах 72–75 не измерялась",
                                  "M7 фактическим маршрутом не подтверждён"])
    Path(args.out).write_text(json.dumps(payload, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    if not args.json_only:
        for a in artifacts:
            print(f"  {a['id']:9s} {str(a['sha256']):64s} {a['status']}")
        print(f"\nСтрок пересчитано: {len(rows)}")
        for wave, names in clean.items():
            print(f"  волна {wave}: вариантов без провалов по фолдам — {names or 'нет'}")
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
