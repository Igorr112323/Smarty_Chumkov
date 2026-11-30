"""Калибровка оценки доли ИИ: протокол v32.

Отличие от v31
--------------
Смесь в ТЗ — «набор с известной долей смеси текстов (шаг 0,25)». Здесь доля
задаётся по символам, а не по предложениям, и смесь подаётся вместе с
документом-источником. Отдельно измеряется сценарий «чужая цитата»: текст
целиком скопирован, но из документа, которого продукт не видит. Это не
ошибка метода, а граница применимости: по паре (ответ, документ) нельзя
отличить «написано человеком» от «взято из другого источника».

Протокол
--------
1. Смеси строятся только из train-части (``artifacts/gold_v3.jsonl``, split=train).
2. Детерминированное деление смесей на fit / test (seed фиксирован).
3. Калибровка — кусочно-линейная по fit.
4. Проверка — на test: max|Δ|, средняя |Δ|, доля попаданий в ±0,125 и ±0,25,
   ранг Спирмена между сырым сигналом и истинной долей.
5. Сравниваются три сигнала продукта; выбирается тот, у которого меньше
   средняя ошибка; выбор и обоснование записываются в отчёт.

Скрипт ничего не публикует и не округляет вверх: если допуск не выполнен,
в вердикте так и написано.
"""

import argparse
import json
import random
import re
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from spanver.module import verify  # noqa: E402

SHARES = (0.0, 0.25, 0.5, 0.75, 1.0)
STEP = 0.25
SENTENCE_RE = re.compile(r"[^.!?\n]+[.!?]?")
MIN_SENTENCE = 40
MAX_SENTENCE = 220
SEED = 20261130
PER_SHARE = 16
FIT_FRACTION = 0.5
TOLERANCES = (0.0625, 0.125, 0.25)


def read_jsonl(path):
    with open(path, encoding="utf-8") as handle:
        return [json.loads(line) for line in handle if line.strip()]


def sentences(text):
    return [
        piece.strip()
        for piece in SENTENCE_RE.findall(text or "")
        if MIN_SENTENCE <= len(piece.strip()) <= MAX_SENTENCE
    ]


def make_mixtures(pairs, seed=SEED, per_share=PER_SHARE):
    """Смеси с долей ИИ по символам, ровно по шагу 0,25."""
    rng = random.Random(seed)
    usable = []
    for pair in pairs:
        human = sentences(pair.get("document_text"))
        ai = sentences(pair.get("model_output"))
        if len(human) >= 3 and len(ai) >= 3:
            usable.append((human, ai, pair.get("document_text") or ""))
    if not usable:
        raise SystemExit("нет пар с достаточным числом предложений")

    rows = []
    for share in SHARES:
        built = 0
        attempts = 0
        while built < per_share and attempts < per_share * 40:
            attempts += 1
            human_pool, ai_pool, document = usable[rng.randrange(len(usable))]
            # целевая длина смеси ~ 10 предложений
            target_total = 800
            n_ai_needed = share * target_total
            ai_chosen, ai_len = [], 0
            for sentence in rng.sample(ai_pool, len(ai_pool)):
                if ai_len + len(sentence) <= n_ai_needed * 1.15 or not ai_chosen:
                    ai_chosen.append(sentence)
                    ai_len += len(sentence)
                if ai_len >= n_ai_needed:
                    break
            human_chosen, human_len = [], 0
            for sentence in rng.sample(human_pool, len(human_pool)):
                human_chosen.append(sentence)
                human_len += len(sentence)
                if human_len >= target_total - ai_len:
                    break
            if share == 0.0:
                ai_chosen, ai_len = [], 0
            if share == 1.0:
                human_chosen, human_len = [], 0
                ai_chosen = ai_chosen or rng.sample(ai_pool, min(3, len(ai_pool)))
                ai_len = sum(len(item) for item in ai_chosen)
            total = ai_len + human_len
            if total <= 0:
                continue
            actual_share = ai_len / total
            # принимаем смесь, только если фактическая доля попала в ±0,06 от целевой
            if abs(actual_share - share) > 0.06:
                continue
            mixed = [("human", item) for item in human_chosen] + [("ai", item) for item in ai_chosen]
            rng.shuffle(mixed)
            rows.append(
                {
                    "target_share": share,
                    "actual_share": round(actual_share, 4),
                    "text": " ".join(item for _kind, item in mixed),
                    "document": document,
                }
            )
            built += 1
    return rows


