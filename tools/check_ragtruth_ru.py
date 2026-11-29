"""Независимый аудит русского RAGTruth: проверка координат, качества перевода и разметки.

Считает то же, что `verify` в конвейере, но отдельным кодом и с более широкой статистикой:
распределение границ спанов, доли по методам выравнивания, доля латиницы (непереведённые куски),
отношения длин, покрытие документов, дубликаты, распределение типов разметки.

Вход: `artifacts/ragtruth_ru/data_ru.jsonl` и `original_en.jsonl`.
Выход: `artifacts/ragtruth_ru/audit.json` (+ печать сводки).
"""
import argparse
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "artifacts/ragtruth_ru"
WORD_RE = re.compile(r"[0-9A-Za-zА-Яа-яЁё]+")
LATIN_RE = re.compile(r"[A-Za-z]{3,}")
NUM_RE = re.compile(r"\d+(?:[\s\u00a0.,]\d{3})*(?:[.,]\d+)?")
LABEL_TYPES = ("Evident Conflict", "Evident Baseless Info", "Subtle Baseless Info", "Subtle Conflict")


def read_jsonl(path):
    with open(path, encoding="utf-8") as handle:
        return [json.loads(line) for line in handle if line.strip()]


def cyrillic_share(text):
    letters = [char for char in text if char.isalpha()]
    if not letters:
        return 0.0
    return sum(1 for char in letters if "а" <= char.lower() <= "я" or char.lower() == "ё") / len(letters)


def numbers(text):
    """Числа в каноническом виде: 2.1 == 2,1 (десятичная запятая), 30,000 == 30 000 == 30000."""
    found = set()
    for value in NUM_RE.findall(text or ""):
        digits = re.sub(r"\D", "", value)
        if digits:
            found.add(digits.lstrip("0") or "0")
    return found


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", default=str(OUT / "data_ru.jsonl"))
    parser.add_argument("--original", default=str(OUT / "original_en.jsonl"))
    parser.add_argument("--out", default=str(OUT / "audit.json"))
    args = parser.parse_args(argv)

    rows = read_jsonl(Path(args.data))
    english = {row["pair_id"]: row for row in read_jsonl(Path(args.original))}

    spans_total = spans_verified = 0
    problems = {"borrow_bounds": 0, "text_mismatch": 0, "empty_text": 0, "unknown_label": 0,
                "start_after_end": 0}
    info = {"span_covers_whole_response": 0}
    methods = {}
    relaxed = 0
    by_type = {}
    verified_by_type = {}
    unverified_samples = []
    scores = {"lt_0.65": 0, "0.65-0.75": 0, "0.75-0.85": 0, "0.85-0.95": 0, "ge_0.95": 0}
    doc_ratios, resp_ratios = [], []
    latin_share = []
    number_recall = []
    docs = set()
    dup = 0
    seen = set()
    for row in rows:
        if row["pair_id"] in seen:
            dup += 1
        seen.add(row["pair_id"])
        docs.add(row["source_id"])
        text = row.get("model_output") or ""
        original = english.get(row["pair_id"]) or {}
        if original.get("model_output"):
            resp_ratios.append(len(text) / max(len(original["model_output"]), 1))
            en_numbers, ru_numbers = numbers(original["model_output"]), numbers(text)
            if en_numbers:
                number_recall.append(len(en_numbers & ru_numbers) / len(en_numbers))
        if original.get("document_text"):
            doc_ratios.append(len(row.get("document_text") or "") / max(len(original["document_text"]), 1))
        latin = LATIN_RE.findall(text)
        latin_share.append(len(latin) / max(len(WORD_RE.findall(text)), 1))
        for span in row.get("spans") or []:
            spans_total += 1
            label_type = span.get("label_type")
            by_type[label_type] = by_type.get(label_type, 0) + 1
            if label_type not in LABEL_TYPES:
                problems["unknown_label"] += 1
            if not span.get("verified"):
                if len(unverified_samples) < 20:
                    unverified_samples.append({"pair_id": row["pair_id"], "label_type": label_type,
                                               "text_en": (span.get("text_en") or "")[:160],
                                               "hint_ru": (span.get("text_hint_ru") or "")[:160]})
                continue
            spans_verified += 1
            verified_by_type[label_type] = verified_by_type.get(label_type, 0) + 1
            methods[span.get("method")] = methods.get(span.get("method"), 0) + 1
            if span.get("relaxed"):
                relaxed += 1
            score = float(span.get("score") or 0.0)
            if score < 0.65:
                scores["lt_0.65"] += 1
            elif score < 0.75:
                scores["0.65-0.75"] += 1
            elif score < 0.85:
                scores["0.75-0.85"] += 1
            elif score < 0.95:
                scores["0.85-0.95"] += 1
            else:
                scores["ge_0.95"] += 1
            start, end = span.get("start"), span.get("end")
            if start is None or end is None:
                problems["text_mismatch"] += 1
                continue
            if start > end:
                problems["start_after_end"] += 1
            if not (0 <= start <= end < len(text)):
                problems["borrow_bounds"] += 1
                continue
            if not span.get("text"):
                problems["empty_text"] += 1
            elif text[start:end + 1] != span["text"]:
                problems["text_mismatch"] += 1
            if start == 0 and end >= len(text) - 1:
                # не ошибка: в RAGTruth есть ответы, галлюцинация в которых — весь ответ целиком
                info["span_covers_whole_response"] += 1

    def stat(values):
        values = sorted(values)
        if not values:
            return None
        return {"median": round(values[len(values) // 2], 4), "min": round(values[0], 4),
                "max": round(values[-1], 4), "samples": len(values)}

    report = {
        "pairs": len(rows),
        "documents": len(docs),
        "duplicate_pairs": dup,
        "pairs_with_spans": sum(1 for row in rows if row.get("spans")),
        "spans_total": spans_total,
        "spans_verified": spans_verified,
        "spans_unverified": spans_total - spans_verified,
        "span_match_rate": round(spans_verified / spans_total, 4) if spans_total else 0.0,
        "verified_relaxed_fuzzy": relaxed,
        "methods": methods,
        "score_buckets": scores,
        "by_label_type": by_type,
        "verified_by_label_type": verified_by_type,
        "problems": problems,
        "info": info,
        "document_length_ratio": stat(doc_ratios),
        "response_length_ratio": stat(resp_ratios),
        "numbers_preserved": stat(number_recall),
        "responses_lost_half_numbers": sum(1 for value in number_recall if value < 0.5),
        "latin_share": stat(latin_share),
        "cyrillic_share": stat([cyrillic_share(row.get("model_output") or "") for row in rows]),
        "unverified_samples": unverified_samples,
        "ok": all(value == 0 for value in problems.values()) and dup == 0,
    }
    Path(args.out).write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({key: report[key] for key in ("pairs", "documents", "spans_total", "spans_verified",
                                                   "span_match_rate", "span_match_rate", "methods",
                                                   "score_buckets", "problems", "ok")},
                     ensure_ascii=False, indent=2))
    return report


if __name__ == "__main__":
    main()
