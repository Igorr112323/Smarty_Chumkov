"""Снимок метрик для проверки паритета между версиями кода.

Считает Span/Token/Pair F1 и FPR на трёх фиксированных наборах при
фиксированном ответе модели (`verify` без вопроса). Результат пишется в JSON,
чтобы две ревизии можно было сравнить побайтово:

    PYTHONPATH=/tmp/base python tools/metrics_snapshot.py /tmp/base.json
    python tools/metrics_snapshot.py artifacts/metrics_snapshot.json

Скрипт намеренно не читает `test`/holdout для настройки — только измеряет.
"""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from spanver.evaluate import metrics  # noqa: E402
from spanver.module import verify  # noqa: E402

SETS = {
    "val150": ("artifacts/gold_v3.jsonl", ("val",)),
    "test301": ("artifacts/gold.jsonl", ("test",)),
    "contract_holdout351": ("artifacts/gold1200_v3.jsonl", ("test", "extra")),
}


def measure(path, splits):
    rows = [json.loads(line) for line in (ROOT / path).read_text(encoding="utf-8").splitlines() if line.strip()]
    rows = [row for row in rows if row.get("split") in splits]
    result = metrics(rows, lambda row: verify(row["model_output"], row["document_text"])["spans"])
    return {
        "n_pairs": len(rows),
        "span_f1": round(result["span_level"]["f1"], 6),
        "token_f1": round(result["token_level"]["f1"], 6),
        "pair_f1": round(result["pair_level"]["f1"], 6),
        "fpr": round(result["fpr"], 6),
    }


def main():
    target = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "artifacts" / "metrics_snapshot.json"
    payload = {name: measure(path, splits) for name, (path, splits) in SETS.items()}
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(payload, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    for name, values in payload.items():
        print(name, values)


if __name__ == "__main__":
    main()
