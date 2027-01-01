#!/usr/bin/env python3
"""audit69.py — аудит чисел отчёта волны 69 по сохранённым агрегатам.

Задача скрипта — не измерить что-либо заново, а пересчитать каждое опубликованное
в `outputs/wave69/REPORT.md` число из уже сохранённых счётчиков и проверить три
вещи:

1. SHA-256 каждого артефакта совпадает с зафиксированным (файл не подменён);
2. F1 = 2*TP/(2*TP+FP+FN) и FPR = FP/(FP+TN), посчитанные из TP/FP/FN/TN,
   совпадают с тем, что записано внутри артефакта (точное сравнение дробей для
   CSV и сравнение до 1e-12 для квитанций JSON);
3. в самом отчёте на месте каждой строки стоит именно пересчитанное значение,
   а ошибочные значения не остались нигде.

Скрипт не запускает обучение, не обращается к отложенной части, к val, к M7/M8,
не читает данные корпуса и не меняет evaluator, эталоны, знаменатели, выборки
или пороги. Используются только агрегаты, уже лежащие в репозитории:
квитанции `docs/reports/release53/evidence/`, `outputs/wave67/public1/counts.csv`,
`outputs/wave69/counters.json`, `work/w69/result69e.json`, `outputs/wave69/m7_wave69.json`.

Запуск:
    python3 -B -X utf8 research/rule53-452/audit69.py
    python3 -B -X utf8 research/rule53-452/audit69.py --check-report   # + проверка REPORT.md
    python3 -B -X utf8 research/rule53-452/audit69.py --json-only      # только JSON

Код возврата: 0 — все проверки пройдены; 1 — есть расхождение или отсутствующие
счётчики (строка помечается «не подтверждено»).
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import sys
from dataclasses import dataclass, field
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
W69 = ROOT / "research/rule53-452"
REPORT = W69 / "outputs/wave69/REPORT.md"
OUT = W69 / "outputs/wave69/audit69.json"

# ---------------------------------------------------------------------------
# 1. Артефакты: путь и зафиксированный SHA-256
# ---------------------------------------------------------------------------

ARTIFACTS: dict[str, dict] = {
    "held_receipt": dict(
        path="docs/reports/release53/evidence/rule53_once.json",
        sha256="a7862b6fad2aaf6a97e34a1c49d9da85d01b72364e56e922e5b2defe96ea1e93",
        what="квитанция 13-го замера отложенной части 351 (release53, mode=once, "
             "package 0.2.3 + tools/rule53.py)",
    ),
    "open_receipt": dict(
        path="docs/reports/release53/evidence/open_baselines_53.json",
        sha256="2f783c72ce35dc3bc33f41b2afb80a5aeefb8581e5c2186c783fe466d90c43f2",
        what="квитанция открытых срезов того же замера (mode=dry): val 150 и gold_v3 551",
    ),
    "wave67_val": dict(
        path="research/rule53-452/outputs/wave67/public1/counts.csv",
        sha256="46c9a09c4d8dcca600234714e75fd0180a8f81af7c0e34a768c3c2f5d7085e48",
        what="счётчики волны 67 (линия 452): val 150, методы rule53 и rule53-ordered-452",
    ),
    "wave69_counters": dict(
        path="research/rule53-452/outputs/wave69/counters.json",
        sha256="73b7f4a20f06166a00d3eb61308dd2bf31262b3c843f55a4fc7789f20c3a746c",
        what="сводка волны 69: счётчики 22 вариантов на 551 паре (схемы v7 и gkf)",
    ),
    "wave69_e0": dict(
        path="research/rule53-452/work/w69/result69e.json",
        sha256="6625933245a1fbfef48acabda367a89daec2d1c7b4491a7372bbe2e4dd220982",
        what="первичная запись вариантов E0–E2 (фолды и суммы), из неё собран counters.json",
    ),
    "m7": dict(
        path="research/rule53-452/outputs/wave69/m7_wave69.json",
        sha256="dfe4823ea6fc271ab8dbbe01895ccabd52ae95533bb1f4ed7dfb2eeb96adb5ad",
        what="пересчёт предиката M7 на фактическом compact-маршруте (E0–E2)",
    ),
}

# ---------------------------------------------------------------------------
# 2. Формулы (evaluator 1.0.0, spanver/evaluate.py)
# ---------------------------------------------------------------------------


def f1_fraction(tp: int, fp: int, fn: int) -> Fraction:
    """F1 = 2TP/(2TP+FP+FN). Именно этот знаменатель, а не TP+FP+FN."""
    return Fraction(2 * tp, 2 * tp + fp + fn)


def fpr_fraction(fp: int, tn: int | None) -> Fraction | None:
    """FPR = FP/(FP+TN); для чтений без TN доля ложных срабатываний не определена."""
    if tn is None:
        return None
    return Fraction(fp, fp + tn)


def dec(value: Fraction | None) -> str:
    """Шесть знаков после запятой с запятой-разделителем (как в отчёте)."""
    if value is None:
        return "—"
    return f"{float(value):.6f}".replace(".", ",")


def ratio(value: Fraction) -> str:
    return f"{value.numerator}/{value.denominator}"


# ---------------------------------------------------------------------------
# 3. Строки аудита: что именно опубликовано и из какого счётчика
# ---------------------------------------------------------------------------

# Уровни совпадают с ключами квитанций evaluator 1.0.0.
LEVELS = {
    "coverage": "span_coverage",
    "one": "span_coverage_1to1",
    "strict": "span_strict",
    "tokens": "token_level",
    "answers": "pair_existence",
    "candidates": "fragment_candidate_level",
}
CSV_UNIT = {"coverage": "coverage", "one": "one", "strict": "iou",
            "tokens": "tokens", "answers": "answers", "candidates": "audit"}

# В блоках summary квитанций уровни записаны короткими именами; в full — полными.
SUMMARY_KEY = {"coverage": "cov", "one": "cov1to1", "strict": "strict",
               "tokens": "tok", "answers": "ans"}

# Для этих уровней TN в evaluator не определён, поэтому FPR не считается.
SPAN_LEVELS = ("coverage", "one", "strict")

LEVEL_TITLE = {
    "coverage": "Фрагменты, основное чтение D1 (покрытие ≥ половины эталона)",
    "one": "1:1 (одно-однозначное сопоставление)",
    "strict": "Строгий IoU ≥ 1/2 (он же M1)",
    "tokens": "Токены (микро-усреднение, токенизатор r\"\\S+\")",
    "answers": "Ответы (pair-existence)",
    "candidates": "Кандидаты (замороженный audit-candidates-v1, он же M6)",
}


@dataclass
class Row:
    rid: str
    scope: str            # группа: договор / справочно / целевой ориентир
    sample: str           # выборка
    source: str           # id артефакта
    level: str
    pointer: str | None = None      # для JSON-квитанций
    csv_filter: dict | None = None  # для CSV волны 67
    gates: list = field(default_factory=list)   # [(metric, op, Fraction, подпись)]
    note: str = ""


def gate(metric: str, op: str, value: str | Fraction, label: str):
    return (metric, op, Fraction(value), label)


CONTRACT = "договор, характеристика 5–6"
GATE = "целевой ориентир проекта (docs/protocol.md)"


def held_rows(prefix: str, who: str, label: str) -> list[Row]:
    rows = []
    for rid, level, gates in (
        ("cov", "coverage", [gate("f1", ">=", "1/2", "≥ 0,50")]),
        ("one", "one", []),
        ("strict", "strict", [gate("f1", ">=", "0.55", "M1 ≥ 0,55")]),
        ("tok", "tokens", [gate("f1", ">=", "1/2", "F1 ≥ 0,50"),
                           gate("fpr", "<=", "2/5", "FPR ≤ 0,40"),
                           gate("fpr", "<=", "0.35", "M4 ≤ 0,35"),
                           gate("f1", ">=", "0.58", "M2 ≥ 0,58")]),
        ("ans", "answers", [gate("f1", ">=", "1/2", "F1 ≥ 0,50"),
                            gate("fpr", "<=", "2/5", "FPR ≤ 0,40"),
                            gate("fpr", "<=", "0.30", "M5 ≤ 0,30"),
                            gate("f1", ">=", "0.65", "M3 ≥ 0,65")]),
        ("cand", "candidates", [gate("f1", ">=", "1/2", "F1 ≥ 0,50"),
                                gate("fpr", "<=", "0.20", "M6 ≤ 0,20")]),
    ):
        ptr = f"/held351/summary/{who}/{SUMMARY_KEY[level]}" if level != "candidates" \
            else f"/held351/full/{who}/fragment_candidate_level"
        scope = CONTRACT if rid in ("cov", "tok", "ans") else (
            GATE if rid in ("strict", "cand") else "справочно (не договор)")
        rows.append(Row(f"held.{prefix}.{rid}", scope, f"отложенная 351, {label}",
                        "held_receipt", level, pointer=ptr, gates=gates))
    return rows


def open_rows(scope_prefix: str, sample: str, gates_map: dict) -> list[Row]:
    rows = []
    for rid, level in (("cov", "coverage"), ("one", "one"), ("strict", "strict"),
                       ("tok", "tokens"), ("ans", "answers"), ("cand", "candidates")):
        ptr = f"/open_slices/{scope_prefix}/summary/rule/{SUMMARY_KEY[level]}" \
            if level != "candidates" else \
            f"/open_slices/{scope_prefix}/full/rule/fragment_candidate_level"
        rows.append(Row(f"{scope_prefix}.rule53.{rid}", CONTRACT if rid in ("cov", "tok", "ans")
                        else "справочно", sample, "open_receipt", level,
                        pointer=ptr, gates=gates_map.get(rid, [])))
    return rows


def csv_rows(prefix: str, sample: str, method: str) -> list[Row]:
    rows = []
    for rid, level in (("cov", "coverage"), ("one", "one"), ("strict", "strict"),
                       ("tok", "tokens"), ("ans", "answers"), ("cand", "candidates")):
        rows.append(Row(f"{prefix}.{rid}", "справочно (открытая выборка, не договор)",
                        sample, "wave67_val", level,
                        csv_filter=dict(part="val", scheme="public", fold="sum",
                                        method=method, unit=CSV_UNIT[level])))
    return rows


def wave69_rows() -> list[Row]:
    rows = []
    for rid, level in (("cov", "coverage"), ("one", "one"), ("strict", "strict"),
                       ("tok", "tokens"), ("ans", "answers"), ("cand", "candidates")):
        rows.append(Row(f"g3.E0.{rid}", "открытая train-часть (551 пара), не договор",
                        "gold_v3 551, сумма 5 фолдов, схема v7", "wave69_counters", level,
                        pointer=f"/result69e.json:v7:E0/{LEVELS[level]}"))
    return rows


ROWS: list[Row] = []
ROWS += held_rows("rule53", "rule", "13-й замер, поставка")
ROWS += held_rows("rule48", "ref48", "12-й замер, предыдущий")
ROWS += held_rows("base", "baseline", "замороженная 0.2.3 без правила")
ROWS += open_rows("val150", "val 150 (квитанция release53)", {})
ROWS += open_rows("gold_v3_551", "gold_v3 551 (квитанция release53)", {})
ROWS += csv_rows("val150w67", "val 150 (волна 67, линия 452)", "rule53")
ROWS += wave69_rows()

# ---------------------------------------------------------------------------
# 4. Загрузка счётчиков
# ---------------------------------------------------------------------------


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def resolve_pointer(obj, pointer: str):
    node = obj
    for part in pointer.strip("/").split("/"):
        if isinstance(node, list):
            node = node[int(part)]
        else:
            if part not in node:
                raise KeyError(f"нет узла {part!r} в {pointer!r}")
            node = node[part]
    return node


def read_csv_counters(path: Path, sel: dict) -> tuple[dict, str | None]:
    with path.open(encoding="utf-8-sig", newline="") as fh:
        for row in csv.DictReader(fh):
            if all(row.get(k) == v for k, v in sel.items()):
                tn = int(row["TN"]) if row.get("TN") else None
                counters = dict(tp=int(row["TP"]), fp=int(row["FP"]), fn=int(row["FN"]), tn=tn)
                return counters, row.get("f1")
    raise KeyError(f"нет строки CSV по фильтру {sel}")


def counters_of(row: Row, cache: dict) -> tuple[dict, object]:
    if row.pointer:
        doc = cache.setdefault(row.source, json.loads(
            (ROOT / ARTIFACTS[row.source]["path"]).read_text(encoding="utf-8")))
        node = resolve_pointer(doc, row.pointer)
        counters = dict(tp=int(node["tp"]), fp=int(node["fp"]), fn=int(node["fn"]),
                        tn=None if row.level in SPAN_LEVELS or node.get("tn") in (None, "")
                        else int(node["tn"]))
        return counters, node
    doc_nodes = cache.setdefault("csv:" + row.source, None)
    counters, stored = read_csv_counters(ROOT / ARTIFACTS[row.source]["path"], row.csv_filter)
    return counters, stored


# ---------------------------------------------------------------------------
# 5. Оценка строки
# ---------------------------------------------------------------------------


def compare_stored(node, value: Fraction, fpr: Fraction | None) -> list[str]:
    """Сверка пересчитанного значения с тем, что записано внутри артефакта."""
    problems = []
    if isinstance(node, str):  # CSV: f1 записан сокращённой дробью
        if node:
            stored = Fraction(node)
            if stored != value:
                problems.append(f"в CSV записано f1={node}, пересчёт даёт {ratio(value)}")
    elif isinstance(node, dict):
        stored_f1 = node.get("f1")
        if stored_f1 is not None and abs(float(stored_f1) - float(value)) > 1e-12:
            problems.append(f"в квитанции f1={stored_f1!r}, пересчёт даёт {float(value)!r}")
        stored_fpr = node.get("fpr")
        if stored_fpr is not None and fpr is not None \
                and abs(float(stored_fpr) - float(fpr)) > 1e-12:
            problems.append(f"в квитанции fpr={stored_fpr!r}, пересчёт даёт {float(fpr)!r}")
        if stored_fpr is None and fpr is not None and node.get("fpr", "") != "":
            if "fpr" in node and node["fpr"] is None and node.get("tn") in (None, 0):
                pass  # FPR не определён самим evaluator
            elif "fpr" not in node:
                pass  # агрегат волны 69 хранит только счётчики
            else:
                problems.append("в квитанции нет FPR, а знаменатель FP+TN задан")
    return problems


def verdict(op: str, value: Fraction, limit: Fraction) -> str:
    ok = value >= limit if op == ">=" else value <= limit
    return "выполнен" if ok else "НЕ выполнен"


def build_rows() -> tuple[list[dict], list[str]]:
    cache: dict = {}
    out, failures = [], []
    for row in ROWS:
        entry = dict(id=row.rid, scope=row.scope, sample=row.sample,
                     source=ARTIFACTS[row.source]["path"], level=row.level,
                     title=LEVEL_TITLE[row.level])
        try:
            counters, node = counters_of(row, cache)
        except (KeyError, FileNotFoundError) as exc:
            entry.update(status="не подтверждено", reason=f"счётчики не найдены: {exc}")
            failures.append(f"{row.rid}: счётчики не найдены ({exc})")
            out.append(entry)
            continue
        value = f1_fraction(counters["tp"], counters["fp"], counters["fn"])
        fpr = fpr_fraction(counters["fp"], counters["tn"])
        entry.update(counters=counters, f1=dict(fraction=ratio(value), value=round(float(value), 12),
                                                printed=dec(value)),
                     fpr=None if fpr is None else dict(fraction=ratio(fpr),
                                                       value=round(float(fpr), 12),
                                                       printed=dec(fpr)))
        problems = compare_stored(node, value, fpr)
        gates = []
        for metric, op, limit, label in row.gates:
            measured = value if metric == "f1" else fpr
            if measured is None:
                gates.append(dict(label=label, metric=metric, status="не определено",
                                  limit=str(limit)))
            else:
                gates.append(dict(label=label, metric=metric, limit=float(limit),
                                  value=round(float(measured), 12),
                                  status=verdict(op, measured, limit)))
        entry["gates"] = gates
        if problems:
            entry.update(status="расхождение с артефактом", problems=problems)
            failures.extend(f"{row.rid}: {p}" for p in problems)
        else:
            entry["status"] = "подтверждено"
        out.append(entry)
    return out, failures


def cross_checks(rows: list[dict]) -> tuple[list[dict], list[str]]:
    """Независимые сверки: разные артефакты должны давать одни и те же счётчики."""
    by_id = {r["id"]: r for r in rows if "counters" in r}
    checks, failures = [], []

    def pair(name, left, right, levels):
        a, b = by_id.get(left), by_id.get(right)
        if not a or not b:
            failures.append(f"{name}: нет строк {left}/{right}")
            return
        diff = [lv for lv in levels
                if a["counters"] != b["counters"] and lv == "all"]
        same = a["counters"] == b["counters"]
        checks.append(dict(id=name, left=left, right=right, identical=same,
                           status="совпало" if same else "различие"))
        if not same:
            failures.append(f"{name}: счётчики {left} и {right} различаются")

    # 1. Волна 69 воспроизвела срез gold_v3 551 из квитанции release53 полностью.
    for lv in ("cov", "one", "strict", "tok", "ans", "cand"):
        pair(f"g3.E0.vs.release53.{lv}", f"g3.E0.{lv}", f"gold_v3_551.rule53.{lv}", ("all",))
    # 2. Правило меняет только границы спанов: токены и ответы у 12-го и 13-го замеров совпадают.
    for lv in ("tok", "ans"):
        pair(f"held.rule48.vs.rule53.{lv}", f"held.rule48.{lv}", f"held.rule53.{lv}", ("all",))
    return checks, failures


# ---------------------------------------------------------------------------
# 6. Проверки самого отчёта
# ---------------------------------------------------------------------------

# (описание, подстрока-якорь, обязательные значения в этой строке, запрещённые в этой строке)
REPORT_CHECKS: list[tuple[str, str, tuple[str, ...], tuple[str, ...]]] = [
    ("отложенная 351: покрытие поставки", "107/93/141", ("0,477679",), ("0,475556",)),
    ("отложенная 351: 1:1 поставки", "82/93/166", ("0,387707",), ("0,478134",)),
    ("отложенная 351: строгий IoU поставки", "58/117/190", ("0,274232",), ("0,316076",)),
    ("отложенная 351: токены поставки", "3150/3720/2976/6185", ("0,484765", "0,375568"), ()),
    ("отложенная 351: ответы поставки", "100/65/44/142", ("0,647249", "0,314010"), ()),
    ("отложенная 351: кандидаты поставки", "53/103/489/4040", ("0,151862", "0,024861"), ()),
    ("отложенная 351: предыдущий замер, покрытие", "107/95/141", ("0,475556",), ("0,477679",)),
    ("отложенная 351: предыдущий замер, 1:1", "82/95/166", ("0,385882",), ("0,478134",)),
    ("отложенная 351: предыдущий замер, строгий IoU", "58/119/190", ("0,272941",), ("0,316076",)),
    ("валидация 150 (квитанция release53), покрытие", "32/18/17", ("0,646465",), ()),
    ("валидация 150 (квитанция release53), 1:1", "31/18/18", ("0,632653",), ()),
    ("валидация 150 (квитанция release53), строгий IoU", "22/27/27", ("0,448980",), ("0,487805",)),
    ("валидация 150 (волна 67), покрытие", "31/24/18", ("0,596154",), ()),
    ("валидация 150 (волна 67), 1:1", "29/24/20", ("0,568627",), ()),
    ("валидация 150 (волна 67), строгий IoU", "20/33/29", ("0,392157",), ("0,487805",)),
    ("валидация 150 (волна 67), кандидаты", "16/29/69/1260", ("0,246154", "0,022498"), ("0,280702",)),
    ("gold_v3 551: покрытие", "136/124/77", ("272/473", "0,575053"), ()),
    ("gold_v3 551: 1:1", "131/124/82", ("262/468", "0,559829"), ()),
    ("gold_v3 551: строгий IoU", "110/145/103", ("220/468", "0,470085"), ()),
    ("gold_v3 551: токены", "5153/4638/2345/8700", ("0,596102", "0,347728"), ()),
    ("gold_v3 551: ответы", "145/102/50/254", ("0,656109", "0,286517"), ()),
    ("gold_v3 551: кандидаты", "106/126/306/5216", ("0,329193", "0,023587"), ()),
    ("вариант E0", "| E0 = поставка |", ("0,575053", "0,596102", "0,347728"), ()),
    ("вариант E1", "| E1 = F3 |", ("0,670860", "0,605870", "0,499175"), ()),
    ("вариант E2", "| E2 |", ("0,584946", "0,598520", "0,368121"), ()),
    ("вариант F1", "| F1 |", ("0,546256", "0,583649", "0,321712", "0,628842", "0,266854"), ()),
    ("вариант F2", "| F2 |", ("0,577007", "0,593787", "0,362723", "0,648402", "0,283708"), ()),
    ("варианты A1/A2", "| A1/A2 |", ("0,567531", "0,530785", "0,945119", "0,545194", "0,876404"), ()),
    ("варианты B1/B2", "| B1/B2 |", ("0,012384", "0,081681", "0,040036", "0,334426", "0,165730"), ()),
    ("вариант G1", "| G1 |", ("0,324841", "0,435095", "0,140576", "0,375000", "0,109551"), ()),
    ("вариант G2", "| G2 |", ("0,332248", "0,433273", "0,148148", "0,375000", "0,109551"), ()),
    ("фолд v7 №0", "22/22/16", ("0,536585", "0,596213", "0,260166", "0,650000", "0,240000"), ()),
    ("фолд v7 №1", "25/28/10", ("0,568182", "0,510572", "0,380901", "0,600000", "0,307692"), ()),
    ("фолд v7 №2", "30/25/21", ("0,566038", "0,599955", "0,418668", "0,673469", "0,285714"), ()),
    ("фолд v7 №3", "28/28/13", ("0,577320", "0,570984", "0,314724", "0,659091", "0,320000"), ()),
    ("фолд v7 №4", "31/21/17", ("0,620000", "0,663478", "0,372486", "0,687500", "0,276923"), ()),
    ("фолд gkf №0", "29/20/26", ("0,557692", "0,576936", "0,226925", "0,586957", "0,292308"), ()),
    ("фолд gkf №1", "22/28/15", ("0,505747", "0,474614", "0,487398", "0,619048", "0,306667"), ()),
    ("фолд gkf №2", "31/22/16", ("0,620000", "0,701253", "0,292170", "0,734694", "0,238095"), ()),
    ("фолд gkf №3", "24/32/10", ("0,533333", "0,593767", "0,388359", "0,650602", "0,325000"), ()),
    ("фолд gkf №4", "30/22/10", ("0,652174", "0,624665", "0,311161", "0,682353", "0,260274"), ()),
    ("остаток по фрагментам", "остаток +10 TP", ("117",), ()),
    ("отложенная 351: замороженная 0.2.3, покрытие", "95/138/153", ("0,395010",), ()),
    ("отложенная 351: замороженная 0.2.3, 1:1", "75/138/173", ("0,325380",), ()),
    ("отложенная 351: замороженная 0.2.3, строгий IoU", "55/158/193", ("0,238612",), ()),
    ("отложенная 351: замороженная 0.2.3, токены", "2536/3513/3590/6392", ("0,416591", "0,354669"), ()),
    ("отложенная 351: замороженная 0.2.3, ответы", "106/94/38/113", ("0,616279", "0,454106"), ()),
    ("отложенная 351: замороженная 0.2.3, кандидаты", "48/126/494/4017", ("0,134078", "0,030413"), ()),
    ("отложенная 351: предыдущий замер, токены", "3150/3720/2976/6185", ("0,484765",), ()),
]

# Значения, которых в отчёте быть не должно ни в каком месте: это следствие
# ошибочного знаменателя TP+FP+FN вместо 2TP+FP+FN либо чужого замера.
FORBIDDEN_ANYWHERE = ("0,478134", "0,316076", "0,487805", "0,280702",
                      "164/343", "116/367", "40/82", "32/114")


def check_report(path: Path) -> tuple[list[dict], list[str]]:
    text = path.read_text(encoding="utf-8")
    lines = text.splitlines()
    results, failures = [], []
    for name, needle, must, must_not in REPORT_CHECKS:
        hits = [ln for ln in lines if needle in ln]
        problem = None
        if not hits:
            problem = f"в отчёте нет строки с «{needle}»"
        else:
            missing = [m for m in must if not any(m in ln for ln in hits)]
            if missing:
                problem = f"в строке с «{needle}» нет значений {missing}"
            else:
                bad = [m for m in must_not if any(m in ln for ln in hits)]
                if bad:
                    problem = f"в строке с «{needle}» остались ошибочные значения {bad}"
        if problem:
            failures.append(f"{name}: {problem}")
        results.append(dict(name=name, needle=needle, lines=len(hits),
                            required=list(must), forbidden_in_line=list(must_not),
                            status="ok" if problem is None else problem))
    for bad in FORBIDDEN_ANYWHERE:
        if bad in text:
            failures.append(f"в отчёте осталось ошибочное значение {bad}")
            results.append(dict(name=f"запрещённое значение {bad}", needle=bad, lines=0,
                                required=[], forbidden_in_line=[bad],
                                status="найдено в отчёте"))
    return results, failures


# ---------------------------------------------------------------------------
# 7. Что по сохранённым данным подтвердить нельзя
# ---------------------------------------------------------------------------

UNCONFIRMED = [
    dict(id="contract.char6",
         text="Договорная характеристика 6 (F1 ≥ 0,50 при FPR ≤ 0,40 на отложенной "
              "документно-изолированной части 1200 пар) не измерялась: отложенная часть "
              "351 пара, замера на 1200 парах в репозитории нет."),
    dict(id="val150.era",
         text="Два сохранённых набора счётчиков val 150 (квитанция release53: 32/18/17; "
              "волна 67: 31/24/18) получены на одном и том же файле val (SHA "
              "d2f1bccd…016e6), но при разных сборках правила. Какая именно конфигурация "
              "дала набор волны 67, по сохранённым артефактам не устанавливается; для "
              "договорных выводов val 150 не используется."),
    dict(id="m7.shipped_route",
         text="Целевой ориентир M7 (32/32) подтверждён только для предиката стенда, "
              "который вызывает spanver.module.verify (лексический маршрут). Для "
              "фактического маршрута поставки spanver.product.verify(backend='compact') "
              "официального замера M7 нет; локальный пересчёт волны 69 даёт 8/32 и "
              "повторный прогон в этой задаче не разрешён."),
    dict(id="held.rule53_closure",
         text="Договорные строки «Фрагменты» (0,477679) и «Токены» (0,484765) не закрыты: "
              "F1 ниже 0,50 при сохранении текущих FP/FN. Никакое значение в отчёте не "
              "объявляет эти строки закрытыми."),
]


# ---------------------------------------------------------------------------
# 8. Представление
# ---------------------------------------------------------------------------


def md_table(rows: list[dict]) -> str:
    out = ["| Строка | Уровень | TP | FP | FN | TN | Формула | Значение | FPR | Источник | Статус |",
           "|---|---|---:|---:|---:|---:|---|---:|---:|---|---|"]
    for r in rows:
        if "counters" not in r:
            out.append(f"| `{r['id']}` | {r['title']} | — | — | — | — | — | — | — | "
                       f"`{r['source']}` | **{r['status']}** |")
            continue
        c = r["counters"]
        tn = "—" if c["tn"] is None else str(c["tn"])
        fpr = "—" if r["fpr"] is None else f"{r['fpr']['fraction']} = {r['fpr']['printed']}"
        out.append(f"| `{r['id']}` | {r['title']} | {c['tp']} | {c['fp']} | {c['fn']} | {tn} | "
                   f"{r['f1']['fraction']} | **{r['f1']['printed']}** | {fpr} | "
                   f"`{r['source']}` | {r['status']} |")
    return "\n".join(out)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Аудит чисел отчёта волны 69 по сохранённым агрегатам.")
    ap.add_argument("--check-report", action="store_true",
                    help="дополнительно проверить значения в REPORT.md")
    ap.add_argument("--report", default=str(REPORT))
    ap.add_argument("--out", default=str(OUT))
    ap.add_argument("--json-only", action="store_true")
    args = ap.parse_args(argv)

    art_report, art_failures = [], []
    for name, spec in ARTIFACTS.items():
        path = ROOT / spec["path"]
        if not path.is_file():
            art_failures.append(f"{name}: файл {spec['path']} отсутствует")
            art_report.append(dict(id=name, path=spec["path"], sha256=None,
                                   expected=spec["sha256"], status="файл отсутствует"))
            continue
        digest = sha256(path)
        ok = spec["sha256"] is None or digest == spec["sha256"]
        if not ok:
            art_failures.append(f"{name}: SHA-256 {digest} ≠ {spec['sha256']}")
        art_report.append(dict(id=name, path=spec["path"], sha256=digest,
                               expected=spec["sha256"], status="ok" if ok else "SHA не совпал",
                               what=spec["what"]))

    rows, row_failures = build_rows()
    cross, cross_failures = cross_checks(rows)
    report_results, report_failures = ([], [])
    if args.check_report:
        report_results, report_failures = check_report(Path(args.report))

    payload = dict(
        tool="research/rule53-452/audit69.py",
        purpose="пересчёт чисел отчёта волны 69 только по сохранённым агрегатам",
        artifacts=art_report, rows=rows, cross_checks=cross,
        report_checks=report_results, unconfirmed=UNCONFIRMED,
        failures=art_failures + row_failures + cross_failures + report_failures,
    )
    Path(args.out).write_text(json.dumps(payload, ensure_ascii=False, indent=1) + "\n",
                              encoding="utf-8")

    if not args.json_only:
        print("Артефакты")
        for a in art_report:
            print(f"  {a['id']:16s} {a['sha256'] or '—':64s} {a['status']:16s} {a['path']}")
        print("\nПересчёт строк (формула F1 = 2TP/(2TP+FP+FN), FPR = FP/(FP+TN))")
        print(md_table(rows))
        if args.check_report:
            print("\nПроверка отчёта")
            for r in report_results:
                mark = "ok" if r["status"] == "ok" else "ОШИБКА"
                print(f"  [{mark}] {r['name']}: {r['status'] if r['status'] != 'ok' else ''}".rstrip())
        print("\nНезависимые сверки")
        for c in cross:
            print(f"  [{c['status']}] {c['id']}: {c['left']} ↔ {c['right']}")
        print("\nНе подтверждено по сохранённым данным")
        for u in UNCONFIRMED:
            print(f"  - {u['id']}: {u['text']}")
        if payload["failures"]:
            print("\nРасхождения")
            for f in payload["failures"]:
                print("  ! " + f)
        else:
            print("\nВсе проверки пройдены: каждое число выводится из сохранённых счётчиков.")

    return 1 if payload["failures"] else 0


if __name__ == "__main__":
    sys.exit(main())
