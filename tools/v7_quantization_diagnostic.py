"""Compare existing corpus-free pilot002 ONNX exports; never train/re-export.

Stored QInt8 versus two fixed ORT alternatives, with discrepancy partitioned
into ACTIVE answer, ignored context/special and padding positions. Fabricated
argmax disagreement is NOT task accuracy. No quality/speed/bundle acceptance.
"""
import argparse
from collections import Counter
import gc
import os
from pathlib import Path
import subprocess
import sys
import time
import traceback

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tools import v7_integrity as m
from tools.protocol_common import sha256, write_json


def install_io_guard(*, root=ROOT):
    """Accidental Python-open protection only; child processes are not sandboxed."""
    root = Path(root).resolve(); own = root / m.OUT
    metadata = {root / n for n in (*m.PIN_FILES, m.PLAN)}
    def guard(event, args):
        if event != "open" or not args or isinstance(args[0], int): return
        try:
            raw = Path(os.fsdecode(args[0])); paths = (Path(os.path.abspath(raw)), raw.resolve())
        except (TypeError, ValueError): return
        for path in paths:
            try: rel = path.relative_to(root)
            except ValueError: continue
            if not rel.parts or path.is_relative_to(own): continue
            if (rel.parts[0] in {"Dataset", "artifacts", "models", "weights", "model_weights", "out", "tmp", ".private", "cache"}
                    or path.suffix.lower() in {".jsonl", ".onnx", ".pt", ".safetensors", ".bin", ".npz", ".parquet", ".csv"}
                    or (rel.parts[0] == "data" and path not in metadata)):
                raise PermissionError("integrity diagnostic refuses task/protected data and unrelated model outputs")
    sys.addaudithook(guard)


def verify_parent(slot, *, api=m.gh):
    spec = m.PARENT_ARTIFACTS[slot]
    run = api(f"actions/runs/{m.PARENT_RUN}"); artifact = api(f"actions/artifacts/{spec['id']}")
    if (run.get("head_sha") != m.PARENT_HEAD or run.get("status") != "completed" or run.get("conclusion") != "success"
            or run.get("path") != m.WORKFLOW or run.get("run_attempt") != 1 or run.get("event") != "workflow_dispatch"
            or run.get("head_branch") != m.BRANCH or artifact.get("expired") is not False
            or any(artifact.get(k) != v for k, v in spec.items())
            or artifact.get("workflow_run", {}).get("id") != m.PARENT_RUN
            or artifact["workflow_run"].get("head_sha") != m.PARENT_HEAD):
        raise ValueError("immutable successful first-attempt corpus-free source artifact required")
    return {"run_id": run["id"], "head_sha": run["head_sha"], "run_attempt": 1, **spec}


def source_files(folder, parent_report):
    """gh downloads only the authenticated artifact; exact consumed files checked.

    GitHub artifact digest above is authenticated metadata. Here hashes are of
    actual consumed ONNX/config bytes, not a claim to have hashed a raw ZIP.
    Other files of the already corpus-free artifact are never deserialized.
    """
    folder = Path(folder); files = {}
    for name in ("token-classifier.fp32.onnx", "token-classifier.dynamic-int8.onnx", "config.json"):
        matches = list(folder.rglob(name))
        if len(matches) != 1: raise ValueError("one exact consumed source file required: " + name)
        path = m.regular(matches[0]); spec = parent_report["export"]["files"][name]
        if path.stat().st_size != spec["bytes"] or sha256(path) != spec["sha256"]:
            raise ValueError("consumed parent graph/config bytes differ: " + name)
        files[name] = path
    return files


