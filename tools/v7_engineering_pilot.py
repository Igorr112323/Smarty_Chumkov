"""Registered CI-only, corpus-free V7 CPU/full-backward and ONNX pilot.

Uses two immutable Apache2 RuModernBERT snapshots, NEVER task data or task
checkpoints. Fixed generated token IDs are engineering load, not a dataset or
quality experiment. Pilot-updated weights are never admitted for task training.
This neither runs nor changes the contractual end-to-end speed harness.
"""
import argparse
from collections import Counter
from contextlib import contextmanager
import gc
import json
import math
import os
from pathlib import Path
import platform
import random
import resource
import socket
import statistics
import subprocess
import sys
import time
import traceback

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tools.protocol_common import provenance, sha256, write_json
from tools.v7_prepare_synthetic import read, regular

BRANCH = "arena/a09b0669-smarty-chumkov"
REPOSITORY = "Igorr112323/Smarty_Chumkov"
WORKFLOW = ".github/workflows/v7-engineering-pilot.yml"
PLAN = "data/v7_engineering_pilot_plan.json"
OUT = "out/v7-engineering-pilot"
MODELS = {
    "small": {"model_id": "deepvk/RuModernBERT-small", "revision": "cdfe49388e1f5261c69e4b1c8c41fa9e60b9ebef"},
    "base": {"model_id": "deepvk/RuModernBERT-base", "revision": "8aee6f818db9070b635a549580dc64dcfa03e39a"},
}
RECIPE = {
    "seed": 20261203, "cpu_cores": 2, "torch_threads": 2, "interop_threads": 1,
    "attention": "eager", "reference_compile": False, "dtype": "float32",
    "buckets": [[1, 128], [2, 128], [1, 512], [2, 512], [1, 1024]],
    "warmup_steps_per_bucket": 1, "measured_steps_per_bucket": 3,
    "optimizer": "AdamW", "lr": 1e-5, "weight_decay": .01, "foreach": False,
    "gamma": 0., "positive_weight": 1., "gradient_clip_norm": 1.,
    "onnx_opset": 17, "export_shape": [1, 128],
    "parity_shapes": [[1, 64], [2, 128], [1, 256]],
    "onnx_fp32_atol": .0001, "onnx_fp32_rtol": .001,
    "onnx_quantization": "dynamic_QInt8_MatMul_per_channel",
    "ort_intra_threads": 2, "ort_inter_threads": 1,
    "inference_warmups": 1, "inference_repeats": 3,
    "standalone_weight_budget_bytes": 530000000,
}
PIN_FILES = (
    WORKFLOW, "tools/v7_engineering_pilot.py", "tools/v7_pilot_evidence.py",
    "tests/test_v7_engineering_pilot.py", "docs/protocol/v7-engineering-pilot.md",
    "requirements-v7-engineering.txt", "requirements-stage1-modern.txt", "requirements-ci.txt",
    "requirements-train-lexical.txt", "spanver/v7_token_model.py", "tools/protocol_common.py",
    "tools/v7_prepare_synthetic.py", "spanver/v7_synthetic.py", "tools/auto_v6_evidence.py",
    "tools/stage1_evidence.py", "tests/conftest.py", "tests/isolation/unit_data_guard.py",
    "tests/isolation/sitecustomize.py", "data/v7_preparation_fixtures_receipt.json",
    "docs/reports/v7-evidence/preparation-fixtures.json", "data/stage1_modern_preflight_receipt.json",
    "docs/reports/stage1-evidence/modern-preflight.json", "docs/protocol.md",
)
DENIED_SCOPES = (
    "corpus_inputs_authorized", "task_training_authorized", "OOF_authorized", "calibration_authorized",
    "VAL_authorized", "held_authorized", "contract_speed_acceptance_authorized", "runtime_promotion_authorized",
    "release_authorized", "favorable_retry_authorized", "pilot_weights_for_task_initialization_authorized",
)


