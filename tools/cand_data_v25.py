"""V25 шаг 1: данные для candidate-level кросс-энкодера.

Что собирается: для каждого кандидата спана из пула `spanver.module.candidate_spans` (тот же пул,
что видит боевой декодер) — пара `(вопрос, кандидат, окно документа вокруг кандидата)` и метка.

Метки:
  * `pos`   — IoU >= 0.5 с любым gold-спаном пары (спорный фрагмент);
  * `hard`  — 0.3 <= IoU < 0.7, но не позитив (почти попал);
  * `easy`  — остальные (лексически похожие, но не тот фрагмент).

Армы (для ablation в `ce_train_v25.json`):
  * `real`            — 549 реальных train-пар RusHallu;
  * `v19`             — синтетика ru_clause_gen_v19 без 7 leak-пар (как в v21);
  * `synth`           — rushallu_synth_v11;
  * `val`             — 150 val-пар, ВСЕ кандидаты (нужно для честного декадера и OOF).

Экономия: для синтетических армов negatives урезаются до `--max-easy` на пару, для реального арма
сохраняются ВСЕ кандидаты (они же нужны как held-пул для OOF по документам).

Выход: `artifacts/cache_v25/cand_{arm}.npz` (тензоры) + `.jsonl` (метаданные) и
`artifacts/cand_data_v25.json` (статистика, doc_overlap, бюджеты длин).
"""
import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

import numpy as np

import v11_lab as L
from cand_model_v25 import load_tokenizer
from spanver.evaluate import iou
from spanver.module import candidate_spans

V19_HELDOUT_LEAK = {
    "ruclv19_000064", "ruclv19_000279", "ruclv19_000315", "ruclv19_000544",
    "ruclv19_000786", "ruclv19_000810", "ruclv19_001358",
}
SENT_SPLIT = ".!?\n"


def read_jsonl(path):
    rows = []
    with open(path, encoding="utf-8") as handle:
        for line in handle:
            if line.strip():
                rows.append(json.loads(line))
    return rows


def doc_key(pair):
    return hashlib.sha256((pair.get("document_text") or "").encode()).hexdigest()


def sentences(document):
    parts, current = [], ""
    for char in document or "":
        current += char
        if char in SENT_SPLIT:
            if current.strip():
                parts.append(current.strip())
            current = ""
    if current.strip():
        parts.append(current.strip())
    return parts or [document or ""]


def pick_window(sentence_list, candidate_text, tokens, tokenizer):
    """Окно документа: предложение с максимальным перекрытием слов с кандидатом (дешёвая эвристика)."""
    words = {word.strip(".,;:!?()«»\"'").lower() for word in candidate_text.split()}
    words = {word for word in words if len(word) > 3}
    best, best_score = None, -1.0
    for sentence in sentence_list:
        sentence_words = {word.strip(".,;:!?()«»\"'").lower() for word in sentence.split()}
        overlap = len(words & sentence_words) if words else 0
        score = overlap + 0.001 * min(len(sentence), 400)
        if score > best_score:
            best, best_score = sentence, score
    selected = best or (sentence_list[0] if sentence_list else "")
    ids = tokenizer(selected, add_special_tokens=False)["input_ids"][:tokens]
    return selected, ids


