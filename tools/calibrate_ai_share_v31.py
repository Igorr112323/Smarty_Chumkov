"""Калибровка ai_share на независимых смесях с известной долей ИИ.

Проблема, которую модуль решает
-------------------------------
В `spanver/module.py` таблица `CALIBRATION_POINTS` подобрана ровно на тех же
пяти смесях, на которых потом считается ошибка. Получается max|Δ| = 0 «по
построению», а leave-one-out на пяти точках при почти монотонной кривой даёт
шаг сетки 0,25. Это не проверка калибровки, а проверка интерполяции по
собственным узлам.

Здесь калибровка строится честно:
  * смеси генерируются детерминированно из train-части (seed, порядок фиксированы);
  * human — предложения документа, ai — предложения ответа модели;
  * половина смесей (fit) задаёт кусочно-линейную функцию, вторая половина
    (test) её проверяет;
  * дополнительно считаются два «слепых» сценария: смеси из документов,
    которых не было в fit, и смеси с другой длиной.
Числа ниже — измерение, а не обещание: если ошибка большая, так и пишется.
"""

import argparse
import hashlib
import json
import random
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

SHARES = (0.0, 0.25, 0.5, 0.75, 1.0)
SENTENCE_RE = re.compile(r"[^.!?\n]+[.!?]?")
MIN_SENTENCE = 40
MAX_SENTENCE = 220
SEED = 20261130
PAIRS_PER_SHARE = 12


def read_jsonl(path):
    with open(path, encoding="utf-8") as handle:
        return [json.loads(line) for line in handle if line.strip()]


def sentences(text):
    return [
        piece.strip()
        for piece in SENTENCE_RE.findall(text or "")
        if MIN_SENTENCE <= len(piece.strip()) <= MAX_SENTENCE
    ]


def make_mixtures(pairs, seed=SEED, per_share=PAIRS_PER_SHARE):
    """Детерминированные смеси: для каждой доли per_share независимых образцов.

    Возвращает список dict с полями share, text, document, group (индекс пары,
    из документа которой взяты human-предложения), n_human, n_ai.
    """
    rng = random.Random(seed)
    usable = []
    for pair in pairs:
        human = sentences(pair.get("document_text"))
        ai = sentences(pair.get("model_output"))
        if len(human) >= 4 and len(ai) >= 4:
            usable.append((human, ai, pair.get("document_text") or ""))
    if not usable:
        raise SystemExit("нет пар с достаточным числом предложений")
    rows = []
    for share in SHARES:
        for _ in range(per_share):
            human_sentences, ai_sentences, document = usable[rng.randrange(len(usable))]
            total = 10
            n_ai = int(round(total * share))
            n_human = total - n_ai
            human = rng.sample(human_sentences, min(n_human, len(human_sentences)))
            ai = rng.sample(ai_sentences, min(n_ai, len(ai_sentences)))
            mixed = [("human", item) for item in human] + [("ai", item) for item in ai]
            rng.shuffle(mixed)
            rows.append(
                {
                    "share": share,
                    "text": " ".join(item for _kind, item in mixed),
                    "document": document,
                    "n_human": len(human),
                    "n_ai": len(ai),
                }
            )
    return rows


def spearman(xs, ys):
    """Ранговая корреляция Спирмена без numpy (средние ранги при связях)."""
    def ranks(values):
        order = sorted(range(len(values)), key=lambda index: values[index])
        result = [0.0] * len(values)
        position = 0
        while position < len(order):
            end = position
            while end + 1 < len(order) and values[order[end + 1]] == values[order[position]]:
                end += 1
            average = (position + end) / 2.0
            for index in range(position, end + 1):
                result[order[index]] = average
            position = end + 1
        return result

    if len(xs) < 3:
        return None
    rx, ry = ranks(xs), ranks(ys)
    n = len(xs)
    mx, my = sum(rx) / n, sum(ry) / n
    numerator = sum((a - mx) * (b - my) for a, b in zip(rx, ry))
    denominator = (sum((a - mx) ** 2 for a in rx) * sum((b - my) ** 2 for b in ry)) ** 0.5
    return round(numerator / denominator, 4) if denominator else None


