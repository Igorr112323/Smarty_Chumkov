"""Пороговый гейт качества на зафиксированном наборе.

Зачем отдельный скрипт
----------------------
Раньше в CI считались только sha256 данных и размер пакета: прогон был зелёным
при Span F1 = 0.26 на test. Здесь качество становится настоящим гейтом.

Что делает
----------
1. Берёт набор и сплит, указанные явно (по умолчанию — договорная отложенная
   часть `gold1200_v3` = split `test` + `extra`, 351 пара).
2. Считает Span/Token/Pair P/R/F1 и FPR поставочным кодом (`spanver.module.verify`).
3. Пишет отчёт с commit hash, sha256 данных и весов, версией Python и хешем
   самого кода метрик.
4. Возвращает 0 только если пороги выполнены; иначе 1 — шаг CI падает.

Важно: скрипт ничего не подбирает. Пороги и конфигурация фиксированы в коде.

Уровни и пороги задаются явно, потому что договор формулирует критерий
неоднозначно (см. audit-отчёты): по умолчанию гейт строгий — требуется
Span F1 >= 0.50 (именно так реализован `contract_pass` в репозитории),
опционально можно требовать все три уровня через `--levels`.
"""

import argparse
import hashlib
import json
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

DEFAULT_DATA = "artifacts/gold1200_v3.jsonl"
DEFAULT_SPLITS = ("test", "extra")
F1_TARGET = 0.50
FPR_LIMIT = 0.40


def sha256(path):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def commit():
    try:
        return subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=str(ROOT), text=True
        ).strip()
    except Exception:
        return None


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", default=DEFAULT_DATA)
    parser.add_argument("--splits", nargs="+", default=list(DEFAULT_SPLITS))
    parser.add_argument("--out", default="artifacts/quality_gate.json")
    parser.add_argument("--markdown", default=None)
    parser.add_argument("--question", action="store_true",
                        help="передавать question из пары (не договорный вход, только для сверки)")
    parser.add_argument("--f1", type=float, default=F1_TARGET)
    parser.add_argument("--fpr", type=float, default=FPR_LIMIT)
    parser.add_argument("--levels", nargs="+", default=["span"],
                        choices=("span", "token", "pair"),
                        help="какие уровни обязаны пройти порог F1")
    parser.add_argument("--allow-fail", action="store_true",
                        help="не возвращать код 1 при непройденном гейте (для отчётов)")
    args = parser.parse_args(argv)

    from spanver.evaluate import metrics
    from spanver.module import verify

    data = Path(args.data)
    rows = [json.loads(line) for line in data.read_text(encoding="utf-8").splitlines() if line.strip()]
    pairs = [row for row in rows if row.get("split") in set(args.splits)]
    if not pairs:
        raise SystemExit(f"нет пар для сплитов {args.splits} в {data}")

    def predict(pair):
        return verify(
            pair.get("model_output") or "",
            pair.get("document_text") or "",
            question=(pair.get("query_text") if args.question else None),
        )["spans"]

    started = time.perf_counter()
    result = metrics(pairs, predict)
    elapsed = round(time.perf_counter() - started, 2)

    values = {
        "span": result["span_level"]["f1"],
        "token": result["token_level"]["f1"],
        "pair": result["pair_level"]["f1"],
    }
    checks = {f"{level}_f1_ge_{args.f1}": values[level] >= args.f1 for level in args.levels}
    checks[f"fpr_le_{args.fpr}"] = result["fpr"] <= args.fpr
    passed = all(checks.values())

    report = {
        "commit": commit(),
        "generated_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "data": str(data),
        "data_sha256": sha256(data),
        "splits": list(args.splits),
        "pairs": result["n_pairs"],
        "pairs_with_gold": result["n_pairs_with_spans"],
        "pairs_without_gold": result["n_neg_pairs"],
        "question_passed_to_model": bool(args.question),
        "product_config": {
            "backend": "lexical (stdlib), v26 question-aware weights при наличии вопроса",
            "weights_sha256": sha256(ROOT / "spanver" / "ranker_weights_v26.zlib")
            if (ROOT / "spanver" / "ranker_weights_v26.zlib").is_file() else None,
            "gates_sha256": sha256(ROOT / "spanver" / "ranker_weights.json"),
        },
        "span_level": result["span_level"],
        "token_level": result["token_level"],
        "pair_level": result["pair_level"],
        "fpr": result["fpr"],
        "thresholds": {"f1": args.f1, "fpr": args.fpr, "levels": list(args.levels)},
        "checks": checks,
        "passed": passed,
        "seconds": elapsed,
        "python": sys.version.split()[0],
    }
    target = Path(args.out)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    markdown = _markdown(report)
    if args.markdown:
        Path(args.markdown).write_text(markdown, encoding="utf-8")
    print(markdown)
    if not passed and not args.allow_fail:
        print("::error::пороговый гейт качества не пройден", file=sys.stderr)
        return 1
    return 0


def _markdown(report):
    span, token, pair = report["span_level"], report["token_level"], report["pair_level"]
    lines = [
        "## Пороговый гейт качества",
        "",
        f"Commit `{report['commit']}`, данные `{report['data']}` "
        f"(sha256 `{report['data_sha256'][:16]}…`), сплиты {report['splits']}.",
        f"Пар: {report['pairs']} (с разметкой {report['pairs_with_gold']}, "
        f"без разметки {report['pairs_without_gold']}). Вопрос модели: "
        f"{report['question_passed_to_model']}.",
        "",
        "| уровень | precision | recall | F1 |",
        "|---|---|---|---|",
        f"| фрагменты | {span['precision']} | {span['recall']} | **{span['f1']}** |",
        f"| токены | {token['precision']} | {token['recall']} | **{token['f1']}** |",
        f"| ответы | {pair['precision']} | {pair['recall']} | **{pair['f1']}** |",
        "",
        f"FPR: **{report['fpr']}**. Пороги: F1 ≥ {report['thresholds']['f1']} "
        f"по уровням {report['thresholds']['levels']}, FPR ≤ {report['thresholds']['fpr']}.",
        "",
        f"**Гейт: {'ПРОЙДЕН' if report['passed'] else 'НЕ ПРОЙДЕН'}** "
        f"({', '.join(f'{k}={v}' for k, v in report['checks'].items())}).",
        "",
    ]
    return "\n".join(lines)


if __name__ == "__main__":
    raise SystemExit(main())