def build_pair(pair, arm, tokenizer, limits, max_easy, keep_all):
    question = (pair.get("query_text") or "").strip()
    answer = pair.get("model_output") or ""
    document = pair.get("document_text") or ""
    gold = pair.get("spans") or []
    sentence_list = sentences(document)
    q_ids = tokenizer(question, add_special_tokens=False)["input_ids"][: limits["question"]]
    records, tensors = [], []
    easy_count = 0
    for start, end, fragment in candidate_spans(answer):
        if not fragment.strip():
            continue
        score = max([iou(start, end, span["start"], span["end"]) for span in gold] or [0.0])
        if score >= 0.5:
            kind, label = "pos", 1
        elif 0.3 <= score < 0.7:
            kind, label = "hard", 0
        else:
            kind, label = "easy", 0
            easy_count += 1
        trainable = keep_all or kind != "easy" or easy_count <= max_easy
        window_text, w_ids = pick_window(sentence_list, fragment, limits["window"], tokenizer)
        c_ids = tokenizer(fragment, add_special_tokens=False)["input_ids"][: limits["candidate"]]
        if not c_ids:
            continue
        ids = ([tokenizer.cls_token_id] + q_ids + [tokenizer.sep_token_id] + c_ids
               + [tokenizer.sep_token_id] + w_ids + [tokenizer.sep_token_id])
        types = ([0] * (len(q_ids) + 2) + [1] * (len(c_ids) + 1)
                 + [0] * (len(w_ids) + 1))
        pad = limits["max_len"] - len(ids)
        ids = ids + [tokenizer.pad_token_id] * pad
        types = types + [0] * pad
        mask = [1] * (limits["max_len"] - pad) + [0] * pad
        tensors.append((ids, types, mask))
        records.append({"pair_id": pair["pair_id"], "doc_key": doc_key(pair), "arm": arm,
                        "start": int(start), "end": int(end), "iou": round(float(score), 4),
                        "kind": kind, "label": label, "trainable": int(trainable),
                        "question": question, "candidate": fragment,
                        "window": window_text[:400]})
    return records, tensors


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", default="artifacts/cand_data_v25.json")
    parser.add_argument("--cache", default="artifacts/cache_v25")
    parser.add_argument("--max-easy", type=int, default=3)
    parser.add_argument("--question-tokens", type=int, default=48)
    parser.add_argument("--candidate-tokens", type=int, default=80)
    parser.add_argument("--window-tokens", type=int, default=112)
    args = parser.parse_args(argv)

    limits = {"question": args.question_tokens, "candidate": args.candidate_tokens,
              "window": args.window_tokens,
              "max_len": args.question_tokens + args.candidate_tokens + args.window_tokens + 4}
    cache = ROOT / args.cache
    cache.mkdir(parents=True, exist_ok=True)
    tokenizer = load_tokenizer()

    train_pairs, val_pairs, _ = L.load_all()
    v19_all = read_jsonl(ROOT / "artifacts/ru_clause_gen_v19.jsonl")
    v19 = [pair for pair in v19_all if pair.get("pair_id") not in V19_HELDOUT_LEAK]
    synth = read_jsonl(ROOT / "artifacts/rushallu_synth_v11.jsonl")
    arms = {"real": (train_pairs, True), "v19": (v19, False), "synth": (synth, False),
            "val": (val_pairs, True)}

    report = {"rule": ("кандидаты — пул `candidate_spans` (тот же, что у боевого декодера); "
                       "позитив = IoU >= 0.5 с gold, hard = 0.3..0.7, easy = прочее; "
                       "для реального арма и val сохранены ВСЕ кандидаты, для синтетики "
                       f"easy урезаны до {args.max_easy} на пару"),
              "limits": limits, "arms": {}, "doc_overlap": {}}
    for arm, (pairs, keep_all) in arms.items():
        all_records, all_tensors = [], []
        for index, pair in enumerate(pairs):
            records, tensors = build_pair(pair, arm, tokenizer, limits, args.max_easy, keep_all)
            all_records.extend(records)
            all_tensors.extend(tensors)
            if (index + 1) % 250 == 0:
                print(f"  {arm}: {index + 1}/{len(pairs)} пар", flush=True)
        ids = np.asarray([row[0] for row in all_tensors], dtype=np.int32)
        types = np.asarray([row[1] for row in all_tensors], dtype=np.int8)
        mask = np.asarray([row[2] for row in all_tensors], dtype=np.int8)
        labels = np.asarray([row["label"] for row in all_records], dtype=np.int8)
        trainable = np.asarray([row["trainable"] for row in all_records], dtype=np.int8)
        np.savez_compressed(cache / f"cand_{arm}.npz", input_ids=ids, token_type_ids=types,
                            attention_mask=mask, labels=labels, trainable=trainable)
        with open(cache / f"cand_{arm}.jsonl", "w", encoding="utf-8") as handle:
            for row in all_records:
                handle.write(json.dumps(row, ensure_ascii=False) + "\n")
        kinds = {}
        for row in all_records:
            kinds[row["kind"]] = kinds.get(row["kind"], 0) + 1
        report["arms"][arm] = {
            "pairs": len(pairs), "candidates": len(all_records),
            "positives": int(labels.sum()), "kinds": kinds,
            "trainable": int(trainable.sum()),
            "unique_documents": len({row["doc_key"] for row in all_records}),
            "candidates_per_pair": round(len(all_records) / max(len(pairs), 1), 2),
            "tokens": {"max_len": limits["max_len"],
                       "mean_real": round(float(mask.sum(axis=1).mean()), 1)},
        }
        print(f"  {arm}: {len(all_records)} кандидатов, {int(labels.sum())} позитивов, {kinds}",
              flush=True)

    def docs(arm):
        return {row["doc_key"] for row in
                (json.loads(line) for line in open(cache / f"cand_{arm}.jsonl", encoding="utf-8"))}

    val_docs = docs("val")
    for arm in ("real", "v19", "synth"):
        overlap = len(docs(arm) & val_docs)
        report["doc_overlap"][f"{arm}_vs_val"] = overlap
    report["doc_overlap"]["v19_leak_excluded"] = len(v19_all) - len(v19)
    report["heldout"] = {"read": False,
                         "note": "held-out не открывался: только манифест структуры, тюнинга нет"}
    (ROOT / args.out).write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n",
                                 encoding="utf-8")
    print("готово:", args.out, flush=True)
    return report


if __name__ == "__main__":
    main()
