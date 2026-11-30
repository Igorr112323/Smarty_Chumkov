"""V25: честные пофолдовые скоры candidate-CE для стека и OOF.

Проблема, которую закрывает скрипт: если скор candidate-CE получен моделью, обученной на всех
train-парах, то этот скор — утечка и как признак стека, и как OOF-метрика (ровно та ошибка, что
найдена в v24 для pair-CE). Здесь для каждого фолда (sha256 документа, seed 17) обучается своя
модель без документов фолда, и ею считаются скоры и на held-документах, и на оставшихся — чтобы
признак в обучении стека приходил из модели, не видевшей held-документов.

Выход: `artifacts/cand_oof_v25.json` = {fold: {"kept": [...], "held": [...]}}.
"""
import argparse
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

import numpy as np
import torch

import cand_train_v25 as T
import v11_lab as L
from cand_model_v25 import build_model

CACHE = ROOT / "artifacts/cache_v25"


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--folds", type=int, default=3)
    parser.add_argument("--epochs", type=int, default=2)
    parser.add_argument("--model-dir", default="")
    parser.add_argument("--report", default="artifacts/cand_oof_v25.json")
    args = parser.parse_args(argv)

    torch.set_num_threads(4)
    train_pairs, _, _ = L.load_all()
    del train_pairs
    pool = T.Pool(["real"])
    doc_of = {row["pair_id"]: row["doc_key"] for row in pool.records}
    docs = sorted(set(doc_of.values()))
    rng = np.random.RandomState(17)
    rng.shuffle(docs)
    fold_of = {doc: index % args.folds for index, doc in enumerate(docs)}

    result = {"rule": ("модель фолда не видит документов фолда; скоры считаются и для held, и для "
                       "оставшихся документов, чтобы признак стека не был утечкой"),
              "epochs": args.epochs, "folds": {}}
    for fold in range(args.folds):
        started = time.time()
        held = {doc for doc, index in fold_of.items() if index == fold}
        model = build_model(model_dir=args.model_dir or None)
        optimizer = torch.optim.AdamW(model.parameters(), lr=5e-5, weight_decay=0.01)
        rng_fold = np.random.RandomState(21 + fold)
        losses = []
        for epoch in range(args.epochs):
            indices = T.sample_epoch(pool, held, rng_fold, 1.0)
            positives = float(sum(pool.labels[index] for index in indices))
            pos_weight = max(1.0, (len(indices) - positives) / max(positives, 1.0))
            loss = T.run_epoch(model, pool, indices, optimizer, 16, pos_weight)
            losses.append(round(loss, 4))
            print(f"  fold {fold} epoch {epoch}: loss {loss:.4f}, {len(indices)} канд.", flush=True)
        held_index = [index for index, row in enumerate(pool.records) if row["doc_key"] in held]
        kept_index = [index for index, row in enumerate(pool.records) if row["doc_key"] not in held]
        fold_row = {"losses": losses, "seconds": round(time.time() - started, 1)}
        for name, indices in (("held", held_index), ("kept", kept_index)):
            values = T.score_all(model, pool, indices)
            fold_row[name] = [[pool.records[index]["pair_id"], int(pool.records[index]["start"]),
                               int(pool.records[index]["end"]), round(float(value), 6)]
                              for index, value in zip(indices, values)]
            print(f"  fold {fold} {name}: {len(indices)} кандидатов", flush=True)
        result["folds"][str(fold)] = fold_row
    (ROOT / args.report).write_text(json.dumps(result, ensure_ascii=False) + "\n", encoding="utf-8")
    print("готово:", args.report, flush=True)
    return result


if __name__ == "__main__":
    main()
