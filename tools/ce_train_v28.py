"""V28: candidate-level кросс-энкодер на объединённых кандидатах (rubert-tiny2, CPU).

Вход модели: `[CLS] вопрос [SEP] кандидат [SEP] окно_документа [SEP]` → логит «кандидат —
галлюцинационный спан». Обучение BCE, ранжирование внутри пары, пороги — только на val.

Данные: кандидаты уже посчитаны в `artifacts/cache_v27b/train_tables_16643.json`
(407 773 кандидата на 16 643 пары: золото + RAGTruth_ru + new_data_v20). Подотбор на пару:
до 2 позитивов (IoU >= 0.5 с gold-спаном), до 2 «трудных» (0.3 <= IoU < 0.5), до 2 лёгких случайных —
иначе CPU не уложить, а покрытие gold сохраняется.

Подкоманды:
  sample  — собрать подвыборку и записать artifacts/cache_v28/sample.json
  train   — обучить CE (аргументы --epochs, --limit, --folds для OOF)
  score   — посчитать CE-скоры для val / test / train (для стека)
  report  — метрики AUC по популяциям
"""
import argparse
import json
import math
import random
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

import numpy as np
import torch
from torch.utils.data import DataLoader, Dataset

import question_aware_v26 as Q
import train_rank_v27 as R
import train_rank_v27b as B
from spanver.evaluate import iou
from ce_model_v21 import build_model, load_tokenizer

CACHE = ROOT / "artifacts/cache_v28"
TABLES = ROOT / "artifacts/cache_v27b/train_tables_16643.json"
MAX_Q, MAX_C, MAX_W = 24, 48, 96


def pairs_all(limit_new=0):
    gold_train, val_gold = R.load_gold()
    test_pairs = R.load_test()
    rag_train, _, _ = R.load_ragtruth()
    nd_train, nd_val = B.load_new("train"), B.load_new("val")
    foreign = {R.doc_key(p) for p in gold_train + val_gold + test_pairs}
    foreign |= {R.doc_key(p) for p in R.read_jsonl(str(ROOT / "artifacts/mfava_train_v3.jsonl"))}
    rag_train = [p for p in rag_train if R.doc_key(p) not in foreign]
    nd_train = [p for p in nd_train if R.doc_key(p) not in foreign]
    nd_val = [p for p in nd_val if R.doc_key(p) not in foreign]
    if limit_new:
        nd_train = nd_train[:limit_new]
    return {"train": gold_train + rag_train + nd_train, "val_gold": val_gold, "val_new": nd_val,
            "test": test_pairs, "gold_train": gold_train}


def window_for(pair, candidate):
    document = pair.get("document_text") or ""
    text = candidate.get("text") or ""
    if text:
        position = document.find(text)
        if position >= 0:
            left = max(0, position - 220)
            return document[left:position + len(text) + 220]
    return Q.window_text(document, text, size=440)


def sample_rows(seed=42, max_pairs=0, per_kind=(2, 2, 2)):
    """Подвыборка кандидатов: позитивы / трудные / лёгкие на пару."""
    data = pairs_all()
    train_pairs = data["train"]
    tables = {table["pair_id"]: table for table in json.loads(TABLES.read_text())}
    rng = random.Random(seed)
    rows = []
    order = list(range(len(train_pairs)))
    rng.shuffle(order)
    if max_pairs:
        order = order[:max_pairs]
    for index in order:
        pair = train_pairs[index]
        table = tables.get(pair["pair_id"])
        gold = pair.get("spans") or []
        if not table or not table["rows"]:
            continue
        positives, hard, easy = [], [], []
        for row in table["rows"]:
            best = max((iou(row["start"], row["end"], span["start"], span["end"]) for span in gold), default=0.0)
            if best >= 0.5:
                positives.append(row)
            elif best >= 0.3:
                hard.append(row)
            else:
                easy.append(row)
        rng.shuffle(positives)
        rng.shuffle(hard)
        rng.shuffle(easy)
        chosen = ([(row, 1) for row in positives[:per_kind[0]]]
                  + [(row, 0) for row in hard[:per_kind[1]]]
                  + [(row, 0) for row in easy[:per_kind[2]]])
        for row, label in chosen:
            rows.append({"pair_id": pair["pair_id"], "start": row["start"], "end": row["end"],
                         "label": label, "text": row["text"],
                         "question": pair.get("query_text") or "",
                         "window": window_for(pair, row), "doc": R.doc_key(pair)})
    return rows


