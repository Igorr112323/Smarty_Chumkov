"""V25 шаг 4.3: скорость candidate-level кросс-энкодера (int8 ONNX) против лимитов договора.

Считается так же, как в v21–v23, чтобы цифры были сравнимы:

  1. штатный рантайм `spanver.module.verify` на 1k / 50k / 2M знаков (без изменений);
  2. число кандидатов ответа на этих точках (`candidate_spans`);
  3. латентность int8-ONNX на длинах входа 96 / 128 / 192 / 244 (batch 1, 2 потока);
  4. полный перебор кандидатов и каскад top-k (кандидаты ранжируются дешёвым риском v11,
     кросс-энкодер считает только top-k) — итог сравнивается с лимитами 0.03 / 1 / 60 с.

Выход: `artifacts/speed_v25.json`.
"""
import argparse
import json
import statistics
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

import numpy as np

from spanver.module import candidate_spans, verify

SENTENCE = ("Согласно отчёту ведомства, рост промышленного производства в регионе составил "
            "три целых две десятых процента за квартал. ")
LIMITS = {"1k": 0.03, "50k": 1.0, "2M": 60.0}
POINTS = {"1k": 1_000, "50k": 50_000, "2M": 2_000_000}
ANSWER_CHARS = {"1k": 160, "50k": 320, "2M": 520}