def discrepancies(floating, quantized, labels, mask):
    import numpy as np
    if (floating.shape != quantized.shape or floating.ndim != 3 or floating.shape[-1] != 2
            or floating.shape[:2] != labels.shape or mask.shape != labels.shape
            or not np.isfinite(floating).all() or not np.isfinite(quantized).all()
            or not np.isin(labels, [-100, 0, 1]).all() or not np.isin(mask, [0, 1]).all()
            or ((labels != -100) & (mask == 0)).any()):
        raise ValueError("matching finite two-class logits, valid labels and padding mask required")
    def probability(x):
        x = np.exp(x - x.max(axis=-1, keepdims=True)); return x / x.sum(axis=-1, keepdims=True)
    p, q = probability(floating), probability(quantized)
    partitions = {"active_answer": labels != -100, "context_or_special": (labels == -100) & (mask != 0),
                  "padding": mask == 0, "all_positions_for_parent_comparison": np.ones_like(mask, dtype=bool)}
    result = {}
    for name, keep in partitions.items():
        count = int(keep.sum())
        result[name] = {"positions": count,
            "max_abs_logit_delta": float(np.abs(floating[keep] - quantized[keep]).max()) if count else None,
            "max_abs_probability_delta": float(np.abs(p[keep] - q[keep]).max()) if count else None,
            "mean_abs_probability_delta": float(np.abs(p[keep] - q[keep]).mean()) if count else None,
            "binary_argmax_disagreements_NOT_accuracy": int((p[keep].argmax(-1) != q[keep].argmax(-1)).sum()) if count else 0}
    return result


def cpu_flags():
    # Hardware metadata only, never task data; no saturation cause is inferred.
    path = Path("/proc/cpuinfo")
    if not path.is_file(): return []
    line = next((s for s in path.read_text().splitlines() if s.startswith("flags")), "")
    allowed = {"avx", "avx2", "avx512f", "avx512bw", "avx512_vnni", "avx_vnni", "amx_int8", "sse4_1"}
    return sorted(set(line.partition(":")[2].split()) & allowed)


def compare(files, output, recipe):
    import numpy as np
    import onnx
    import onnxruntime as ort
    from onnxruntime.quantization import QuantType, quantize_dynamic
    from transformers import AutoConfig
    from tools.v7_engineering_pilot import generated_inputs
    output = Path(output); output.mkdir(parents=True, exist_ok=False)
    config = AutoConfig.from_pretrained(str(files["config.json"].parent), local_files_only=True, trust_remote_code=False)
    if config.model_type != "modernbert" or getattr(config, "auto_map", None): raise ValueError("native saved ModernBERT config only")
    def session(path):
        options = ort.SessionOptions(); options.intra_op_num_threads = recipe["ort_intra_threads"]
        options.inter_op_num_threads = recipe["ort_inter_threads"]; options.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_ALL
        return ort.InferenceSession(str(path), sess_options=options, providers=["CPUExecutionProvider"])
    floating = session(files["token-classifier.fp32.onnx"])
    cases, raw = [], {}
    for index, shape in enumerate(recipe["shapes"]):
        ids, mask, labels = generated_inputs(config, shape, recipe["seed"])
        values = {"input_ids": ids.numpy(), "attention_mask": mask.numpy()}
        expected = floating.run(None, values)[0]
        cases.append((values, labels.numpy(), expected))
        raw[f"case{index}_input_ids"] = values["input_ids"]; raw[f"case{index}_attention_mask"] = values["attention_mask"]
        raw[f"case{index}_fabricated_labels"] = labels.numpy(); raw[f"case{index}_fp32_logits"] = expected
    del floating; gc.collect()
    variants = {}
    for name in recipe["variants"]:
        start = time.perf_counter()
        if name == "stored_parent_QInt8":
            path = files["token-classifier.dynamic-int8.onnx"]
        else:
            path = output / (name + ".onnx")
            quantize_dynamic(str(files["token-classifier.fp32.onnx"]), str(path),
                weight_type=QuantType.QInt8 if name == "QInt8_reduce_range" else QuantType.QUInt8,
                reduce_range=name == "QInt8_reduce_range", per_channel=recipe["per_channel"],
                op_types_to_quantize=recipe["onnx_op_types"], use_external_data_format=False)
        conversion = time.perf_counter() - start
        onnx.checker.check_model(str(path), full_check=True)
        graph = onnx.load(str(path), load_external_data=False)
        if any(t.external_data for t in graph.graph.initializer): raise ValueError("single-file self-contained graph required")
        counts = dict(Counter(n.op_type for n in graph.graph.node))
        if counts.get("MatMulInteger", 0) < 1 or counts.get("DynamicQuantizeLinear", 0) < 1:
            raise ValueError("actual int8 matrix/activation operators required")
        types = dict(Counter(onnx.TensorProto.DataType.Name(t.data_type) for t in graph.graph.initializer))
        del graph; gc.collect()
        quantized = session(path); results = []
        for index, (values, labels, expected) in enumerate(cases):
            q = quantized.run(None, values)[0]; metrics = discrepancies(expected, q, labels, values["attention_mask"])
            raw[f"case{index}_{name}_logits"] = q
            for _ in range(recipe["warmups"]): quantized.run(None, values)
            timings = []
            for _ in range(recipe["repeats"]):
                start = time.perf_counter(); quantized.run(None, values); timings.append(time.perf_counter() - start)
            results.append({"batch": values["input_ids"].shape[0], "length": values["input_ids"].shape[1],
                            "partitions": metrics, "ORT_forward_only_s_NOT_contract_speed": timings})
        del quantized; gc.collect()
        restored = session(path)
        if any(not np.array_equal(restored.run(None, values)[0], raw[f"case{index}_{name}_logits"])
               for index, (values, _, _) in enumerate(cases)): raise ValueError("separate offline int8 reload differs")
        del restored; gc.collect()
        variants[name] = {"conversion_s_zero_for_stored_parent": conversion if name != "stored_parent_QInt8" else 0.,
            "weight_bytes": path.stat().st_size, "sha256": sha256(path), "operators": counts, "initializer_types": types,
            "standalone_budget_met_NOT_ensemble": path.stat().st_size <= recipe["standalone_weight_budget_bytes"],
            "cases": results, "finite_actual_int8_and_reload": True}
    matrices = output / "fabricated-input-and-logit-matrices.npz"; np.savez_compressed(matrices, **raw)
    return {"variants": variants, "raw_fabricated_matrices": {"sha256": sha256(matrices), "bytes": matrices.stat().st_size},
            "onnxruntime": ort.__version__, "onnx": onnx.__version__}


