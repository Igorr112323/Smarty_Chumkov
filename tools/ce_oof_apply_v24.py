"""V24: скоры CE по фолдам для тренировочной части фолда (для чистого OOF-ранжировщика).

`ce_oof_v24.py` обучает по фолду модель без документов фолда и сохраняет чекпойнт
`artifacts/ce_model_cpu_v24_fold{k}.pt`. Здесь той же моделью считаются скоры для оставшихся
документов фолда, чтобы у OOF-ранжировщика признак «скор CE» был из модели, не видевшей
held-документов ни на обучении, ни через признаки.

Выход: `artifacts/ce_oof_v24_all.json` — {"folds": {"0": {"kept": [[...]], "held": [[...]]}}}.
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
    parser.add_argument("--report", default="artifacts/ce_oof_v24_all.json")
    args = parser.parse_args(argv)

    import torch

    from ce_model_v21 import load_tokenizer

    torch.set_num_threads(2)
    tokenizer = load_tokenizer()
    train_pairs, _, _ = L.load_all()
    docs = sorted({L.doc_key(pair) for pair in train_pairs})
    np.random.RandomState(17).shuffle(docs)
    fold_of = {doc: index % args.folds for index, doc in enumerate(docs)}

    result = {"rule": "скоры CE по фолдам: модель фолда не видела документов фолда",
              "folds": {}}
    for fold in range(args.folds):
        checkpoint = ROOT / f"artifacts/ce_model_cpu_v24_fold{fold}.pt"
        if not checkpoint.is_file():
            print(f"  фолд {fold}: нет чекпойнта {checkpoint}", flush=True)
            continue
        model = C.build_model()
        model.load_state_dict(torch.load(checkpoint, map_location="cpu")["state_dict"])
        model.eval()
        held = [pair for pair in train_pairs if fold_of[L.doc_key(pair)] == fold]
        kept = [pair for pair in train_pairs if fold_of[L.doc_key(pair)] != fold]
        fold_row = {}
        for name, pairs in (("kept", kept), ("held", held)):
            tensors, meta = C.pack(pairs, tokenizer, 64, 128, max_easy=-1)
            values = C.scores(model, tensors)
            fold_row[name] = [[entry["pair_id"], int(entry["start"]), int(entry["end"]),
                               round(float(value), 6)] for entry, value in zip(meta, values)]
            print(f"  фолд {fold} {name}: {len(pairs)} пар, {len(values)} кандидатов", flush=True)
        result["folds"][str(fold)] = fold_row
    (ROOT / args.report).write_text(json.dumps(result, ensure_ascii=False) + "\n", encoding="utf-8")
    print("готово:", args.report, flush=True)
    return result


if __name__ == "__main__":
    main()