def load_plan(*, root=ROOT):
    root = Path(root)
    p = read(root / PLAN)
    if (p.get("schema") != "v7-engineering-pilot-plan-v1" or p.get("registration") != "v7-pilot-001"
            or p.get("recipe") != RECIPE or p.get("pretrained_provisioning_authorized") is not True
            or p.get("full_encoder_backward_on_generated_ids_authorized") is not True
            or any(p.get(k) is not False for k in DENIED_SCOPES)
            or set(p.get("models", {})) != set(MODELS)):
        raise ValueError("exact corpus-free V7 engineering authority required")
    if set(p.get("files_sha256", {})) != set(PIN_FILES):
        raise ValueError("complete V7 engineering source inventory required")
    for name, expected in p["files_sha256"].items():
        rel = Path(name)
        if rel.is_absolute() or ".." in rel.parts or sha256(regular(root / rel)) != expected:
            raise ValueError("V7 engineering source pin differs: " + name)
    historical = read(root / "docs/reports/stage1-evidence/modern-preflight.json")
    for slot, identity in MODELS.items():
        spec = p["models"][slot]
        prior = historical["candidates"][slot]["immutable_upstream"]
        if (any(spec.get(k) != v for k, v in identity.items()) or spec.get("license") != "apache-2.0"
                or spec.get("files") != prior["files"] or prior["sha"] != identity["revision"]
                or prior["model_id"] != identity["model_id"] or prior["upstream_license"] != spec["license"]):
            raise ValueError("immutable paired model/tokenizer bytes and rights must match the existing source audit")
    receipt = read(root / "data/v7_preparation_fixtures_receipt.json")
    if (receipt.get("run_id") != 47678840198 or receipt.get("head_sha") != "552f513d1a0a045ed60b07eec2dcd42b68410186"
            or receipt.get("aggregate_authenticated") is not True or receipt.get("authored_fixtures", {}).get("all_pass") is not True
            or receipt["authored_fixtures"].get("skipped") != 0
            or sha256(regular(root / receipt["report"]["path"])) != receipt["report"]["sha256"]):
        raise ValueError("authenticated authored V7 mechanics prerequisite required")
    return p


def context(stage):
    allowed = {"push", "workflow_dispatch"} if stage == "fixtures" else {"workflow_dispatch"}
    if (stage not in {"fixtures", "pilot"} or os.environ.get("GITHUB_ACTIONS") != "true"
            or os.environ.get("GITHUB_REPOSITORY") != REPOSITORY
            or os.environ.get("GITHUB_REF") != "refs/heads/" + BRANCH
            or os.environ.get("GITHUB_EVENT_NAME") not in allowed or os.environ.get("GITHUB_RUN_ATTEMPT") != "1"
            or os.environ.get("SPANVER_V7_PILOT_STAGE") != stage or not os.environ.get("GITHUB_RUN_ID")
            or not os.environ.get("GITHUB_SHA") or os.environ.get("SPANVER_SOURCE_SHA") != os.environ.get("GITHUB_SHA")
            or os.environ.get("SPANVER_ACCEPTANCE")):
        raise ValueError("first-attempt exact-source V7 corpus-free CI only; no local/acceptance bypass")


def _gh(path):
    return json.loads(subprocess.check_output(["gh", "api", f"repos/{REPOSITORY}/" + path]))


def sole_dispatch(p, *, root=ROOT, gh=_gh):
    if os.environ.get("SPANVER_V7_PILOT_PLAN_SHA256") != sha256(Path(root) / PLAN):
        raise ValueError("explicit exact engineering plan SHA required")
    current = gh("actions/runs/" + os.environ["GITHUB_RUN_ID"])
    history = gh("actions/workflows/v7-engineering-pilot.yml/runs?event=workflow_dispatch&per_page=100")
    own = [r for r in history["workflow_runs"] if r["head_branch"] == BRANCH
           and r["display_title"] == "V7 corpus-free engineering / pilot / " + p["registration"]]
    if (history["total_count"] > 100 or len(own) != 1 or str(own[0]["id"]) != os.environ["GITHUB_RUN_ID"]
            or current["path"] != WORKFLOW or current["head_sha"] != os.environ["GITHUB_SHA"]
            or current["event"] != "workflow_dispatch" or current["run_attempt"] != 1
            or (Path(root) / "data/v7_engineering_pilot_receipt.json").exists()):
        raise ValueError("one source-bound corpus-free pilot dispatch, no reopen or favorable repeat")


