"""V28: скорость кросс-энкодера (кандидат/с) и продукта — 1k / 50k / 2M пар.

Кросс-энкодер меряется на реальных строках подвыборки v28 с чекпойнтом выбранной эпохи.
Продукт v28 — это v26 GBDT без CE (`chosen_weight = 0.0`: перебор веса смеси на val показал,
что любая добавка CE ухудшает AUC), поэтому его задержка берётся из замера v27b того же
пайплайна и помечается источником, а не пересчитывается.
"""
import argparse
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

import ce_train_v28 as C

CACHE = ROOT / "artifacts/cache_v28"
KEYS = ("pair_id", "label", "text", "question", "window", "doc")


def load_rows(sample_path, limit):
    rows = json.loads(Path(sample_path).read_text())
    return [{key: row.get(key) for key in KEYS} for row in rows[:limit]]


def load_model(ckpt):
    import torch
    model = C.build_model(use_pretrained=True, seed=28)
    state = torch.load(ckpt, map_location="cpu")
    model.load_state_dict(state["state"])
    return model, state


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--rows", type=int, default=800)
    parser.add_argument("--ckpt", default=str(CACHE / "ce_epoch2.pt"))
    parser.add_argument("--sample", default=str(CACHE / "sample.json"))
    parser.add_argument("--report", default="artifacts/speed_v28.json")
    args = parser.parse_args(argv)

    rows = load_rows(args.sample, args.rows)
    model, state = load_model(args.ckpt)

    started = time.perf_counter()
    scores = C.score_rows(model, rows, batch_size=128, threads=2)
    seconds = time.perf_counter() - started
    per_row = seconds / max(len(rows), 1)
    all_rows = json.loads(Path(args.sample).read_text())
    per_pair = len(all_rows) / max(len({row["pair_id"] for row in all_rows}), 1)

    product = json.loads((ROOT / "artifacts/speed_v27b.json").read_text())
    report = {
        "rule": ("CE скорится чекпойнтом выбранной эпохи на реальных строках подвыборки v28 "
                 "(bs 128, max_len 160, 2 потока, CPU 2 ядра); экстраполяция линейная. "
                 "Продукт v28 = v26 GBDT без CE, поэтому его задержка цитируется из v27b"),
        "ce_scoring": {"rows": len(rows), "seconds": round(seconds, 2),
                       "rows_per_second": round(len(rows) / max(seconds, 1e-9), 1),
                       "ms_per_candidate": round(per_row * 1000, 2),
                       "checkpoint": Path(args.ckpt).name, "trained_epoch": (state.get("stats") or {}).get("epoch", state.get("epoch")),
                       "scores_preview": [round(value, 4) for value in scores[:5]]},
        "candidates_per_pair": round(per_pair, 2),
        "ce_estimate_seconds": {
            "1k": round(per_row * per_pair * 1000, 1),
            "50k": round(per_row * per_pair * 50_000, 1),
            "2M": round(per_row * per_pair * 2_000_000, 1),
        },
        "ce_estimate_hours": {
            "1k": round(per_row * per_pair * 1000 / 3600, 2),
            "50k": round(per_row * per_pair * 50_000 / 3600, 2),
            "2M": round(per_row * per_pair * 2_000_000 / 3600, 2),
        },
        "product": {"variant": "v26 GBDT, weight CE = 0.0 (CE не входит в продукт)",
                    "source": "artifacts/speed_v27b.json",
                    "ms_per_pair": product.get("ms_per_pair"),
                    "estimate_seconds": product.get("estimate_seconds"),
                    "estimate_hours": product.get("estimate_hours")},
        "note": ("CE на CPU — 2 ядра, ~10 мин на эпоху подвыборки 27k кандидатов; в продукт он не "
                 "вошёл: смесь с ним на val монотонно хуже чистого GBDT, поэтому рантайм продукта "
                 "не изменился относительно v26/v27b"),
    }
    (ROOT / args.report).write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n",
                                    encoding="utf-8")
    print(json.dumps(report["ce_scoring"], ensure_ascii=False))
    print(json.dumps({k: report[k] for k in ("ce_estimate_seconds", "product")}, ensure_ascii=False))


if __name__ == "__main__":
    main()