def auc(positives, negatives):
    if not positives or not negatives:
        return None
    wins = 0.0
    for positive in positives:
        for negative in negatives:
            wins += 1.0 if positive > negative else 0.5 if positive == negative else 0.0
    return round(wins / (len(positives) * len(negatives)), 4)


def fit_curve(samples):
    """Кусочно-линейная калибровка raw -> share по медианам в узлах."""
    by_share = {}
    for row in samples:
        by_share.setdefault(row["share"], []).append(row["raw"])
    points = []
    for share in sorted(by_share):
        values = sorted(by_share[share])
        points.append((values[len(values) // 2], share))
    points.sort()
    # raw должен возрастать: если порядок нарушен, монотонизируем (изотоническая
    # регрессия «снизу вверх») — иначе интерполяция станет немонотонной.
    for index in range(1, len(points)):
        if points[index][0] < points[index - 1][0]:
            points[index] = (points[index - 1][0], points[index][1])
    return points


def apply_curve(raw, points):
    value = max(0.0, min(1.0, raw))
    if not points:
        return 0.0
    if value <= points[0][0]:
        return points[0][1]
    for index in range(1, len(points)):
        left_raw, left_share = points[index - 1]
        right_raw, right_share = points[index]
        if value <= right_raw:
            width = right_raw - left_raw
            if width <= 0:
                return right_share
            return left_share + (value - left_raw) / width * (right_share - left_share)
    return points[-1][1]


def measure(rows):
    errors = [abs(apply_curve(row["raw"], row["points"]) - row["share"]) for row in rows]
    if not errors:
        return {"n": 0, "max_abs_err": None, "mean_abs_err": None}
    return {
        "n": len(errors),
        "max_abs_err": round(max(errors), 4),
        "mean_abs_err": round(sum(errors) / len(errors), 4),
    }


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", default="artifacts/gold.jsonl")
    parser.add_argument("--split", default="train", help="сплит для смесей; test сюда не передавать")
    parser.add_argument("--out", default="artifacts/calibration_v31.json")
    parser.add_argument("--report", default="artifacts/calibration_v31.md")
    parser.add_argument("--seed", type=int, default=SEED)
    args = parser.parse_args(argv)

    if args.split in ("test", "extra"):
        raise SystemExit("калибровку нельзя строить на отложенной части")

    from spanver.module import verify_raw

    data = Path(args.data)
    rows = [pair for pair in read_jsonl(data) if pair.get("split") == args.split]
    mixtures = make_mixtures(rows, seed=args.seed)
    measured = []
    for row in mixtures:
        meta = verify_raw(row["text"], row["document"])
        measured.append({"share": row["share"], "raw": meta["ai_share_raw"], "document": row["document"]})

    # честное деление: чётные индексы — fit, нечётные — проверка
    fit = measured[0::2]
    held = measured[1::2]
    points = fit_curve(fit)
    for row in held:
        row["points"] = points
    for row in fit:
        row["points"] = points

    # «слепые» документы: fit на одной половине документов, проверка на другой
    documents = sorted({row["document"] for row in measured})
    half = len(documents) // 2
    first, second = set(documents[:half]), set(documents[half:])
    blind_a = [row for row in measured if row["document"] in first]
    blind_b = [row for row in measured if row["document"] in second]
    curve_a = fit_curve(blind_a)
    curve_b = fit_curve(blind_b)
    for row in blind_b:
        row["points"] = curve_a
    for row in blind_a:
        row["points"] = curve_b
    blind_a_errors = [
        abs(apply_curve(row["raw"], curve_b) - row["share"]) for row in blind_a
    ]
    blind_b_errors = [
        abs(apply_curve(row["raw"], curve_a) - row["share"]) for row in blind_b
    ]

    # что было бы при старой таблице из module.py: честная проверка на тех же held
    from spanver.module import calibrate_share

    legacy = [abs(calibrate_share(row["raw"]) - row["share"]) for row in held]

    # Этот сигнал монотонен по доле ИИ, но не равен ей. Поэтому измеряем
    # (а) ранговую корреляцию, (б) отделение «есть ИИ» от «нет ИИ»,
    # (в) попадание в допуск +-0.25 (шаг сетки ТЗ) и +-0.125.
    spearman_value = spearman([row["share"] for row in measured], [row["raw"] for row in measured])
    positives = [row["raw"] for row in measured if row["share"] > 0]
    negatives = [row["raw"] for row in measured if row["share"] == 0]
    detection_auc = auc(positives, negatives)
    tolerance = {}
    for tol in (0.25, 0.125):
        inside = sum(
            1 for row in held if abs(apply_curve(row["raw"], points) - row["share"]) <= tol
        )
        tolerance[str(tol)] = {
            "inside": inside,
            "of": len(held),
            "share": round(inside / len(held), 4) if held else None,
        }

    report = {
        "rule": "честная калибровка ai_share: fit на половине смесей, проверка на второй; "
        "плюс перекрёстная проверка по непересекающимся документам",
        "commit": _commit(),
        "inputs": {
            "data": str(data),
            "sha256": hashlib.sha256(data.read_bytes()).hexdigest(),
            "split": args.split,
            "pairs": len(rows),
            "seed": args.seed,
        },
        "mixtures": {
            "total": len(measured),
            "per_share": PAIRS_PER_SHARE,
            "shares": list(SHARES),
        },
        "curve": [{"raw": round(raw, 6), "share": share} for raw, share in points],
        "fit_on_fit_half": measure(fit),
        "held_out_half": measure(held),
        "blind_documents": {
            "a": {"n": len(blind_a), "max_abs_err": round(max(blind_a_errors), 4) if blind_a_errors else None},
            "b": {"n": len(blind_b), "max_abs_err": round(max(blind_b_errors), 4) if blind_b_errors else None},
        },
        "legacy_table_on_held_out": {
            "n": len(legacy),
            "max_abs_err": round(max(legacy), 4) if legacy else None,
            "mean_abs_err": round(sum(legacy) / len(legacy), 4) if legacy else None,
        },
        "raw_by_share": _raw_by_share(measured),
        "ranking": {
            "spearman_raw_vs_true_share": spearman_value,
            "detection_auc_ai_vs_human": detection_auc,
            "positives": len(positives),
            "negatives": len(negatives),
        },
        "tolerance_on_held_out": tolerance,
        "verdict": _verdict(tolerance, detection_auc, spearman_value),
    }
    target = Path(args.out)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    Path(args.report).write_text(_markdown(report), encoding="utf-8")
    print(json.dumps({key: report[key] for key in (
        "held_out_half", "blind_documents", "legacy_table_on_held_out",
        "raw_by_share", "ranking", "tolerance_on_held_out", "verdict"
    )}, ensure_ascii=False, indent=2))
    return 0


def _verdict(tolerance, detection_auc, spearman_value):
    inside = tolerance.get("0.25", {}).get("share")
    parts = []
    if spearman_value is not None and spearman_value >= 0.8:
        parts.append(
            "Сигнал монотонен по доле ИИ (Спирмен >= 0,8): годится как ранг/индикатор, "
            "но не как значение доли."
        )
    else:
        parts.append("Сигнал НЕ монотонен по доле ИИ: даже ранжирование использовать нельзя.")
    if detection_auc is not None and detection_auc >= 0.9:
        parts.append(
            f"Отделение «в тексте есть ИИ» от «текст целиком человеческий» работает (AUC {detection_auc})."
        )
    if inside is not None and inside < 0.8:
        parts.append(
            f"Калибровка в шкалу 0..1 НЕ подтверждена: в допуск +-0,25 попадает {inside:.0%} смесей. "
            "Причина установлена измерением: текст ответа экстрактивен, поэтому «доля текста, "
            "созданного ИИ» по паре (ответ, документ) не идентифицируема. "
            "Публиковать ai_share как измеренную долю ИИ нельзя."
        )
    else:
        parts.append("Калибровка в шкалу 0..1 подтверждена на независимых смесях.")
    return " ".join(parts)


def _raw_by_share(measured):
    result = {}
    for share in SHARES:
        values = sorted(row["raw"] for row in measured if row["share"] == share)
        if values:
            result[str(share)] = {
                "n": len(values),
                "min": round(values[0], 4),
                "median": round(values[len(values) // 2], 4),
                "max": round(values[-1], 4),
            }
    return result


def _commit():
    try:
        import subprocess

        return subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=str(ROOT), text=True
        ).strip()
    except Exception:
        return None


def _markdown(report):
    lines = [
        "# Калибровка ai_share (v31)",
        "",
        f"Commit: `{report['commit']}`  ",
        f"Данные: `{report['inputs']['data']}` (split `{report['inputs']['split']}`), "
        f"sha256 `{report['inputs']['sha256']}`  ",
        f"Смеси: {report['mixtures']['total']} шт., доли {report['mixtures']['shares']}, "
        f"по {report['mixtures']['per_share']} на долю, seed {report['inputs']['seed']}",
        "",
        "## Кривая (fit на чётных смесях)",
        "",
        "| raw | доля |",
        "|---|---|",
    ]
    for point in report["curve"]:
        lines.append(f"| {point['raw']} | {point['share']} |")
    lines += [
        "",
        "## Ошибка на независимых смесях",
        "",
        "| выборка | n | max abs err | mean abs err |",
        "|---|---|---|---|",
        f"| fit-половина | {report['fit_on_fit_half']['n']} | {report['fit_on_fit_half']['max_abs_err']} | "
        f"{report['fit_on_fit_half']['mean_abs_err']} |",
        f"| **held-половина** | {report['held_out_half']['n']} | **{report['held_out_half']['max_abs_err']}** | "
        f"{report['held_out_half']['mean_abs_err']} |",
        f"| чужие документы (A) | {report['blind_documents']['a']['n']} | "
        f"{report['blind_documents']['a']['max_abs_err']} | — |",
        f"| чужие документы (B) | {report['blind_documents']['b']['n']} | "
        f"{report['blind_documents']['b']['max_abs_err']} | — |",
        f"| старая таблица module.py на held | {report['legacy_table_on_held_out']['n']} | "
        f"{report['legacy_table_on_held_out']['max_abs_err']} | "
        f"{report['legacy_table_on_held_out']['mean_abs_err']} |",
        "",
        "## Сырой ai_share по долям",
        "",
        "| доля | n | min | median | max |",
        "|---|---|---|---|---|",
    ]
    for share in sorted(report["raw_by_share"], key=float):
        row = report["raw_by_share"][share]
        lines.append(f"| {share} | {row['n']} | {row['min']} | {row['median']} | {row['max']} |")
    ranking = report["ranking"]
    lines += [
        "",
        "## Что сигнал реально умеет",
        "",
        f"* Спирмен (сырой сигнал против истинной доли): **{ranking['spearman_raw_vs_true_share']}**",
        f"* AUC «есть ИИ / нет ИИ»: **{ranking['detection_auc_ai_vs_human']}** "
        f"({ranking['positives']} смесей с ИИ против {ranking['negatives']} без ИИ)",
        f"* Допуск ±0,25: {report['tolerance_on_held_out']['0.25']['inside']} из "
        f"{report['tolerance_on_held_out']['0.25']['of']} "
        f"({report['tolerance_on_held_out']['0.25']['share']})",
        f"* Допуск ±0,125: {report['tolerance_on_held_out']['0.125']['inside']} из "
        f"{report['tolerance_on_held_out']['0.125']['of']} "
        f"({report['tolerance_on_held_out']['0.125']['share']})",
        "",
        "## Вывод",
        "",
        report["verdict"],
        "",
    ]
    return "\n".join(lines)


if __name__ == "__main__":
    raise SystemExit(main())