def install_io_guard(*, root=ROOT):
    """Accidental Python file-access guard, NOT an OS sandbox/security claim."""
    root = Path(root).resolve()
    own = root / OUT
    metadata = {root / name for name in (*PIN_FILES, PLAN)}

    def guard(event, args):
        if event != "open" or not args or isinstance(args[0], int):
            return
        try:
            raw = Path(os.fsdecode(args[0]))
            candidates = (Path(os.path.abspath(raw)), raw.resolve())
        except (TypeError, ValueError):
            return
        for path in candidates:
            try:
                rel = path.relative_to(root)
            except ValueError:
                continue
            if not rel.parts or path.is_relative_to(own):
                continue
            if (rel.parts[0] in {"Dataset", "artifacts", "models", "weights", "model_weights", "out", "tmp", ".private", "cache"}
                    or path.suffix.lower() in {".jsonl", ".safetensors", ".bin", ".pt", ".onnx", ".parquet", ".csv"}
                    or (rel.parts[0] == "data" and path not in metadata)):
                raise PermissionError("V7 corpus-free pilot refuses repository corpora, task checkpoints and other outputs")
    sys.addaudithook(guard)


def file_inventory(folder):
    folder = Path(folder)
    result = {}
    for path in sorted(folder.rglob("*")):
        if path.is_symlink():
            raise ValueError("no symlink model/output files")
        if path.is_file() and ".cache" not in path.relative_to(folder).parts:
            result[path.relative_to(folder).as_posix()] = {"sha256": sha256(path), "bytes": path.stat().st_size}
    return result


def provision(spec, folder):
    from huggingface_hub import HfApi, snapshot_download
    info = HfApi().model_info(spec["model_id"], revision=spec["revision"], files_metadata=True)
    if info.sha != spec["revision"] or getattr(info.card_data, "license", None) != spec["license"]:
        raise ValueError("immutable source SHA / explicit Apache2 model grant differs")
    snapshot_download(repo_id=spec["model_id"], revision=spec["revision"], local_dir=str(folder),
                      allow_patterns=sorted(spec["files"]))
    if file_inventory(folder) != spec["files"]:
        raise ValueError("actual paired safetensors/tokenizer/card bytes differ from preregistered source audit")
    return {"model_id": spec["model_id"], "revision": info.sha, "license": spec["license"],
            "files": file_inventory(folder), "source_is_task_checkpoint": False}


def configure_cpu(recipe):
    import numpy as np
    import torch
    previous = sorted(os.sched_getaffinity(0))
    if len(previous) < recipe["cpu_cores"]:
        raise ValueError("two actual CPU affinity slots required for the registered engineering pilot")
    os.sched_setaffinity(0, previous[:recipe["cpu_cores"]])
    random.seed(recipe["seed"])
    np.random.seed(recipe["seed"])
    torch.manual_seed(recipe["seed"])
    torch.set_num_threads(recipe["torch_threads"])
    torch.set_num_interop_threads(recipe["interop_threads"])
    torch.use_deterministic_algorithms(True)
    return {"platform": platform.platform(), "machine": platform.machine(), "processor": platform.processor(),
            "logical_cpu_count_reported": os.cpu_count(), "affinity_before": previous,
            "affinity_used": sorted(os.sched_getaffinity(0)), "torch_threads": torch.get_num_threads(),
            "torch_interop_threads": torch.get_num_interop_threads(), "torch": torch.__version__,
            "peak_rss_unit": "KiB process high-water on Linux; not incremental per-bucket memory"}