class CandidateSet(Dataset):
    def __init__(self, rows, tokenizer, max_len=160):
        self.rows = rows
        self.tokenizer = tokenizer
        self.max_len = max_len

    def __len__(self):
        return len(self.rows)

    def __getitem__(self, index):
        row = self.rows[index]
        # [CLS] вопрос [SEP] кандидат [SEP] окно [SEP] — одной строкой, токен-типы не нужны
        text = f"{row['question'] or 'нет вопроса'} [SEP] {row['text']} [SEP] {row['window']}"
        encoded = self.tokenizer(text, truncation="longest_first", max_length=self.max_len,
                                 padding="max_length", return_tensors=None)
        encoded["labels"] = row["label"]
        return encoded


def collate(batch):
    keys = ("input_ids", "attention_mask", "token_type_ids")
    out = {key: torch.tensor([item[key] for item in batch], dtype=torch.long) for key in keys if key in batch[0]}
    out["labels"] = torch.tensor([item["labels"] for item in batch], dtype=torch.float32)
    return out


def build_trainer(rows, batch_size=64, lr=3e-4, seed=28, threads=2, weight_decay=0.01, max_len=160):
    """Собирает модель/оптимизатор/загрузчик один раз: эпохи идут подряд, без пересборки с нуля."""
    torch.manual_seed(seed)
    torch.set_num_threads(threads)
    tokenizer = load_tokenizer()
    model = build_model(use_pretrained=True, seed=seed)
    # оставляем только риск-голову: задача — риск кандидата, токенные головы не нужны
    optimizer = torch.optim.AdamW([p for n, p in model.named_parameters()
                                   if n.startswith("encoder") or n.startswith("risk")],
                                  lr=lr, weight_decay=weight_decay)
    loader = DataLoader(CandidateSet(rows, tokenizer, max_len), batch_size=batch_size, shuffle=True,
                        collate_fn=collate, num_workers=0)
    return model, optimizer, loader, tokenizer


def pos_weight_of(rows):
    positives = sum(1 for row in rows if row["label"])
    return max(1.0, (len(rows) - positives) / max(positives, 1.0))


def run_epoch(model, optimizer, loader, epoch=0, pos_weight=None, log_every=100):
    """Одна эпоха BCE поверх текущих весов (обучение продолжается, а не начинается заново)."""
    loss_fn = torch.nn.BCEWithLogitsLoss(pos_weight=torch.tensor(float(pos_weight or 1.0)))
    model.train()
    started = time.perf_counter()
    total, seen, correct = 0.0, 0, 0
    for step, batch in enumerate(loader, 1):
        optimizer.zero_grad()
        out = model(batch["input_ids"], batch["attention_mask"], batch["token_type_ids"],
                    torch.ones_like(batch["input_ids"], dtype=torch.bool))
        logits = out["risk_logit"]
        loss = loss_fn(logits, batch["labels"])
        loss.backward()
        optimizer.step()
        total += float(loss)
        seen += len(batch["labels"])
        correct += int(((logits > 0).float() == batch["labels"]).sum())
        if log_every and step % log_every == 0:
            print(f"    ep{epoch} step {step}/{len(loader)} loss {total / step:.4f} "
                  f"acc {correct / seen:.3f} {time.perf_counter() - started:.0f} c", flush=True)
    stats = {"epoch": epoch, "steps": len(loader), "loss": round(total / max(len(loader), 1), 4),
             "accuracy": round(correct / max(seen, 1), 4),
             "seconds": round(time.perf_counter() - started, 1),
             "rows": seen, "pos_weight": round(float(pos_weight or 1.0), 3)}
    print(f"  эпоха {epoch}: {stats}", flush=True)
    return stats