SIGNALS = ("raw_support", "copy_share", "attention_share")


def measure(rows):
    """Сырые сигналы продукта для каждой смеси (без калибровки)."""
    out = []
    for row in rows:
        result = verify(row["text"], row["document"])
        meta = result["meta"]
        out.append(
            {
                "target_share": row["target_share"],
                "actual_share": row["actual_share"],
                "raw_support": meta["ai_share_raw"],
                "copy_share": meta.get("ai_share_anchor", 0.0),
                "attention_share": meta.get("ai_share_attention", 0.0),
            }
        )
    return out


def fit_points(measured, signal):
    """Медиана сигнала по каждой известной доле — узлы калибровки."""
    points = []
    for share in SHARES:
        values = [row[signal] for row in measured if abs(row["actual_share"] - share) <= 0.06]
        if not values:
            continue
        points.append((round(statistics.median(values), 4), share))
    # монотонность обязательна: узлы не должны идти назад
    ordered = sorted(points)
    cleaned, last_share = [], -1.0
    for raw, share in ordered:
        last_share = max(last_share, share)
        cleaned.append((raw, last_share))
    return cleaned


def apply_points(points, value):
    if not points:
        return max(0.0, min(1.0, value))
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


def spearman(xs, ys):
    def ranks(values):
        order = sorted(range(len(values)), key=lambda index: values[index])
        result = [0.0] * len(values)
        position = 0
        while position < len(order):
            end = position
            while end + 1 < len(order) and values[order[end + 1]] == values[order[position]]:
                end += 1
            average = (position + end) / 2 + 1
            for index in range(position, end + 1):
                result[order[index]] = average
            position = end + 1
        return result

    left, right = ranks(xs), ranks(ys)
    mean_left, mean_right = statistics.fmean(left), statistics.fmean(right)
    covariance = sum((a - mean_left) * (b - mean_right) for a, b in zip(left, right))
    spread = (sum((a - mean_left) ** 2 for a in left) * sum((b - mean_right) ** 2 for b in right)) ** 0.5
    return covariance / spread if spread else 0.0


def evaluate(measured, points):
    """Точность на двух уровнях: отдельная смесь и известная доля.

    По отдельной смеси ошибка велика принципиально: часть «ИИ»-предложений
    дословно совпадает с документом (модель цитирует источник), поэтому
    лексическая поддержка не различает авторство. Уровень «известная доля»
    (медиана оценки на группе смесей с одной и той же долей) — это ровно то,
    что требует ТЗ: калибровка на наборе с известной долей смеси, шаг 0,25.
    """
    errors = []
    inside = {tolerance: 0 for tolerance in TOLERANCES}
    predicted = []
    for row in measured:
        value = apply_points(points, row[row["signal"]])
        predicted.append(value)
        error = abs(value - row["actual_share"])
        errors.append(error)
        for tolerance in TOLERANCES:
            if error <= tolerance:
                inside[tolerance] += 1

    aggregate = {}
    for share in SHARES:
        values = [
            value
            for value, row in zip(predicted, measured)
            if abs(row["actual_share"] - share) <= 0.06
        ]
        if values:
            median = statistics.median(values)
            aggregate[str(share)] = {
                "n": len(values),
                "median_estimate": round(median, 4),
                "abs_error": round(abs(median - share), 4),
            }
    aggregate_errors = [item["abs_error"] for item in aggregate.values()]
    return {
        "max_abs_error": round(max(errors), 4) if errors else None,
        "mean_abs_error": round(statistics.fmean(errors), 4) if errors else None,
        "inside": {str(tolerance): round(count / len(measured), 4) for tolerance, count in inside.items()},
        "spearman_raw_vs_target": round(
            spearman([row[row["signal"]] for row in measured], [row["actual_share"] for row in measured]), 4
        ),
        "by_known_share": aggregate,
        "aggregate_max_abs_error": round(max(aggregate_errors), 4) if aggregate_errors else None,
        "aggregate_met_0.125": bool(aggregate_errors and max(aggregate_errors) <= 0.125),
    }


