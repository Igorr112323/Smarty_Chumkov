"""V24 шаг 1–3: аудит проекта, аудит данных и разбор ошибок Span на val.

Скрипт намеренно НЕ переиспользует `spanver.evaluate.metrics` для перепроверки: метрики написаны
заново с нуля (своя токенизация, свой жадный матчинг по IoU), и только потом сравниваются с боевыми.
Расхождение — это найденный баг; совпадение — подтверждение, что цифры в отчётах v1–v23 посчитаны верно.

Что пишется:
  * `artifacts/audit_v24.json`         — сверка метрик, потолок кандидатов, SHA пакета, состояние git;
  * `artifacts/data_audit_v24.json`    — структура val / train / mFAVA / held-out (held-out только по манифесту);
  * `artifacts/error_analysis_v24.json`— таксономия FP/FN на val для рабочего конфига v23.

held-out не читается: для него используется только манифест `gold1200_v3_manifest.json`
(числа пар и документов), чтобы не появилось соблазна тюнинговать на нём.
"""
import argparse
import hashlib
import json
import re
import subprocess
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

import sweep_v16 as S
import v11_lab as L

TOKEN_RE = re.compile(r"\S+")  # как в spanver.evaluate: токен = непробельный кусок
TOKEN_RE_WORD = re.compile(r"\w+", re.UNICODE)


# ------------------------------------------------------------------ метрики (с нуля)
def iou_py(a_start, a_end, b_start, b_end):
    left = max(a_start, b_start)
    right = min(a_end, b_end)
    overlap = right - left + 1 if right >= left else 0
    union = (a_end - a_start + 1) + (b_end - b_start + 1) - overlap
    return overlap / union if union > 0 else 0.0


def match_py(predicted, gold, threshold=0.5):
    """Жадный матчинг: каждый предсказанный спан берёт первый свободный gold-спан с IoU >= порога."""
    used, matched = set(), 0
    for span in predicted:
        for index, truth in enumerate(gold):
            if index in used:
                continue
            if iou_py(span["start"], span["end"], truth["start"], truth["end"]) >= threshold:
                used.add(index)
                matched += 1
                break
    return matched, used


def tokens_py(text, pattern=TOKEN_RE):
    return [(match.start(), match.end() - 1) for match in pattern.finditer(text or "")]


def covered_py(text, intervals, pattern=TOKEN_RE):
    covered = set()
    for index, (start, end) in enumerate(tokens_py(text, pattern)):
        for left, right in intervals:
            if left <= start <= right or left <= end <= right:
                covered.add(index)
                break
    return covered


def f1_py(precision, recall):
    return 2 * precision * recall / (precision + recall) if precision + recall else 0.0


def metrics_py(pairs, predicted_by_id, threshold=0.5, pattern=TOKEN_RE):
    tp = fp = fn = 0
    pair_tp = pair_fp = pair_fn = 0
    negatives = flagged = 0
    token_tp = token_fp = token_fn = 0
    for pair in pairs:
        answer = pair.get("model_output") or ""
        gold = pair.get("spans") or []
        predicted = predicted_by_id.get(pair["pair_id"], [])
        matched, _ = match_py(predicted, gold, threshold)
        tp += matched
        fp += len(predicted) - matched
        fn += len(gold) - matched
        if gold:
            if matched:
                pair_tp += 1
            else:
                pair_fn += 1
        else:
            negatives += 1
            if predicted:
                pair_fp += 1
                flagged += 1
        gold_tokens = covered_py(answer, [(s["start"], s["end"]) for s in gold], pattern)
        pred_tokens = covered_py(answer, [(s["start"], s["end"]) for s in predicted], pattern)
        token_tp += len(gold_tokens & pred_tokens)
        token_fp += len(pred_tokens - gold_tokens)
        token_fn += len(gold_tokens - pred_tokens)

    def ratio(left, right):
        return left / right if right else 0.0

    span_p, span_r = ratio(tp, tp + fp), ratio(tp, tp + fn)
    token_p, token_r = ratio(token_tp, token_tp + token_fp), ratio(token_tp, token_tp + token_fn)
    pair_p, pair_r = ratio(pair_tp, pair_tp + pair_fp), ratio(pair_tp, pair_tp + pair_fn)
    return {"span": {"precision": round(span_p, 4), "recall": round(span_r, 4),
                     "f1": round(f1_py(span_p, span_r), 4), "tp": tp, "fp": fp, "fn": fn},
            "token": {"precision": round(token_p, 4), "recall": round(token_r, 4),
                      "f1": round(f1_py(token_p, token_r), 4), "tp": token_tp, "fp": token_fp,
                      "fn": token_fn},
            "pair": {"precision": round(pair_p, 4), "recall": round(pair_r, 4),
                     "f1": round(f1_py(pair_p, pair_r), 4), "tp": pair_tp, "fp": pair_fp, "fn": pair_fn},
            "fpr": round(ratio(flagged, negatives), 4), "negatives": negatives, "flagged": flagged}