def train_ce(rows, epochs=1, batch_size=64, lr=3e-4, seed=28, log_every=100, threads=2,
             state_path=None, weight_decay=0.01):
    """Обучает CE `epochs` эпох подряд; по желанию сохраняет чекпойнт после каждой эпохи."""
    model, optimizer, loader, _ = build_trainer(rows, batch_size=batch_size, lr=lr, seed=seed,
                                                threads=threads, weight_decay=weight_decay)
    pos_weight = pos_weight_of(rows)
    history = []
    for epoch in range(epochs):
        history.append(run_epoch(model, optimizer, loader, epoch=epoch, pos_weight=pos_weight,
                                 log_every=log_every))
        if state_path:
            torch.save({"state": model.state_dict(), "epoch": epoch, "history": history,
                        "rows": len(rows), "pos_weight": pos_weight}, state_path)
            print(f"  чекпойнт: {state_path}", flush=True)
    return model, history


def score_rows(model, rows, batch_size=128, max_len=160, threads=2):
    torch.set_num_threads(threads)
    model.eval()
    tokenizer = load_tokenizer()
    loader = DataLoader(CandidateSet(rows, tokenizer, max_len), batch_size=batch_size, shuffle=False,
                        collate_fn=collate, num_workers=0)
    scores = []
    with torch.no_grad():
        for batch in loader:
            out = model(batch["input_ids"], batch["attention_mask"], batch["token_type_ids"],
                        torch.ones_like(batch["input_ids"], dtype=torch.bool))
            scores.extend(torch.sigmoid(out["risk_logit"]).tolist())
    return scores


def main(argv=None):
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="command", required=True)

    p_sample = sub.add_parser("sample")
    p_sample.add_argument("--max-pairs", type=int, default=0)
    p_sample.add_argument("--out", default=str(CACHE / "sample.json"))

    p_train = sub.add_parser("train")
    p_train.add_argument("--epochs", type=int, default=1)
    p_train.add_argument("--max-pairs", type=int, default=6000)
    p_train.add_argument("--out", default=str(CACHE / "ce_v28.pt"))

    args = parser.parse_args(argv)
    CACHE.mkdir(parents=True, exist_ok=True)
    if args.command == "sample":
        started = time.perf_counter()
        rows = sample_rows(max_pairs=args.max_pairs)
        Path(args.out).write_text(json.dumps(rows, ensure_ascii=False))
        positives = sum(row["label"] for row in rows)
        print(json.dumps({"rows": len(rows), "positives": positives,
                          "seconds": round(time.perf_counter() - started, 1), "out": args.out},
                         ensure_ascii=False))
        return rows
    if args.command == "train":
        rows = json.loads(Path(CACHE / "sample.json").read_text())
        rows = [row for row in rows if row["pair_id"] in {r["pair_id"] for r in rows[:0]} or True]
        if args.max_pairs:
            keep, seen = [], set()
            for row in rows:
                if row["pair_id"] not in seen and len(seen) >= args.max_pairs:
                    continue
                seen.add(row["pair_id"])
                keep.append(row)
            rows = keep
        print(f"обучение CE: {len(rows)} кандидатов, позитивов {sum(r['label'] for r in rows)}", flush=True)
        model, history = train_ce(rows, epochs=args.epochs)
        torch.save({"state": model.state_dict(), "history": history, "rows": len(rows)}, args.out)
        print(json.dumps({"history": history, "saved": args.out}, ensure_ascii=False))
        return history


if __name__ == "__main__":
    main()