def make_document(chars):
    return (SENTENCE * (chars // len(SENTENCE) + 1))[:chars]


def make_answer(chars, document):
    sentences = [part.strip() for part in document.split(".") if len(part.strip()) > 40][:6]
    answer = ". ".join(sentences) + ". "
    addition = ("В термосфере Юпитера происходит довольно много интересных процессов, "
                "именно здесь планета теряет излучением значительную часть своего тепла.")
    answer = answer + addition
    return answer[:chars] if chars < len(answer) else answer


def time_verify(answer, document, repeats=2):
    values = []
    verify(answer, document)
    for _ in range(repeats):
        started = time.perf_counter()
        verify(answer, document)
        values.append(time.perf_counter() - started)
    return min(values)


def bench_session(session, seq_len, repeats=5, batch=1):
    input_ids = np.ones((batch, seq_len), dtype=np.int64)
    attention = np.ones((batch, seq_len), dtype=np.int64)
    types = np.zeros((batch, seq_len), dtype=np.int64)
    types[:, seq_len // 3:] = 1
    feeds = {"input_ids": input_ids, "attention_mask": attention, "token_type_ids": types}
    session.run(None, feeds)
    values = []
    for _ in range(repeats):
        started = time.perf_counter()
        session.run(None, feeds)
        values.append(time.perf_counter() - started)
    return {"seq_len": seq_len, "batch": batch,
            "median_seconds": round(statistics.median(values), 5),
            "min_seconds": round(min(values), 5)}


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--report", default="artifacts/speed_v25.json")
    parser.add_argument("--onnx-int8", default="artifacts/cand_model_v25_int8.onnx")
    parser.add_argument("--threads", type=int, default=2)
    args = parser.parse_args(argv)

    import onnxruntime as ort
    options = ort.SessionOptions()
    options.intra_op_num_threads = args.threads
    options.inter_op_num_threads = 1
    session = ort.InferenceSession(str(ROOT / args.onnx_int8), sess_options=options,
                                   providers=["CPUExecutionProvider"])

    latency = [bench_session(session, seq_len) for seq_len in (96, 128, 192, 244)]
    per_len = {row["seq_len"]: row["median_seconds"] for row in latency}

    def pick_len(candidates):
        if candidates <= 1:
            return 244
        return 244 if candidates > 0 else 192

    runtime, points = {}, {}
    for label, chars in POINTS.items():
        document = make_document(chars)
        answer = make_answer(ANSWER_CHARS[label], document)
        spans = list(candidate_spans(answer))
        runtime[label] = round(time_verify(answer, document), 4)
        seq_len = pick_len(len(spans))
        full = len(spans) * per_len[seq_len]
        points[label] = {"runtime_seconds": runtime[label], "candidates": len(spans),
                         "answer_chars": len(answer), "document_chars": len(document),
                         "seq_len": seq_len,
                         "candce_full_seconds": round(full, 4),
                         "candce_full_total": round(runtime[label] + full, 4),
                         "candce_full_fits": bool(runtime[label] + full <= LIMITS[label]),
                         "limit_seconds": LIMITS[label]}

    cascade = {}
    for label in POINTS:
        for top_k in (1, 3, 5):
            cost = top_k * per_len[244]
            total = runtime[label] + cost
            cascade[f"{label}_top{top_k}"] = {
                "total_seconds": round(total, 4), "limit_seconds": LIMITS[label],
                "fits": bool(total <= LIMITS[label]),
                "headroom_x": round(LIMITS[label] / max(total, 1e-9), 2)}

    # реалистичная латентность: реальные кандидаты val (длина входа = фактическая, не 244)
    realistic = None
    val_cache = ROOT / "artifacts/cache_v25/cand_val.npz"
    if val_cache.is_file():
        npz = np.load(val_cache)
        mask = npz["attention_mask"]
        widths = mask.sum(axis=1)
        sample = np.argsort(widths)[::-1][:64]  # берём самые длинные, чтобы не занизить цену
        values = []
        for index in sample:
            width = int(min(widths[index], npz["input_ids"].shape[1]))
            row_feeds = {"input_ids": npz["input_ids"][index:index + 1, :width].astype(np.int64),
                         "attention_mask": mask[index:index + 1, :width].astype(np.int64),
                         "token_type_ids": npz["token_type_ids"][index:index + 1, :width].astype(np.int64)}
            session.run(None, row_feeds)
            started = time.perf_counter()
            session.run(None, row_feeds)
            values.append(time.perf_counter() - started)
        per_candidate = statistics.median(values)
        realistic = {"sample": int(len(sample)), "median_seconds": round(per_candidate, 5),
                     "mean_width": round(float(widths[sample].mean()), 1),
                     "max_width": int(widths[sample].max()),
                     "points": {}}
        for label in POINTS:
            cost = points[label]["candidates"] * per_candidate
            total = runtime[label] + cost
            realistic["points"][label] = {
                "total_seconds": round(total, 5), "limit_seconds": LIMITS[label],
                "fits": bool(total <= LIMITS[label]),
                "headroom_x": round(LIMITS[label] / max(total, 1e-9), 2)}
        for label in POINTS:
            for top_k in (1, 3, 5):
                cost = top_k * per_candidate
                total = runtime[label] + cost
                realistic[f"{label}_top{top_k}"] = {
                    "total_seconds": round(total, 5), "limit_seconds": LIMITS[label],
                    "fits": bool(total <= LIMITS[label])}

    report = {
        "rule": ("шаг 4.3 v25: стоимость candidate-level кросс-энкодера (int8 ONNX, 2 потока) против "
                 "лимитов §4.1; каскад = дешёвый риск v11 отбирает top-k, кросс-энкодер считает "
                 "только их"),
        "setup": {"threads": args.threads, "provider": "CPUExecutionProvider",
                  "onnx_int8": args.onnx_int8,
                  "bytes": (ROOT / args.onnx_int8).stat().st_size,
                  "input": "[CLS] вопрос [SEP] кандидат [SEP] окно документа [SEP]",
                  "note": ("в отличие от v21–v23 документ не подаётся целиком: в модель идёт окно "
                           "вокруг кандидата, поэтому длина входа — 96…244 токена")},
        "latency": latency,
        "points": points,
        "cascade_top_k": cascade,
        "realistic_val_widths": realistic,
        "verdict": {"full_scan_fits": {label: points[label]["candce_full_fits"] for label in POINTS},
                    "cascade_fits": {label: all(cascade[f"{label}_top{k}"]["fits"]
                                                for k in (1, 3, 5)) for label in POINTS},
                    "realistic_val_widths_fits": None if realistic is None else
                    {label: realistic["points"][label]["fits"] for label in POINTS}},
    }
    (ROOT / args.report).write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n",
                                    encoding="utf-8")
    print(json.dumps({"points": points, "cascade": cascade, "verdict": report["verdict"]},
                     ensure_ascii=False, indent=1), flush=True)
    return report


if __name__ == "__main__":
    main()
