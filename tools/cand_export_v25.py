"""V25 шаг 4.1–4.2: экспорт candidate-level кросс-энкодера в ONNX (opset 17) + int8.

Экспортируется `cand_model_v25.CandidateRanker` — три входа (`input_ids`, `attention_mask`,
`token_type_ids`), один выход `score` (1 значение на кандидата). Затем динамическое int8-квантование
`onnxruntime.quantization` и проверка паритета fp32 vs int8 на реальных кандидатах из val.

Выход: `artifacts/ce_export_v25.json`, `artifacts/cand_model_v25.onnx`,
`artifacts/cand_model_v25_int8.onnx`.
"""
import argparse
import hashlib
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

import numpy as np
import torch

from cand_model_v25 import build_model, load_tokenizer

CACHE = ROOT / "artifacts/cache_v25"


def sha256(path):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--checkpoint", default="artifacts/cand_model_v25.pt")
    parser.add_argument("--onnx", default="artifacts/cand_model_v25.onnx")
    parser.add_argument("--onnx-int8", default="artifacts/cand_model_v25_int8.onnx")
    parser.add_argument("--report", default="artifacts/ce_export_v25.json")
    parser.add_argument("--seq-len", type=int, default=192)
    parser.add_argument("--opset", type=int, default=17)
    parser.add_argument("--reuse", action="store_true",
                        help="не переэкспортировать, если файлы уже есть (экономия памяти)")
    parser.add_argument("--parity-rows", type=int, default=64)
    args = parser.parse_args(argv)

    model = build_model()
    checkpoint = ROOT / args.checkpoint
    loaded = None
    if checkpoint.is_file():
        state = torch.load(checkpoint, map_location="cpu")
        model.load_state_dict(state["state_dict"])
        loaded = str(checkpoint)
    model.eval()

    tokenizer = load_tokenizer()
    sample = tokenizer("Кем обычно характеризуются отдельные виды?",
                       "Отдельные виды характеризуются различными морфологическими признаками",
                       return_tensors="pt", padding="max_length", truncation=True,
                       max_length=args.seq_len)
    sample["token_type_ids"] = torch.zeros_like(sample["input_ids"])
    sample["token_type_ids"][:, 20:] = 1

    onnx_path = ROOT / args.onnx
    int8_path = ROOT / args.onnx_int8
    reuse = args.reuse and onnx_path.is_file() and int8_path.is_file()
    started = time.time()
    if reuse:
        export_seconds, quantize_seconds, opset = 0.0, 0.0, args.opset
    else:
      torch.onnx.export(model, (sample["input_ids"], sample["attention_mask"],
                             sample["token_type_ids"]), str(onnx_path),
                      input_names=["input_ids", "attention_mask", "token_type_ids"],
                      output_names=["score"],
                      dynamic_axes={"input_ids": {0: "batch", 1: "sequence"},
                                    "attention_mask": {0: "batch", 1: "sequence"},
                                    "token_type_ids": {0: "batch", 1: "sequence"},
                                    "score": {0: "batch"}},
                      opset_version=args.opset, do_constant_folding=True)
      export_seconds = time.time() - started
      import onnx
      onnx_model = onnx.load(str(onnx_path))
      opset = onnx_model.opset_import[0].version
      del onnx_model
      from onnxruntime.quantization import QuantType, quantize_dynamic
      started = time.time()
      quantize_dynamic(str(onnx_path), str(int8_path), weight_type=QuantType.QInt8)
      quantize_seconds = time.time() - started

    import onnxruntime as ort
    session_fp32 = ort.InferenceSession(str(onnx_path), providers=["CPUExecutionProvider"])
    session_int8 = ort.InferenceSession(str(int8_path), providers=["CPUExecutionProvider"])

    # паритет на реальных кандидатах val: берём до 200 строк кэша
    npz = np.load(CACHE / "cand_val.npz")
    limit = min(args.parity_rows, len(npz["input_ids"]))
    mask = npz["attention_mask"][:limit]
    width = min(int(mask.sum(axis=1).max()), args.seq_len)
    feeds = {"input_ids": npz["input_ids"][:limit, :width].astype(np.int64),
             "attention_mask": mask[:, :width].astype(np.int64),
             "token_type_ids": npz["token_type_ids"][:limit, :width].astype(np.int64)}
    fp32_out = np.asarray(session_fp32.run(None, feeds)[0]).ravel()
    int8_out = np.asarray(session_int8.run(None, feeds)[0]).ravel()
    corr = None
    if fp32_out.size > 1 and float(np.std(fp32_out)) > 0 and float(np.std(int8_out)) > 0:
        corr = round(float(np.corrcoef(fp32_out, int8_out)[0, 1]), 5)
    parity = {"candidates": int(limit), "seq_len": int(width),
              "corr": corr,
              "mean_abs_diff": round(float(np.mean(np.abs(fp32_out - int8_out))), 5),
              "max_abs_diff": round(float(np.max(np.abs(fp32_out - int8_out))), 5)}

    report = {
        "rule": ("шаг 4 v25: candidate-level кросс-энкодер -> ONNX opset 17 -> динамическое int8; "
                 "продукт использует только ONNX + onnxruntime, torch в рантайм не попадает"),
        "model": {"architecture": "CandidateRanker (rubert-tiny2 + линейный скор)",
                  "parameters": int(sum(parameter.numel() for parameter in model.parameters())),
                  "checkpoint_loaded": loaded,
                  "input": "[CLS] вопрос [SEP] кандидат [SEP] окно документа [SEP]"},
        "onnx": {"path": args.onnx, "bytes": onnx_path.stat().st_size,
                 "sha256": sha256(onnx_path), "opset": int(opset),
                 "export_seconds": round(export_seconds, 2)},
        "int8": {"path": args.onnx_int8, "bytes": int8_path.stat().st_size,
                 "sha256": sha256(int8_path), "weight_type": "QInt8 (dynamic)",
                 "quantize_seconds": round(quantize_seconds, 2),
                 "compression_ratio": round(onnx_path.stat().st_size / int8_path.stat().st_size, 2)},
        "parity_fp32_vs_int8": parity,
        "sizes_mb": {"onnx_fp32": round(onnx_path.stat().st_size / 1024 ** 2, 2),
                     "onnx_int8": round(int8_path.stat().st_size / 1024 ** 2, 2)},
    }
    (ROOT / args.report).write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n",
                                    encoding="utf-8")
    print(json.dumps({key: report[key] for key in ("onnx", "int8", "parity_fp32_vs_int8")},
                     ensure_ascii=False, indent=1), flush=True)
    return report


if __name__ == "__main__":
    main()