@contextmanager
def offline():
    old_connect, old_connection = socket.socket.connect, socket.create_connection
    old = {name: os.environ.get(name) for name in ("HF_HUB_OFFLINE", "TRANSFORMERS_OFFLINE")}

    def refuse(*args, **kwargs):
        raise PermissionError("V7 model pilot is offline after exact snapshot provisioning")

    socket.socket.connect = refuse
    socket.create_connection = refuse
    os.environ.update(HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1")
    try:
        yield
    finally:
        socket.socket.connect, socket.create_connection = old_connect, old_connection
        for name, value in old.items():
            if value is None:
                os.environ.pop(name, None)
            else:
                os.environ[name] = value


def load_native(folder):
    import torch
    from transformers import AutoConfig, AutoModel, AutoTokenizer
    config = AutoConfig.from_pretrained(str(folder), local_files_only=True, trust_remote_code=False)
    if config.model_type != "modernbert" or getattr(config, "auto_map", None):
        raise ValueError("native ModernBERT only; no remote code / different backbone fallback")
    config.reference_compile = False
    encoder, details = AutoModel.from_pretrained(str(folder), config=config, local_files_only=True,
        trust_remote_code=False, use_safetensors=True, attn_implementation="eager", torch_dtype=torch.float32,
        output_loading_info=True)
    if any(details.get(k) for k in ("missing_keys", "mismatched_keys", "error_msgs")):
        raise ValueError("missing/reinitialized encoder tensors are forbidden")
    if any(not k.startswith(("head.", "decoder.")) for k in details.get("unexpected_keys", [])):
        raise ValueError("unexpected non-MLM encoder tensors")
    tokenizer = AutoTokenizer.from_pretrained(str(folder), use_fast=True, local_files_only=True, trust_remote_code=False)
    if not tokenizer.is_fast or any(getattr(tokenizer, k, None) is None for k in ("pad_token_id", "cls_token_id", "sep_token_id")):
        raise ValueError("pinned native fast tokenizer and special IDs required")
    return encoder, tokenizer, details


def generated_inputs(config, shape, seed):
    """Deterministic fabricated IDs, not copied corpus examples; answer loss only."""
    import torch
    batch, length = shape
    if type(batch) is not int or type(length) is not int or batch < 1 or length < 8 or length > config.max_position_embeddings:
        raise ValueError("positive bounded engineering batch/length required")
    generator = torch.Generator().manual_seed(seed + 101 * length + batch)
    ids = torch.randint(4, config.vocab_size, (batch, length), generator=generator)
    for special in (config.pad_token_id, config.cls_token_id, config.sep_token_id):
        ids[ids == special] = 4
    mask = torch.ones_like(ids)
    middle = length // 2
    ids[:, 0] = config.cls_token_id
    ids[:, middle] = config.sep_token_id
    ids[:, -1] = config.sep_token_id
    labels = torch.full_like(ids, -100)
    labels[:, middle + 1:-1] = (torch.arange(length - middle - 2) % 5 == 0).long()
    if batch > 1:
        mask[-1, -3:] = 0
        ids[-1, -3:] = config.pad_token_id
        labels[-1, -3:] = -100
    return ids, mask, labels


def profile_backward(model, recipe):
    import torch
    from spanver.v7_token_model import masked_token_loss
    model.train()
    named = dict(model.named_parameters())
    prefixes = ("encoder.layers.0.", f"encoder.layers.{len(model.encoder.layers)-1}.", "token_head.")
    probes = {prefix: next(n for n, p in named.items() if n.startswith(prefix) and p.ndim == 2) for prefix in prefixes}
    before = {prefix: named[name].detach().flatten()[:4096].clone() for prefix, name in probes.items()}
    if not all(p.requires_grad for p in named.values()):
        raise ValueError("full native encoder, not frozen features / last-block-only verifier")
    optimizer = torch.optim.AdamW(model.parameters(), lr=recipe["lr"], weight_decay=recipe["weight_decay"], foreach=False)
    buckets, steps = [], 0
    grad_proof = None
    for shape in recipe["buckets"]:
        ids, mask, labels = generated_inputs(model.encoder.config, shape, recipe["seed"])
        timings, warmups = [], []
        for step in range(recipe["warmup_steps_per_bucket"] + recipe["measured_steps_per_bucket"]):
            optimizer.zero_grad(set_to_none=True)
            start = time.perf_counter()
            logits = model(ids, mask)
            loss = masked_token_loss(logits, labels, positive_weight=recipe["positive_weight"], gamma=recipe["gamma"])
            after_forward = time.perf_counter()
            loss.backward()
            after_backward = time.perf_counter()
            if grad_proof is None:
                grad_proof = {prefix: bool(named[name].grad is not None and torch.isfinite(named[name].grad).all()
                                     and torch.count_nonzero(named[name].grad)) for prefix, name in probes.items()}
                if not all(grad_proof.values()) or any(p.grad is None for p in named.values()):
                    raise ValueError("all full-encoder parameters and first/last block/head gradients required")
            norm = torch.nn.utils.clip_grad_norm_(model.parameters(), recipe["gradient_clip_norm"], error_if_nonfinite=True)
            optimizer.step()
            end = time.perf_counter()
            steps += 1
            entry = {"forward_loss_s": after_forward-start, "backward_s": after_backward-after_forward,
                     "clip_optimizer_s": end-after_backward, "full_step_s": end-start,
                     "loss_on_fabricated_IDs_NOT_quality": float(loss.detach()), "gradient_norm": float(norm)}
            (warmups if step < recipe["warmup_steps_per_bucket"] else timings).append(entry)
        times = [t["full_step_s"] for t in timings]
        if not times or not all(math.isfinite(v) and v > 0 for v in times):
            raise ValueError("complete actual engineering timings required")
        buckets.append({"batch": shape[0], "length": shape[1], "all_warmup_steps": warmups, "all_measured_steps": timings,
                        "mean_full_step_s": statistics.mean(times), "median_full_step_s": statistics.median(times),
                        "max_full_step_s": max(times), "padded_tokens_per_microbatch": ids.numel(),
                        "answer_labelled_tokens_per_microbatch": int((labels != -100).sum()),
                        "peak_process_rss_KiB": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss})
    changed = {prefix: not torch.equal(before[prefix], named[name].detach().flatten()[:4096]) for prefix, name in probes.items()}
    if not all(changed.values()):
        raise ValueError("first/last block and native token head must really change")
    optimizer.zero_grad(set_to_none=True)
    del optimizer
    gc.collect()
    return {"all_parameters_trainable": True, "trainable_parameter_count": sum(p.numel() for p in model.parameters()),
            "first_last_head_nonzero_finite_gradients": grad_proof, "first_last_head_parameter_probes_changed": changed,
            "optimizer_steps_total_including_warmups": steps, "buckets": buckets,
            "task_fit": False, "learned_weights_eligible_for_task_initialization": False,
            "epoch_or_dataset_throughput_claimed": False}


def make_export_graph(model):
    """Same native encoder/head; omit Python diagnostic branches from traced graph."""
    import torch

    class Graph(torch.nn.Module):
        def __init__(self):
            super().__init__()
            self.encoder = model.encoder
            self.token_head = model.token_head

        def forward(self, input_ids, attention_mask):
            hidden = self.encoder(input_ids=input_ids, attention_mask=attention_mask,
                                  output_attentions=False, output_hidden_states=False, return_dict=True).last_hidden_state
            return self.token_head(hidden)

    return Graph().eval()


def export_onnx(model, tokenizer, output, recipe):
    import numpy as np
    import onnx
    import onnxruntime as ort
    from onnxruntime.quantization import QuantType, quantize_dynamic
    import torch
    output = Path(output)
    output.mkdir(parents=True, exist_ok=False)
    fp32, int8 = output / "token-classifier.fp32.onnx", output / "token-classifier.dynamic-int8.onnx"
    graph = make_export_graph(model.eval())
    ids, mask, _ = generated_inputs(model.encoder.config, recipe["export_shape"], recipe["seed"])
    started = time.perf_counter()
    with torch.inference_mode():
        torch.onnx.export(graph, (ids, mask), str(fp32), input_names=["input_ids", "attention_mask"],
            output_names=["token_logits"], dynamic_axes={"input_ids": {0: "batch", 1: "sequence"},
            "attention_mask": {0: "batch", 1: "sequence"}, "token_logits": {0: "batch", 1: "sequence"}},
            opset_version=recipe["onnx_opset"], do_constant_folding=True, dynamo=False)
    export_time = time.perf_counter() - started
    onnx.checker.check_model(str(fp32), full_check=True)
    started = time.perf_counter()
    quantize_dynamic(str(fp32), str(int8), weight_type=QuantType.QInt8, per_channel=True,
                     op_types_to_quantize=["MatMul"], use_external_data_format=False)
    quantization_time = time.perf_counter() - started
    onnx.checker.check_model(str(int8), full_check=True)
    counts = dict(Counter(n.op_type for n in onnx.load(str(int8), load_external_data=False).graph.node))
    if counts.get("MatMulInteger", 0) < 1 or counts.get("DynamicQuantizeLinear", 0) < 1:
        raise ValueError("actual dynamic int8 matrix operators required, not a renamed fp32 file")

    def session(path):
        options = ort.SessionOptions()
        options.intra_op_num_threads = recipe["ort_intra_threads"]
        options.inter_op_num_threads = recipe["ort_inter_threads"]
        options.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_ALL
        return ort.InferenceSession(str(path), sess_options=options, providers=["CPUExecutionProvider"])

    started = time.perf_counter()
    floating = session(fp32)
    fp32_load_time = time.perf_counter() - started
    started = time.perf_counter()
    quantized = session(int8)
    int8_load_time = time.perf_counter() - started
    checks, expected_reload = [], []
    for shape in recipe["parity_shapes"]:
        ids, mask, _ = generated_inputs(model.encoder.config, shape, recipe["seed"])
        values = {"input_ids": ids.numpy(), "attention_mask": mask.numpy()}
        with torch.inference_mode():
            reference = model(ids, mask).numpy()
        actual = floating.run(None, values)[0]
        q = quantized.run(None, values)[0]
        if (actual.shape != (*shape, 2) or q.shape != actual.shape or not np.isfinite(q).all()
                or not np.allclose(reference, actual, atol=recipe["onnx_fp32_atol"], rtol=recipe["onnx_fp32_rtol"])):
            raise ValueError("native-to-ONNX fp32 parity/shape/finite dynamic int8 check failed")
        expected_reload.append((values, q))
        for _ in range(recipe["inference_warmups"]):
            quantized.run(None, values)
        times = []
        for _ in range(recipe["inference_repeats"]):
            start = time.perf_counter()
            quantized.run(None, values)
            times.append(time.perf_counter()-start)
        p = torch.from_numpy(actual).softmax(-1).numpy()
        pq = torch.from_numpy(q).softmax(-1).numpy()
        checks.append({"batch": shape[0], "length": shape[1], "fp32_max_abs_logit_delta": float(np.max(np.abs(reference-actual))),
                       "int8_max_abs_logit_delta": float(np.max(np.abs(actual-q))),
                       "int8_max_abs_probability_delta": float(np.max(np.abs(p-pq))),
                       "all_ORT_int8_forward_only_s": times, "contract_speed_gate": False})
    del floating, quantized
    gc.collect()
    restored = session(int8)
    if any(not np.array_equal(restored.run(None, values)[0], expected) for values, expected in expected_reload):
        raise ValueError("separate offline int8 ORT session must reproduce all registered shapes exactly")
    del restored
    tokenizer.save_pretrained(str(output))
    model.encoder.config.save_pretrained(str(output))
    files = file_inventory(output)
    size = files[int8.name]["bytes"]
    return {"export_completed": True, "native_fp32_parity_pass": True, "int8_offline_reload_exact": True,
            "export_wall_s": export_time, "quantization_wall_s": quantization_time,
            "fp32_session_load_s_NOT_contract_cold": fp32_load_time,
            "int8_session_load_s_NOT_contract_cold": int8_load_time,
            "files": files, "int8_operators": counts, "parity_and_forward_only_timings": checks,
            "standalone_int8_weight_bytes": size, "standalone_budget_met": size <= recipe["standalone_weight_budget_bytes"],
            "ensemble_budget_certified": False, "quality_preservation_measured": False,
            "full_tokenization_retrieval_decoder_cold_speed_gate_measured": False,
            "onnx": onnx.__version__, "onnxruntime": ort.__version__}


def run_pilot(slot):
    context("pilot")
    p = load_plan()
    sole_dispatch(p)
    if slot not in MODELS:
        raise ValueError("one of the two registered immutable models required")
    install_io_guard()
    out = ROOT / OUT / slot
    if out.is_symlink() or any(parent.is_symlink() for parent in out.parents):
        raise ValueError("fresh regular pilot directory required")
    out.mkdir(parents=True, exist_ok=False)
    r = {"schema": "v7-engineering-pilot-model-v1", "registration": p["registration"], "slot": slot,
         "provenance": provenance(), "plan_sha256": sha256(ROOT / PLAN), "all_pass": False,
         "execution_complete": False, "corpora_opened": False, "task_training_performed": False,
         "task_quality_measured": False, "VAL_or_held_opened": False, "contract_speed_gate_measured": False,
         "runtime_promoted": False, "pilot_weights_used_for_task": False}
    write_json(out / "intent.json", r)
    phase = "exact pretrained provisioning"
    try:
        os.environ["HF_HOME"] = str(out / "hub-cache")
        os.environ["XDG_CACHE_HOME"] = str(out / "system-cache")
        r["source"] = provision(p["models"][slot], out / "pretrained")
        phase = "two-core CPU configuration and strict native load"
        r["cpu"] = configure_cpu(p["recipe"])
        with offline():
            from spanver.v7_token_model import build_token_classifier
            encoder, tokenizer, r["loading_info"] = load_native(out / "pretrained")
            model = build_token_classifier(encoder)
            phase = "full encoder answer-only backward on fabricated IDs"
            r["backward"] = profile_backward(model, p["recipe"])
            write_json(out / "backward.json", r["backward"])
            phase = "real dynamic-shape fp32 and dynamic-int8 ONNX export/reload"
            r["export"] = export_onnx(model, tokenizer, out / "exports", p["recipe"])
        r["execution_complete"] = True
        r["all_pass"] = r["export"]["standalone_budget_met"]
    except Exception as error:
        r["failure"] = {"phase": phase, "exception_type": type(error).__name__, "message": str(error),
                        "traceback": traceback.format_exc()[-14000:], "task_quality_inferred_from_technical_failure": False}
    finally:
        r["peak_process_rss_KiB"] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        write_json(out / "report.json", r)
    return r


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stage", choices=("guard", "pilot"), required=True)
    parser.add_argument("--slot", choices=sorted(MODELS))
    args = parser.parse_args()
    if args.stage == "guard":
        stage = os.environ.get("SPANVER_V7_PILOT_STAGE")
        context(stage)
        p = load_plan()
        if stage == "pilot":
            sole_dispatch(p)
        print("Exact corpus-free engineering scope; no task/VAL/held or speed acceptance")
    elif not args.slot:
        raise ValueError("explicit fixed model slot required")
    elif not run_pilot(args.slot)["all_pass"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