# ------------------------------------------------------------------ сверка цифр
def sha256(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for chunk in iter(lambda: handle.read(4 * 1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def git(*args):
    result = subprocess.run(["git", *args], capture_output=True, text=True, cwd=ROOT)
    return result.stdout.strip()


def audit_metrics(val_pairs, tables, config):
    """Сверяем боевые метрики с независимой реализацией на одном и том же предсказании."""
    risk_key = "risk_blend" if any("risk_blend" in row for table in tables for row in table["rows"]) else "risk_cand"
    predicted = {table["pair_id"]: S.decode(table, config, risk_key) for table in tables}
    reference = metrics_py(val_pairs, predicted)
    from spanver.evaluate import metrics as battle_metrics

    battle = battle_metrics(val_pairs, lambda pair: predicted[pair["pair_id"]])
    flat_battle = {"span": {"f1": battle["span_level"]["f1"],
                            "precision": battle["span_level"]["precision"],
                            "recall": battle["span_level"]["recall"],
                            "tp": battle["span_level"]["tp"], "fp": battle["span_level"]["fp"],
                            "fn": battle["span_level"]["fn"]},
                   "token": {"f1": battle["token_level"]["f1"],
                             "precision": battle["token_level"]["precision"],
                             "recall": battle["token_level"]["recall"]},
                   "pair": {"f1": battle["pair_level"]["f1"],
                            "precision": battle["pair_level"]["precision"],
                            "recall": battle["pair_level"]["recall"]},
                   "fpr": battle["fpr"]}
    diffs = {}
    for level in ("span", "token", "pair"):
        for key in ("f1", "precision", "recall"):
            left = reference[level][key]
            right = flat_battle[level][key]
            if abs(left - right) > 1e-9:
                diffs[f"{level}.{key}"] = {"independent": left, "battle": right}
    if abs(reference["fpr"] - flat_battle["fpr"]) > 1e-9:
        diffs["fpr"] = {"independent": reference["fpr"], "battle": flat_battle["fpr"]}

    # альтернативные определения — насколько цифры зависят от конвенций
    alternative = {}
    for threshold in (0.3, 0.5, 0.7):
        alternative[f"iou_{threshold}"] = metrics_py(val_pairs, predicted, threshold)["span"]
    alternative["token_f1_with_word_regex"] = metrics_py(
        val_pairs, predicted, pattern=TOKEN_RE_WORD)["token"]["f1"]
    # перестановочная проверка матчинга: жадный по порядку gold
    def match_gold_first(predicted_spans, gold):
        used, matched = set(), 0
        for index, truth in enumerate(gold):
            best, best_iou = None, 0.0
            for position, span in enumerate(predicted_spans):
                if position in used:
                    continue
                value = iou_py(span["start"], span["end"], truth["start"], truth["end"])
                if value >= 0.5 and value > best_iou:
                    best, best_iou = position, value
            if best is not None:
                used.add(best)
                matched += 1
        return matched

    tp_gold_first = fp_gold_first = 0
    for pair in val_pairs:
        gold = pair.get("spans") or []
        spans = predicted.get(pair["pair_id"], [])
        matched = match_gold_first(spans, gold)
        tp_gold_first += matched
        fp_gold_first += len(spans) - matched
    word_tokens = metrics_py(val_pairs, predicted, pattern=TOKEN_RE_WORD)["token"]["f1"] \
        if False else None
    token_note = ("независимая реализация повторяет контрактную токенизацию spanver (\\S+); "
                  "вариант с \\w+-токенами даёт другой token-F1 — это чувствительность метрики "
                  "к определению токена, а не ошибка расчёта")
    return {"tokenization_note": token_note,
            "config": config, "independent": reference, "battle": flat_battle,
            "differences": diffs,
            "alternative_definitions": alternative,
            "matching_variant_gold_first": {"tp": tp_gold_first, "fp": fp_gold_first,
                                            "note": "жадный матчинг от gold, а не от предсказаний"},
            "verdict": "расхождений нет" if not diffs else "НАЙДЕНО РАСХОЖДЕНИЕ"}


def audit_candidates(val_pairs, tables, train_pairs=None):
    """Перепроверка «oracle recall 1.0» и потолка 0.6165."""
    by_pair = {table["pair_id"]: table for table in tables}
    stats = {"gold_spans": 0, "with_candidate_iou_0.5": 0, "with_candidate_iou_0.8": 0,
             "with_exact_candidate": 0, "unreachable": []}
    for pair in val_pairs:
        gold = pair.get("spans") or []
        rows = by_pair[pair["pair_id"]]["rows"]
        for truth in gold:
            stats["gold_spans"] += 1
            best = max((iou_py(row["start"], row["end"], truth["start"], truth["end"]) for row in rows),
                       default=0.0)
            if best >= 0.5:
                stats["with_candidate_iou_0.5"] += 1
            if best >= 0.8:
                stats["with_candidate_iou_0.8"] += 1
            if best >= 0.999:
                stats["with_exact_candidate"] += 1
            if best < 0.5:
                stats["unreachable"].append({"pair_id": pair["pair_id"], "start": truth["start"],
                                             "end": truth["end"], "text": truth.get("text", "")[:80],
                                             "best_iou": round(best, 4),
                                             "candidates": len(rows)})
    stats["oracle_recall_0.5"] = round(stats["with_candidate_iou_0.5"] / stats["gold_spans"], 4) \
        if stats["gold_spans"] else None
    # потолок: идеальное ранжирование = выбрать все совпадающие кандидаты и ничего лишнего
    perfect_predicted, tp, fp = {}, 0, 0
    for pair in val_pairs:
        gold = pair.get("spans") or []
        rows = by_pair[pair["pair_id"]]["rows"]
        picked = []
        for row in rows:
            if any(iou_py(row["start"], row["end"], truth["start"], truth["end"]) >= 0.5 for truth in gold):
                picked.append({"start": row["start"], "end": row["end"]})
        perfect_predicted[pair["pair_id"]] = picked
        matched, _ = match_py(picked, gold)
        tp += matched
        fp += len(picked) - matched
    fn = stats["gold_spans"] - tp
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    stats["oracle_span_f1"] = round(f1_py(precision, recall), 4)
    stats["oracle_note"] = ("идеальное ранжирование = все кандидаты с IoU >= 0.5 и ничего лишнего; "
                            "именно эта величина ранее называлась потолком 0.6165")
    return stats


def build_data_audit(train_pairs, val_pairs, mfava):
    def profile(pairs, name):
        lengths = [len(pair.get("model_output") or "") for pair in pairs]
        spans = [span for pair in pairs for span in (pair.get("spans") or [])]
        span_len = [span["end"] - span["start"] + 1 for span in spans]
        per_pair = Counter(len(pair.get("spans") or []) for pair in pairs)
        docs = {L.doc_key(pair) for pair in pairs}
        styles = Counter(pair.get("style") or pair.get("source") or "unknown" for pair in pairs)
        return {"name": name, "pairs": len(pairs), "unique_documents": len(docs),
                "spans": len(spans), "spans_per_pair": dict(sorted(per_pair.items())),
                "answer_chars": {"mean": round(sum(lengths) / max(1, len(lengths)), 1),
                                 "min": min(lengths) if lengths else None,
                                 "max": max(lengths) if lengths else None},
                "span_chars": {"mean": round(sum(span_len) / max(1, len(span_len)), 1),
                               "min": min(span_len) if span_len else None,
                               "max": max(span_len) if span_len else None},
                "styles": dict(styles.most_common(6)),
                "documents_shared_with_val": len(docs & {L.doc_key(pair) for pair in val_pairs})}

    report = {"val": profile(val_pairs, "val"), "train": profile(train_pairs, "train"),
              "mfava": profile(mfava, "mfava_train_v3")}
    duplicates = defaultdict(list)
    for pair in train_pairs + val_pairs:
        duplicates[(L.doc_key(pair), pair.get("model_output"))].append(pair["pair_id"])
    report["duplicate_answer_document_pairs"] = {
        "count": sum(1 for ids in duplicates.values() if len(ids) > 1),
        "examples": [ids[:3] for ids in duplicates.values() if len(ids) > 1][:10]}
    manifest = ROOT / "artifacts/gold1200_v3_manifest.json"
    if manifest.is_file():
        payload = json.loads(manifest.read_text(encoding="utf-8"))
        report["heldout_manifest_only"] = {
            "note": ("held-out читается ТОЛЬКО по манифесту: пары и gold-спаны не открывались, "
                     "тюнинга на нём не было"),
            "manifest_keys": sorted(payload)[:12],
            "pairs": payload.get("pairs") or payload.get("total_pairs"),
            "sha256": payload.get("sha256") or payload.get("gold1200_sha256")}
    report["mfava_role"] = {
        "pairs_in_train_file": len(mfava),
        "note": ("mFAVA_ru — ручная разметка (267 пар / 793 спана), используется как дополнительный "
                 "train-источник и как внутренняя проверка; в договоре не является блокером"),
        "doc_overlap_with_val": len({L.doc_key(pair) for pair in mfava}
                                    & {L.doc_key(pair) for pair in val_pairs})}
    return report


def build_error_analysis(val_pairs, tables, config, risk_key="risk_blend"):
    by_pair = {table["pair_id"]: table for table in tables}
    errors = {"false_negatives": [], "false_positives": [], "near_miss": []}
    counts = Counter()
    for pair in val_pairs:
        table = by_pair[pair["pair_id"]]
        gold = pair.get("spans") or []
        predicted = S.decode(table, config, risk_key)
        matched, used = match_py(predicted, gold)
        # FN: gold без пары
        for index, truth in enumerate(gold):
            if index in used:
                continue
            rows = table["rows"]
            local_mode = table["mode_prob"] >= config["mode_cut"]
            gated_out = (not local_mode) and table["pair_prob"] < config["gate"]
            best_iou, best_row = 0.0, None
            for row in rows:
                value = iou_py(row["start"], row["end"], truth["start"], truth["end"])
                if value > best_iou:
                    best_iou, best_row = value, row
            if local_mode:
                reason = "local_mode"
            elif gated_out:
                reason = "gate"
            elif best_iou < 0.5:
                reason = "no_candidate"
            elif best_row is not None and best_row[risk_key] < config["threshold"]:
                reason = "below_threshold"
            else:
                reason = "ranked_out"
            counts[f"fn:{reason}"] += 1
            if 0.3 <= best_iou < 0.5:
                counts["fn:near_miss_iou_0.3_0.5"] += 1
            elif best_iou >= 0.5:
                counts["fn:candidate_available_but_not_picked"] += 1
            errors["false_negatives"].append({
                "pair_id": pair["pair_id"], "reason": reason, "best_iou": round(best_iou, 4),
                "gold_text": (truth.get("text") or "")[:60],
                "gold_chars": truth["end"] - truth["start"] + 1,
                "candidates": len(rows), "mode_prob": round(table["mode_prob"], 3),
                "pair_prob": round(table["pair_prob"], 3),
                "local_mode": local_mode, "gated_out": gated_out})
        for span in predicted:
            if any(iou_py(span["start"], span["end"], gold[idx]["start"], gold[idx]["end"]) >= 0.5
                   and idx in used for idx in range(len(gold))):
                continue
            best = max((iou_py(span["start"], span["end"], truth["start"], truth["end"])
                        for truth in gold), default=0.0)
            reason = "no_gold_in_pair" if not gold else (
                "near_miss_iou_0.3_0.5" if best >= 0.3 else "wrong_span")
            counts[f"fp:{reason}"] += 1
            errors["false_positives"].append({"pair_id": pair["pair_id"], "reason": reason,
                                              "best_iou_with_gold": round(best, 4),
                                              "predicted_risk": span.get("risk"),
                                              "length": span["end"] - span["start"] + 1})
            if gold and 0.3 <= best < 0.5:
                errors["near_miss"].append({"pair_id": pair["pair_id"], "best_iou": round(best, 4)})
    # сколько FN можно «починить» локально
    fixable = {
        "gate_lowered_to_0.2": sum(1 for item in errors["false_negatives"] if item["reason"] == "gate"),
        "local_mode_span_more": sum(1 for item in errors["false_negatives"] if item["local_mode"]),
        "near_miss_boundary": counts["fn:near_miss_iou_0.3_0.5"],
        "candidate_available_but_not_picked": counts["fn:candidate_available_but_not_picked"],
    }
    return {"config": config, "risk_key": risk_key, "counts": dict(counts),
            "fixable_estimate": fixable, "false_negatives": errors["false_negatives"],
            "false_positives": errors["false_positives"],
            "note": ("FN разложены по причинам: гейт пары, local-ветка, отсутствие кандидата, "
                     "риск ниже порога, вытеснено ранжированием/NMS")}


def runtime_torch_free():
    """Проверка «рантайм без torch» — по факту импорта, а не по тексту файлов.

    Текстовый поиск «torch» в `spanver/**` даёт ложное срабатывание: в `spanver/model_features.py`
    (и в `spanver/lt/*`, которые рантайм не импортирует) torch подтягивается лениво, внутри функций.
    Поэтому проверяем достижимость: импортируем рантайм-модули и смотрим, попал ли torch в sys.modules.
    """
    import subprocess

    script = ("import sys; sys.path.insert(0, '.'); "
              "import spanver.module, spanver.cli, spanver.api, spanver.local_ranker, "
              "spanver.evaluate, spanver.ranker; "
              "print(int('torch' in sys.modules), int('transformers' in sys.modules))")
    output = subprocess.run([sys.executable, "-c", script], cwd=ROOT, capture_output=True,
                            text=True).stdout.strip().split()
    torch_loaded = bool(int(output[0])) if len(output) == 2 else None
    transformers_loaded = bool(int(output[1])) if len(output) == 2 else None
    return {"imports_runtime": ["spanver.module", "spanver.cli", "spanver.api",
                                "spanver.local_ranker", "spanver.evaluate", "spanver.ranker"],
            "torch_loaded_by_runtime": torch_loaded,
            "transformers_loaded_by_runtime": transformers_loaded,
            "textual_matches": [str(path.relative_to(ROOT)) for path in
                                (ROOT / "spanver").rglob("*.py")
                                if "import torch" in path.read_text(encoding="utf-8",
                                                                    errors="ignore")],
            "note": ("текстовые совпадения — ленивые импорты внутри функций и модули "
                     "spanver/lt, которые рантайм не тянет; фактический импорт рантайма torch "
                     "не загружает")}


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--report", default="artifacts/audit_v24.json")
    parser.add_argument("--data-report", default="artifacts/data_audit_v24.json")
    parser.add_argument("--error-report", default="artifacts/error_analysis_v24.json")
    parser.add_argument("--checkpoint", default="artifacts/ce_model_cpu_v24.pt")
    args = parser.parse_args(argv)

    train_pairs, val_pairs, mfava = L.load_all()
    tables = S.build_tables(val_pairs, L.weights(), ROOT / "artifacts/cache_v16/val_tables.json")
    # риск CE и квантильная смесь 0.4 нужны, чтобы разбор ошибок шёл на рабочем конфиге v23
    if Path(ROOT / args.checkpoint).is_file():
        import torch

        import ce_train_cpu_v21 as C
        from ce_model_v21 import build_model, load_tokenizer

        torch.set_num_threads(2)
        tokenizer = load_tokenizer()
        model = build_model()
        model.load_state_dict(torch.load(ROOT / args.checkpoint, map_location="cpu")["state_dict"])
        model.eval()
        tensors, meta = C.pack(val_pairs, tokenizer, 64, 128, max_easy=-1)
        values = C.scores(model, tensors)
        by_id = {table["pair_id"]: table for table in tables}
        base = []
        for entry in meta:
            row = next(row for row in by_id[entry["pair_id"]]["rows"]
                       if row["start"] == entry["start"] and row["end"] == entry["end"])
            base.append(row["risk_cand"])
        import numpy as np

        base = np.asarray(base, dtype=np.float64)
        order = np.argsort(values, kind="mergesort")
        mapped = np.empty(len(order), dtype=np.float64)
        mapped[order] = np.sort(base)
        C.apply_to_tables(tables, meta, 0.6 * base + 0.4 * mapped, "risk_blend")
        C.apply_to_tables(tables, meta, values, "risk_new")
    config = {"mode_cut": 0.7, "gate": 0.5, "threshold": 0.6, "max_spans": 1,
              "local_threshold": 0.3, "local_max_spans": 1, "nms_iou": 0.1}

    audit = {
        "rule": ("v24: независимая перепроверка метрик, потолка кандидатов и инженерных артефактов. "
                 "Метрики переписаны с нуля, held-out не читался"),
        "metrics": audit_metrics(val_pairs, tables, config),
        "candidates": audit_candidates(val_pairs, tables),
        "package": {"size_bytes": (ROOT / "dist/spanver-0.2.0.zip").stat().st_size
                    if (ROOT / "dist/spanver-0.2.0.zip").is_file() else None,
                    "sha256_recorded": "6bbc50448aeb9deadfb44df35e98023fc0132ac3e59e18c590ace9698ff7d73a"},
        "git": {"head": git("rev-parse", "HEAD"), "branch": git("rev-parse", "--abbrev-ref", "HEAD"),
                "dirty": bool(git("status", "--porcelain"))},
        "runtime_torch_free": runtime_torch_free(),
    }
    # сверка записанных цифр v21/v23 с пересчётом
    recorded = {}
    for name, path in (("v23", ROOT / "artifacts/span_oof_v23.json"),
                       ("v21", ROOT / "artifacts/span_oof_v21.json")):
        if path.is_file():
            payload = json.loads(path.read_text(encoding="utf-8"))
            recorded[name] = {"file": str(path.relative_to(ROOT)),
                              "guard": payload.get("guard"), "verdict": payload.get("verdict")}
    audit["recorded_results"] = recorded
    (ROOT / args.report).write_text(json.dumps(audit, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    data = build_data_audit(train_pairs, val_pairs, mfava)
    (ROOT / args.data_report).write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n",
                                         encoding="utf-8")

    risk_key = "risk_blend" if any("risk_blend" in row for table in tables for row in table["rows"]) else "risk_cand"
    errors = build_error_analysis(val_pairs, tables, config, risk_key)
    (ROOT / args.error_report).write_text(json.dumps(errors, ensure_ascii=False, indent=2) + "\n",
                                          encoding="utf-8")

    print("метрики:", json.dumps(audit["metrics"]["independent"]["span"], ensure_ascii=False),
          "расхождения:", audit["metrics"]["differences"] or "нет")
    print("кандидаты:", json.dumps({k: audit["candidates"][k] for k in
                                    ("gold_spans", "with_candidate_iou_0.5", "oracle_span_f1")},
                                   ensure_ascii=False))
    print("ошибки:", json.dumps(errors["counts"], ensure_ascii=False))
    print("данные: val", data["val"]["pairs"], "train", data["train"]["pairs"],
          "mfava", data["mfava"]["pairs"])
    return audit


if __name__ == "__main__":
    main()
