"""V24: чистая OOF-версия CE — по фолду обучаем пара-детектор без документов фолда и считаем скоры.

Зачем: чекпойнт CE по умолчанию обучен на всех train-парах, поэтому его скор на held-фолде —
утечка, и любой OOF-ранжировщик, использующий этот скор как признак, получает завышенную оценку.
Здесь CE переучивается по фолдам (те же фолды, что в `ranker_v24.py`: sha256 документа, seed 17).

Выход: `artifacts/ce_oof_v24.json` — {fold: [[pair_id, start, end, score], ...]}.
"""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

import numpy as np

import ce_train_cpu_v21 as C
import v11_lab as L


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--folds", type=int, default=3)
    parser.add_argument("--epochs", type=int, default=3)
    parser.add_argument("--report", default="artifacts/ce_oof_v24.json")
    args = parser.parse_args(argv)

    import torch

    from ce_model_v21 import load_tokenizer

    torch.set_num_threads(2)
    train_pairs, _, _ = L.load_all()
    tokenizer = load_tokenizer()
    docs = sorted({L.doc_key(pair) for pair in train_pairs})
    np.random.RandomState(17).shuffle(docs)
    fold_of = {doc: index % args.folds for index, doc in enumerate(docs)}

    result = {"rule": ("CE переучивается по фолдам без документов фолда; фолды совпадают с "
                       "ranker_v24.py (sha256 документа, seed 17)"),
              "folds": {}}
    for fold in range(args.folds):
        held = [pair for pair in train_pairs if fold_of[L.doc_key(pair)] == fold]
        kept = [pair for pair in train_pairs if fold_of[L.doc_key(pair)] != fold]
        tensors, _ = C.pack(kept, tokenizer, 64, 128, max_easy=2)
        model = C.build_model()
        optimizer = torch.optim.AdamW(model.parameters(), lr=5e-5, weight_decay=0.01)
        losses = []
        for epoch in range(args.epochs):
            losses.append(round(C.run_epoch(model, tensors, optimizer, 32), 4))
            print(f"  fold {fold} epoch {epoch}: loss {losses[-1]}", flush=True)
        held_tensors, held_meta = C.pack(held, tokenizer, 64, 128, max_easy=-1)
        values = C.scores(model, held_tensors)
        rows = [[entry["pair_id"], int(entry["start"]), int(entry["end"]), round(float(value), 6)]
                for entry, value in zip(held_meta, values)]
        result["folds"][str(fold)] = {"pairs": len(held), "kept_pairs": len(kept),
                                      "losses": losses, "scores": rows}
        torch.save({"state_dict": model.state_dict(), "fold": fold},
                   ROOT / f"artifacts/ce_model_cpu_v24_fold{fold}.pt")
        print(f"  fold {fold}: {len(held)} пар, {len(rows)} кандидатов", flush=True)
    (ROOT / args.report).write_text(json.dumps(result, ensure_ascii=False) + "\n", encoding="utf-8")
    print("готово:", args.report, flush=True)
    return result


if __name__ == "__main__":
    main()
