"""Однократный замер поставочной версии: val, OOF и договорная отложенная часть.

Правила, которые скрипт соблюдает:
  * ничего не подбирает: пороги берутся из весов продукта;
  * договорная отложенная часть (``gold1200_v3.jsonl``, split test+extra, 351 пара)
    измеряется один раз и не используется для выбора конфигурации;
  * наборы не смешиваются: у каждого свои строки отчёта и свой n;
  * вопрос пары подаётся отдельной строкой (это недоговорное поле), чтобы было
    видно разницу между договорным входом и «с вопросом».

Результат — ``artifacts/eval_v32.json`` с хешами данных, весов и конфигурации.
"""

import argparse
import hashlib
import json
import platform
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from spanver.evaluate import metrics  # noqa: E402
from spanver.module import verify  # noqa: E402

SETS = {
    "val150": ("artifacts/gold_v3.jsonl", ("val",), "подбор"),
    "holdout351": ("artifacts/gold1200_v3.jsonl", ("test", "extra"), "договорная отложенная часть"),
    "test301_only": ("artifacts/gold.jsonl", ("test",), "справочно, не подменяет 351"),
}


def sha256(path):
    return hashlib.sha256((ROOT / path).read_bytes()).hexdigest()


def read(path, splits):
    rows = []
    for line in (ROOT / path).read_text(encoding="utf-8").splitlines():
        if line.strip():
            row = json.loads(line)
            if row.get("split") in splits:
                rows.append(row)
    return rows


def level(result):
    """Три уровня считаются одной и той же функцией, но возвращают разный набор.

    На уровне фрагментов есть tp/fp/fn; на уровнях токенов и ответов метрика
    считает только P/R/F1 — это свойство `spanver/evaluate.py`, и подменять его
    «добавлением» tp ради красоты отчёта нельзя.
    """
    out = {
        "precision": round(result["precision"], 4),
        "recall": round(result["recall"], 4),
        "f1": round(result["f1"], 4),
    }
    for key in ("tp", "fp", "fn"):
        if key in result:
            out[key] = result[key]
    return out


def measure(rows, use_question):
    def predict(row):
        question = (row.get("query_text") or None) if use_question else None
        return verify(row["model_output"], row["document_text"], question=question)["spans"]

    result = metrics(rows, predict)
    return {
        "n_pairs": result["n_pairs"],
        "n_pairs_with_spans": result["n_pairs_with_spans"],
        "n_neg_pairs": result["n_neg_pairs"],
        "span": level(result["span_level"]),
        "token": level(result["token_level"]),
        "pair": level(result["pair_level"]),
        "fpr": round(result["fpr"], 4),
        "iou_threshold": 0.5,
    }


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", default="artifacts/eval_v32.json")
    parser.add_argument("--markdown", default="artifacts/eval_v32.md")
    args = parser.parse_args(argv)

    started = time.perf_counter()
    payload = {
        "generated_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "python": platform.python_version(),
        "backend": "lexical (stdlib), веса v11 по умолчанию; v26 при наличии вопроса",
        "hashes": {
            "ranker_weights.json": sha256("spanver/ranker_weights.json"),
            "ranker_weights_v26.zlib": sha256("spanver/ranker_weights_v26.zlib"),
            "share_calibration.json": sha256("spanver/share_calibration.json"),
            "gold_v3.jsonl": sha256("artifacts/gold_v3.jsonl"),
            "gold1200_v3.jsonl": sha256("artifacts/gold1200_v3.jsonl"),
            "gold.jsonl": sha256("artifacts/gold.jsonl"),
        },
        "sets": {},
    }

    for name, (path, splits, role) in SETS.items():
        rows = read(path, splits)
        entry = {"role": role, "path": path, "splits": list(splits), "question": {}}
        for use_question in (False, True):
            key = "with_question" if use_question else "none"
            entry["question"][key] = measure(rows, use_question)
        payload["sets"][name] = entry

    payload["seconds"] = round(time.perf_counter() - started, 1)
    target = ROOT / args.out
    target.write_text(json.dumps(payload, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

    lines = [
        "# Замер поставочной версии (v32)",
        "",
        f"Сгенерировано: {payload['generated_utc']}, Python {payload['python']}.",
        "Вопрос пары — недоговорное поле; договорной строкой считается `none`.",
        "",
        "| набор | вопрос | n | Span P | Span R | Span F1 | Token F1 | Pair F1 | FPR |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for name, entry in payload["sets"].items():
        for key, result in entry["question"].items():
            lines.append(
                f"| {name} | {key} | {result['n_pairs']} | {result['span']['precision']} | "
                f"{result['span']['recall']} | **{result['span']['f1']}** | {result['token']['f1']} | "
                f"{result['pair']['f1']} | {result['fpr']} |"
            )
    lines += ["", f"Время замера: {payload['seconds']} с.", ""]
    (ROOT / args.markdown).write_text("\n".join(lines), encoding="utf-8")

    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