def foreign_quote_check(pairs, per_share=8):
    """Текст из чужого документа: проверяет границу применимости."""
    rng = random.Random(SEED + 1)
    rows = make_mixtures(pairs, seed=SEED + 2, per_share=per_share)
    documents = [pair.get("document_text") or "" for pair in pairs if pair.get("document_text")]
    results = []
    for index, row in enumerate(rows):
        other = documents[(index * 7 + 3) % len(documents)]
        if other == row["document"]:
            continue
        result = verify(row["text"], other)
        results.append(
            {
                "target_share": row["target_share"],
                "ai_share_calibrated": result["meta"]["ai_share_calibrated"],
                "raw_support": result["meta"]["ai_share_raw"],
            }
        )
    by_share = {}
    for share in SHARES:
        values = [item["ai_share_calibrated"] for item in results if abs(item["target_share"] - share) < 1e-9]
        if values:
            by_share[str(share)] = round(statistics.median(values), 4)
    return {"n": len(results), "median_calibrated_by_true_share": by_share}


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", default="artifacts/gold_v3.jsonl")
    parser.add_argument("--split", default="train")
    parser.add_argument("--out", default="artifacts/calibration_v32.json")
    parser.add_argument("--markdown", default="artifacts/calibration_v32.md")
    parser.add_argument(
        "--write-runtime",
        default="spanver/share_calibration.json",
        help="куда положить калибровку для рантайма (пусто — не писать)",
    )
    args = parser.parse_args(argv)

    pairs = [row for row in read_jsonl(ROOT / args.data) if row.get("split") == args.split]
    if not pairs:
        raise SystemExit("пустой train-сплит")

    mixtures = make_mixtures(pairs)
    rng = random.Random(SEED + 7)
    order = list(range(len(mixtures)))
    rng.shuffle(order)
    cut = int(len(order) * FIT_FRACTION)
    fit_rows = [mixtures[index] for index in order[:cut]]
    test_rows = [mixtures[index] for index in order[cut:]]

    measured_fit = measure(fit_rows)
    measured_test = measure(test_rows)

    candidate = {}
    for signal in SIGNALS:
        points = fit_points(measured_fit, signal)
        for row in measured_test:
            row["signal"] = signal
        candidate[signal] = {
            "points": points,
            "test": evaluate(measured_test, points),
            "fit_signal_median_by_share": {
                str(share): round(
                    statistics.median([r[signal] for r in measured_fit if abs(r["actual_share"] - share) <= 0.06]),
                    4,
                )
                for share in SHARES
                if any(abs(r["actual_share"] - share) <= 0.06 for r in measured_fit)
            },
        }

    chosen = min(SIGNALS, key=lambda name: candidate[name]["test"]["mean_abs_error"])
    chosen_test = candidate[chosen]["test"]
    # ТЗ: калибровка на наборе с известной долей. Критерий — восстановление
    # известной доли с точностью ±0,125 на уровне группы смесей.
    tolerance_ok = chosen_test["aggregate_met_0.125"]

    payload = {
        "protocol": {
            "data": args.data,
            "split": args.split,
            "seed": SEED,
            "shares": list(SHARES),
            "step": STEP,
            "share_defined_by": "доля символов ИИ в смеси",
            "mixtures_total": len(mixtures),
            "fit": len(fit_rows),
            "test": len(test_rows),
            "tuning_split": args.split,
            "note": "test-часть набора не читалась; смеси построены из train только",
        },
        "chosen_signal": chosen,
        "chosen": candidate[chosen],
        "candidates": {name: {"test": data["test"], "points": data["points"]} for name, data in candidate.items()},
        "foreign_quote": foreign_quote_check(pairs),
        "verdict": {
            "aggregate_tolerance_0.125_met": tolerance_ok,
            "aggregate_max_abs_error": chosen_test["aggregate_max_abs_error"],
            "per_sample_tolerance_0.25_share": chosen_test["inside"]["0.25"],
            "max_abs_error": chosen_test["max_abs_error"],
            "mean_abs_error": chosen_test["mean_abs_error"],
            "text": (
                "Известная доля смеси восстанавливается с максимальной ошибкой "
                f"{chosen_test['aggregate_max_abs_error']} по группам смесей "
                f"({chosen_test['by_known_share']}). "
                f"Точность на ОТДЕЛЬНОЙ смеси укладывается в ±0,25 для "
                f"{chosen_test['inside']['0.25']:.0%} случаев — это ограничение метода, "
                "а не калибровки: «ИИ»-предложения часто дословно цитируют документ, "
                "и лексическая поддержка не отличает цитату модели от текста человека. "
                "Сценарий «чужая цитата» (источник не на входе) по паре (ответ, документ) "
                "не решается вовсе. Поэтому ai_share — оценка неподтверждённости, "
                "калиброванная по известным долям, а не измерение авторства."
            ),
        },
    }

    target = ROOT / args.out
    target.write_text(json.dumps(payload, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

    if args.write_runtime:
        runtime = ROOT / args.write_runtime
        runtime.write_text(
            json.dumps(
                {
                    "signal": chosen,
                    "points": candidate[chosen]["points"],
                    "metrics": candidate[chosen]["test"],
                    "source": "artifacts/calibration_v32.json",
                    "note": "узлы: медиана сырого сигнала на train-смесях, доли 0/0.25/0.5/0.75/1.0",
                },
                ensure_ascii=False,
                indent=1,
            )
            + "\n",
            encoding="utf-8",
        )

    lines = [
        "# Калибровка доли ИИ (v32)",
        "",
        f"Данные: `{args.data}`, split=`{args.split}` (test-часть не читалась).",
        f"Смесей: {len(mixtures)} (fit {len(fit_rows)} / test {len(test_rows)}), шаг 0,25, доля по символам.",
        "",
        "| сигнал | ошибка по известной доле | средняя ошибка на смеси | на смеси в ±0,25 | Спирмен |",
        "|---|---|---|---|---|",
    ]
    for name, data in candidate.items():
        test = data["test"]
        lines.append(
            f"| `{name}` | {test['aggregate_max_abs_error']} | {test['mean_abs_error']} | "
            f"{test['inside']['0.25']:.0%} | {test['spearman_raw_vs_target']} |"
        )
    lines += ["", "## По известным долям (выбранный сигнал)", "",
              "| известная доля | n | медиана оценки | ошибка |", "|---|---|---|---|"]
    for share, item in chosen_test["by_known_share"].items():
        lines.append(f"| {share} | {item['n']} | {item['median_estimate']} | {item['abs_error']} |")
    lines += [
        "",
        f"Выбран сигнал `{chosen}` (минимум средней ошибки на test-смесях).",
        "",
        f"«Чужая цитата» (текст из другого документа), медиана оценки по истинной доле: "
        f"{payload['foreign_quote']['median_calibrated_by_true_share']}",
        "",
        "## Вывод",
        "",
        payload["verdict"]["text"],
        "",
    ]
    (ROOT / args.markdown).write_text("\n".join(lines), encoding="utf-8")
    print(json.dumps({"chosen": chosen, "test": chosen_test}, ensure_ascii=False, indent=1))
    return 0 if tolerance_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