def execute(slot):
    m.context("quantization"); p = m.load_plan(); m.sole_dispatch(p)
    report = {**m.common("quantization"), "slot": slot, "all_pass": False, "execution_complete": False,
              "runtime_candidate_selected": False, "new_backward_or_training_performed": False}
    own = ROOT / m.OUT / slot; phase = "fresh output before cache/download"
    if own.exists() or own.is_symlink():
        # Do not overwrite an earlier report or run a slot twice in one job.
        raise ValueError("fresh slot required; previous outputs are immutable, not a retry cache")
    try:
        if slot not in m.PARENT_ARTIFACTS: raise ValueError("registered small/base source slot required")
        if any(parent.is_symlink() for parent in own.parents): raise ValueError("non-symlink fresh output required")
        own.mkdir(parents=True, exist_ok=False)
        install_io_guard()
        phase = "authenticate one already-completed corpus-free artifact"
        report["parent"] = verify_parent(slot)
        folder = own / "parent-exports"
        subprocess.run(["gh", "run", "download", str(m.PARENT_RUN), "--name", m.PARENT_ARTIFACTS[slot]["name"],
                        "--dir", str(folder)], check=True, timeout=600)
        parent_report = m.read(ROOT / ("docs/reports/v7-evidence/engineering-pilot-002-" + slot + ".json"))
        files = source_files(folder, parent_report)
        phase = "fixed fabricated-ID comparisons on stored graphs; no backward"
        from tools.v7_engineering_pilot import configure_cpu, offline
        report["cpu"] = {**configure_cpu(p["recipe"]), "relevant_instruction_flags": cpu_flags()}
        with offline(): report.update(compare(files, own / "results", p["recipe"]))
        report.update(execution_complete=True, all_pass=True)
    except Exception as error:
        report["failure"] = {"phase": phase, "exception_type": type(error).__name__, "message": str(error)[:4000],
                             "bounded_corpus_free_traceback": traceback.format_exc()[-18000:]}
    write_json(own / "report.json", m.validate(report))
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__); parser.add_argument("--slot", choices=tuple(m.PARENT_ARTIFACTS), required=True)
    args = parser.parse_args()
    if not execute(args.slot)["all_pass"]: raise SystemExit(1)
