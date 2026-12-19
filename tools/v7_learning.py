# SPDX-License-Identifier: MIT
# Original V7 task orchestration; see LICENSE-V7 and docs/reports/v7-learning-cycles.md.
"""Manual-CI small-model task cycles using the already accepted V7 components.

No research/admission waiting stage, new training engine, VAL, held, old task
weights, or product promotion. The first two arms share one genuine encoder
fit: native token CE/focal, and an explicitly FIXED equal lexical/token blend.
Prepared full-epoch profiles also compare C-only span postprocessing.
Existing recipes keep fixed blends and an UNEXECUTED proposed inner DAG.
Explicit opt-in inner-OOF recipes execute3A-only fits/base plus A refit and
meta, gated on completed diagnostics; no in-sample/pooled-outer stacking.
"""
from collections import OrderedDict
import gc
import gzip
import hashlib
import json
import math
import os
from pathlib import Path
import subprocess
import time
import zipfile

from spanver.v7_inputs import canonical, decode_gold, digest, isolate_fit, nested_graph, opaque_isolation, strict_json
from tools.auto_v6_evidence import gh, regular
from tools.protocol_common import _append_access_record, provenance, sha256, write_json
from tools.v7_checkpoint import append_fit_event, save_checkpoint, load_checkpoint
from tools.v7_train_inputs import GOLD_CONTRACT, GOLD_SOURCE, _read_gold_bytes, authenticate_source
from tools.v7_learning_recipes import SEED, recipe_for, arm_specs, gold_phases

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "out/v7-learning"
ITERATION = os.environ.get("SPANVER_V7_CYCLE", "small-ce-001")
GENERATION_RECEIPT = "data/v7_learning_generation_receipt.json"
GENERATION_REPORT = "docs/reports/v7-evidence/learning-generation-10k.json"
MODEL_AUDIT = "data/v7_engineering_pilot_002_plan.json"
SYNTHETIC_SOURCES = {
    10008: {"receipt": GENERATION_RECEIPT, "report": GENERATION_REPORT,
            "artifact": "v7-synthetic-10k", "member": "synthetic_train.jsonl"},
    20016: {"receipt": "data/v7_learning_extension_receipt.json",
            "report": "docs/reports/v7-evidence/learning-generation-20k.json",
            "artifact": "v7-synthetic-20k", "member": "synthetic_train_20016.jsonl"},
}
RECIPE = recipe_for(ITERATION)
ARM_SPECS = arm_specs(RECIPE)
ARMS = tuple(ARM_SPECS)
# An empty endpoint remains available even when fp32 sigmoid rounds to exactly1.
THRESHOLDS = tuple(i / 100 for i in range(101)) + (None,)


def read(path):
    return strict_json(regular(path).read_bytes())


def source_inventory():
    from tools.v7_train import source_files
    paths = set(source_files()) | {"tools/v7_learning.py", "spanver/lexical_v6.py", "spanver/fresh_ranker.py",
        "spanver/claims.py", "spanver/claim_evidence.py", "spanver/ranker.py", "spanver/module.py",
        "spanver/precision.py", "spanver/local_ranker.py", "spanver/exact_forests.py",
        "tools/levers_learning_v6.py", "tools/train_detector_ranker.py", "tools/v7_engineering_pilot.py",
        "tools/bootstrap_v6.py", GENERATION_RECEIPT, GENERATION_REPORT, MODEL_AUDIT,
        "data/protected_fingerprints.json", "tools/protocol_common.py", "tools/auto_v6_evidence.py",
        "tools/stage1_evidence.py", "requirements-train-lexical.txt", "requirements-ci.txt",
        ".github/workflows/v7-pilot-log-diagnostic.yml", "LICENSE-V7",
        "tools/v7_learning_recipes.py", "spanver/v7_decoding.py", "tests/test_v7_learning.py",
        "tests/test_v7_decoding.py", "tests/test_v7_learning_recipes.py",
        "spanver/v7_stacking.py", "tests/test_v7_stacking.py",
        "tools/v7_wave2_recipes.py", "tools/v7_runtime_continuation.py",
        "tools/v7_wave2.py", "spanver/v7_goldstyle.py", "spanver/v7_candidate_stacking.py",
        "tests/test_v7_wave2.py", "tests/test_v7_runtime_continuation.py",
        ".github/workflows/v7-wave2.yml", "data/v7_learning_wave2_001_plan.json",
        "spanver/v7_span_style.py", "tools/v7_wave2_recovery.py", "data/v7_learning_wave2_002_plan.json",
        "data/v7_learning_wave2_003_plan.json", "data/v7_learning_wave2_004_plan.json",
        "data/v7_learning_wave2_003_pre_restore_failure_receipt.json",
        "docs/reports/v7-evidence/learning-wave2-003/recovery-002-section1-failure.json",
        "data/v7_learning_wave2_002_zero_IO_failure_receipt.json",
        "docs/reports/v7-evidence/learning-wave2-002/recovery-001-authored-tests-failure.json",
        "tools/v7_wave2_handoff_diagnostic.py", "tests/test_v7_wave2_handoff_diagnostic.py",
        "tests/test_v7_wave2_recovery.py", "tests/test_v7_clause_decoding.py", "tests/test_v7_goldstyle_histogram.py",
        "data/v7_learning_wave2_001_prefix_receipt.json", "data/v7_learning_wave2_001_handoff_diagnostic_receipt.json",
        "docs/reports/v7-evidence/learning-wave2-001/shared-section-0.json",
        "docs/reports/v7-evidence/learning-wave2-001/handoff-diagnostic.json",
        "tools/data_quality.py", "tools/v7_prepare_synthetic.py",
        "tests/v7_authored_training.py", "tests/test_v7_fit_engine.py", "tests/test_v7_checkpoint.py",
        "tests/conftest.py", "tests/isolation/unit_data_guard.py", "tests/isolation/sitecustomize.py",
        "tools/v7_diagnostics.py", "tests/test_v7_diagnostics.py",
        "data/stage1_tradeoff_receipt.json", "docs/reports/stage1-evidence/tradeoff.json",
        "data/v7_learning_extension_receipt.json", "docs/reports/v7-evidence/learning-generation-20k.json",
        "data/v7_learning_shared_pretrain_001.json", "docs/reports/v7-evidence/learning-small-ce-001/pretrain.json"}
    if RECIPE.get("require_completed_diagnostics"):
        # Receipt/report hashes bind this later fit to the actual completed
        # diagnosis, not just to the existence of dispatch/status metadata.
        paths.update({"data/v7_learning_diagnostic_001_receipt.json",
            "docs/reports/v7-evidence/learning-diagnostic-001/synthetic-dev.json",
            "docs/reports/v7-evidence/learning-diagnostic-001/gold-OOF.json",
            "data/v7_learning_wave1_001_receipt.json"})
    return {name: sha256(ROOT / name) for name in sorted(paths)}


def generation_source(pairs=10008):
    """Reuse one exact existing10k/20k CI source; never regenerate on fit."""
    spec = SYNTHETIC_SOURCES[pairs]
    receipt = read(ROOT / spec["receipt"])
    report = read(ROOT / spec["report"])
    run = gh(f"actions/runs/{receipt['run_id']}")
    artifact_spec = next(a for a in receipt["all_artifacts"] if a["name"] == spec["artifact"])
    artifact = gh(f"actions/artifacts/{artifact_spec['id']}")
    if (sha256(ROOT / spec["report"]) != receipt["report_sha256"]
            or run["head_sha"] != receipt["head_sha"] or run["conclusion"] != "success"
            or run["status"] != "completed" or run["run_attempt"] != 1
            or run["event"] != "workflow_dispatch" or run["head_branch"] != "arena/a09b0669-smarty-chumkov"
            or run["path"] != ".github/workflows/v7-pilot-log-diagnostic.yml"
            or artifact["digest"] != artifact_spec["digest"] or artifact["expired"]
            or artifact["workflow_run"]["id"] != run["id"]
            or artifact["workflow_run"]["head_sha"] != run["head_sha"]):
        raise ValueError("pinned successful synthetic generation source differs")
    return receipt, report, artifact


def load_gold(directory):
    """Open only registry/gold-qc.json from the approved TRAIN ZIP, once.

    The historical no-fit admission controller is intentionally NOT called:
    the user now authorizes the curriculum. Its accepted byte reader is reused
    with an accurate operation/reason; no broad legacy dataset grant is made.
    """
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    journal = directory / "gold-access.jsonl"
    source = authenticate_source()
    _append_access_record(journal, {"phase": "artifact_intent_before_download", **provenance(),
        "operation": "v7-user-authorized-synthetic-gold-curriculum", "source": source,
        "member": "registry/gold-qc.json", "other_TRAIN_members_to_be_parsed": False,
        "VAL_or_held_to_be_opened": False, "source_sha256": source_inventory()})
    archive = directory / "approved-TRAIN.zip"
    with archive.open("xb") as handle:
        subprocess.run(["gh", "api", f"repos/Igorr112323/Smarty_Chumkov/actions/artifacts/{GOLD_SOURCE['artifact_id']}/zip"],
                       stdout=handle, check=True)
    path = directory / "registry/gold-qc.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(archive) as packet:
        entries = [i for i in packet.infolist() if i.filename == "registry/gold-qc.json"]
        if len(entries) != 1 or entries[0].file_size != GOLD_CONTRACT["bytes"]:
            raise ValueError("one exact approved TRAIN member required")
        # No extractall(), no decoding/hash pass on sibling TRAIN packets.
        with packet.open(entries[0]) as incoming, path.open("xb") as target:
            raw = incoming.read(GOLD_CONTRACT["bytes"] + 1)
            target.write(raw)
    del raw
    archive.unlink()  # Transport ZIP is not a new corpus artifact.
    raw = _read_gold_bytes(path, journal, source_pins=source_inventory(),
        reason="User-directed V7 synthetic->gold551->OOF cycle; TRAIN only, VAL/held closed",
        operation="v7-gold551-curriculum-and-disjoint-OOF-read")
    gold, qc = decode_gold(raw, GOLD_CONTRACT)
    isolation = opaque_isolation(gold, read(ROOT / "data/protected_fingerprints.json"))
    aggregate_qc = {key: value for key, value in qc.items() if key not in {"examples", "repeated_pair_ids"}}
    return gold, {"source": source, "contract": GOLD_CONTRACT, "QC": aggregate_qc, "isolation": isolation}


def load_synthetic(directory, *, download, pairs=None):
    pairs = RECIPE["synthetic_train_pairs"] if pairs is None else pairs
    spec = SYNTHETIC_SOURCES[pairs]
    receipt, report, artifact = generation_source(pairs)
    directory = Path(directory)
    _append_access_record(OUT / "input-access.jsonl", {"phase": "synthetic_intent", **provenance(),
        "generation_run_id": receipt["run_id"], "artifact_id": artifact["id"],
        "member": spec["member"], "expected_pairs": pairs,
        "expected_sha256": report["outputs"][spec["member"]]["sha256"]})
    if download:
        subprocess.run(["gh", "run", "download", str(receipt["run_id"]), "--name", artifact["name"],
                        "--dir", str(directory)], check=True)
    path = regular(directory / spec["member"])
    expected = report["outputs"][path.name]
    if sha256(path) != expected["sha256"] or path.stat().st_size != expected["bytes"]:
        raise ValueError("unchanged pinned generated TRAIN bytes required")
    with path.open(encoding="utf-8") as handle:
        rows = [strict_json(line) for line in handle if line.strip()]
    reported_pairs = report["counts"]["pairs_by_role"]["train"] if pairs == 10008 else report["total_train_pairs"]
    if len(rows) != pairs or reported_pairs != pairs or any(r["split"] != "train" for r in rows):
        raise ValueError("complete generated TRAIN role required")
    return rows, report


def expand():
    """A real data-volume extension, NOT a rerun/replacement of the first10k."""
    from spanver import v7_synthetic as synthetic_generator
    from tools.v7_prepare_synthetic import _jsonl, check_opaque_isolation
    from tools.data_quality import inspect_strict, split_integrity
    directory = OUT / "expanded-generation"
    directory.mkdir(parents=True, exist_ok=False)
    started = provenance()
    _append_access_record(directory / "generation-access.jsonl", {"phase": "intent_before_extension", **started,
        "original_10k_and_dev_must_remain_unchanged": True, "extra_worlds": 834})
    train, original = load_synthetic(OUT / "generation", download=True, pairs=10008)
    dev_path = regular(OUT / "generation/synthetic_dev.jsonl")
    expected = original["outputs"][dev_path.name]
    if sha256(dev_path) != expected["sha256"] or dev_path.stat().st_size != expected["bytes"]:
        raise ValueError("unchanged original synthetic-development role required")
    with dev_path.open(encoding="utf-8") as handle:
        development = [strict_json(line) for line in handle if line.strip()]
    first_index = max(r["provenance"]["world_index"] for r in train + development) + 1
    extra = [r for i in range(first_index, first_index + 834)
             for r in synthetic_generator.world_pairs(SEED, i, split="train")]
    expanded = train + extra
    constructed = synthetic_generator.validate_collection(expanded + development, expected_worlds=1752)
    qc = {"train": inspect_strict(expanded), "synthetic_dev": inspect_strict(development)}
    split = split_integrity({"train": expanded, "synthetic_dev": development})
    isolation = check_opaque_isolation(expanded + development, read(ROOT / "data/protected_fingerprints.json"))
    if len(expanded) != 20016 or len(development) != 1008 or not split["ok"] or not all(q["ok"] for q in qc.values()):
        raise ValueError("full extension/role/coordinate checks failed; no repair or changed development membership")
    path = directory / "synthetic_train_20016.jsonl"
    _jsonl(path, expanded)
    with path.open("rb") as handle:
        prefix_sha = hashlib.sha256(handle.read(original["outputs"]["synthetic_train.jsonl"]["bytes"])).hexdigest()
    if prefix_sha != original["outputs"]["synthetic_train.jsonl"]["sha256"]:
        raise ValueError("original10008 byte prefix must stay unchanged")
    write_json(directory / "structural-QC.json", {"constructed": constructed, "repository": qc,
        "split_integrity": split, "opaque_isolation": isolation})
    blind, key = synthetic_generator.sample_packet(extra)
    _jsonl(directory / "extension-semantic-review-blind.jsonl", blind)
    _jsonl(directory / "extension-semantic-review-key.jsonl", key)
    names = ["synthetic_train_20016.jsonl", "structural-QC.json", "extension-semantic-review-blind.jsonl", "extension-semantic-review-key.jsonl"]
    report = {"schema": "v7-learning-generation-extension-v1", "provenance": provenance(),
        "generation_started_utc": started["created_utc"], "source_sha256": source_inventory(),
        "original_generation_run_id": int(original["provenance"]["run_id"]), "original_train_pairs": len(train),
        "new_train_pairs": len(extra), "total_train_pairs": len(expanded), "unchanged_synthetic_dev_pairs": len(development),
        "total_worlds_including_development": constructed["source_worlds"], "total_spans_including_development": constructed["spans"],
        "span_types_including_development": constructed["span_types"], "extension_review_pairs": len(blind),
        "original_10008_byte_prefix_unchanged": True, "synthetic_development_membership_unchanged": True,
        "outputs": {name: {"bytes": (directory / name).stat().st_size, "sha256": sha256(directory / name)} for name in names},
        "structural_and_constructed_truth_QC_pass": True, "semantic_review_completed": False,
        "universal_semantic_zero_noise_proven": False, "existing_non_V7_corpora_opened": False,
        "original_generated_synthetic_inputs_opened": True,
        "pretrained_models_opened": False, "training_performed": False, "VAL_or_held_opened": False,
        "first_training_clock_still_uses_original_generation": True,
        "first_CE_recipe_still_uses_original_10k_so_volume_is_separate_hypothesis": True, "all_pass": True}
    write_json(directory / "generation-extension.json", report)
    public(report, "generation-extension")
    print(json.dumps({"actual_total_train_pairs": len(expanded), "extra_pairs": len(extra),
                      "unchanged_synthetic_development_pairs": len(development)}), flush=True)
    return report


class Encoded:
    """Bounded plan cache; actual token/label matrices stay in the CI artifact."""
    def __init__(self, rows, tokenizer, directory):
        self.rows = {r["pair_id"]: r for r in rows}
        if len(self.rows) != len(rows):
            raise ValueError("unique admitted row IDs required")
        self.tokenizer, self.cache, self.written = tokenizer, OrderedDict(), set()
        self.path = Path(directory) / "encoded-inputs.jsonl.gz"
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def __call__(self, pid):
        if pid in self.cache:
            self.cache.move_to_end(pid)
            return self.cache[pid]
        import torch
        from spanver.v7_token_labels import answer_labels
        from spanver.v7_windows import native_pair_streams, build_window_plan
        row = self.rows[pid]
        context, answer, cls, sep = native_pair_streams(self.tokenizer, row["document_text"], row["model_output"])
        plan = build_window_plan(context, answer, cls_id=cls, sep_id=sep, **RECIPE["window"])
        labels = answer_labels(row["model_output"], answer.offsets, [1] * len(answer.ids),
                               [1] * len(answer.ids), row["spans"])["labels"]
        if pid not in self.written:
            with gzip.open(self.path, "ab") as handle:
                handle.write(canonical({"pair_id": pid, "input_sha256": digest([context.text, answer.text]),
                    "context_ids": list(context.ids), "context_offsets": list(context.offsets),
                    "answer_ids": list(answer.ids), "answer_offsets": list(answer.offsets),
                    "labels": labels, "window_accounting": plan.audit()}) + b"\n")
            self.written.add(pid)
        result = (plan, torch.tensor(labels, dtype=torch.long))
        self.cache[pid] = result
        if len(self.cache) > 32:
            self.cache.popitem(last=False)
        return result


def tensor_sha(values):
    result = hashlib.sha256()
    for name, tensor in sorted(values.items()):
        result.update(canonical([name, str(tensor.dtype), list(tensor.shape)]))
        result.update(tensor.detach().cpu().contiguous().numpy().tobytes())
    return result.hexdigest()


def fit(model, encoded, phases, node, directory, *, seconds, input_identity, checkpoint,
        resume_from=None, max_new_updates=None, progress=None, source_transition=None):
    import torch
    from spanver.v7_fit_engine import MILFitEngine, build_schedule
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=False)
    model.train()
    write_json(directory / "membership.json", {"node": node, "phases": phases})
    batches, schedule = build_schedule(phases, effective_batch_size=RECIPE["effective_batch_size"], seed=SEED)
    # ONLY this fit's gold and synthetic members affect class weighting.
    positive = negative = 0.
    for phase in phases:
        for member in phase["members"]:
            _, labels = encoded(member["pair_id"])
            n = int((labels != -100).sum())
            positive += phase["epochs"] * member["weight"] * int((labels == 1).sum()) / n
            negative += phase["epochs"] * member["weight"] * int((labels == 0).sum()) / n
    if not positive or not negative:
        raise ValueError("both fit-local token classes required")
    positive_weight = min(20., max(1., negative / positive))
    initial_sha = tensor_sha(model.state_dict())
    probe_names = [next(n for n, p in model.named_parameters() if n.startswith(prefix) and p.ndim == 2)
                   for prefix in ("encoder.layers.0.", f"encoder.layers.{len(model.encoder.layers)-1}.", "token_head.")]
    before = {n: tensor_sha({n: dict(model.named_parameters())[n]}) for n in probe_names}
    spec = read(ROOT / MODEL_AUDIT)["models"]["small"]
    binding = {"numerical_plan_sha256": digest(RECIPE), "source_inventory_sha256": digest(source_inventory()),
        "initial_model_sha256": initial_sha, "tokenizer_sha256": digest({k: v for k, v in spec["files"].items()
            if k.startswith(("tokenizer", "special_tokens"))}), "data_admission_sha256": digest(input_identity),
        "fit_membership_sha256": digest(phases), "graph_node_sha256": digest(node)}
    def fresh_engine():
        optimizer = torch.optim.AdamW([
            {"params": list(model.encoder.parameters()), "lr": RECIPE["encoder_lr"]},
            {"params": list(model.token_head.parameters()), "lr": RECIPE["token_head_lr"]}],
            weight_decay=RECIPE["weight_decay"], foreach=False, fused=False, capturable=False, differentiable=False)
        warmup = max(1, math.ceil(len(batches) * .05))
        scheduler = torch.optim.lr_scheduler.SequentialLR(optimizer, schedulers=[
            torch.optim.lr_scheduler.LinearLR(optimizer, start_factor=.1, end_factor=1., total_iters=warmup),
            torch.optim.lr_scheduler.LinearLR(optimizer, start_factor=1., end_factor=.1,
                                              total_iters=max(1, len(batches) - warmup))], milestones=[warmup])
        return MILFitEngine(model, optimizer, scheduler, phases, effective_batch_size=RECIPE["effective_batch_size"],
            seed=SEED, binding=binding, gamma=RECIPE["gamma"], positive_weight=positive_weight, max_grad_norm=RECIPE["max_grad_norm"])
    engine = fresh_engine()
    inherited_consumed, inherited_seconds, cross_job = {}, 0., []
    if resume_from is not None:
        # Caller authenticates exact CI parent artifact/report/manifest first.
        from tools.v7_runtime_continuation import resume as resume_runtime
        parent_report = resume_from["fit_report"]
        if parent_report["schedule"] != schedule:
            raise ValueError("continuation must retain complete source/data/schedule/model binding")
        from tools.v7_runtime_continuation import validate_binding_transition
        validate_binding_transition(parent_report["binding"],binding,source_transition)
        path = Path(resume_from["consumed_path"])
        if sha256(path) != parent_report["consumed_file_sha256"]:
            raise ValueError("authenticated parent consumed-ID bytes differ")
        inherited_consumed = read(path)
        if digest(inherited_consumed) != parent_report["consumed_identity_sha256"]:
            raise ValueError("parent consumed identity differs")
        continuation = resume_runtime(engine, resume_from["checkpoint_directory"],
            expected_manifest_sha256=parent_report["checkpoint"]["manifest_sha256"],
            expected_parent_signature_sha256=parent_report["checkpoint"]["manifest"]["signature_sha256"],
            source_transition=source_transition)
        if engine.cursor != parent_report["optimizer_updates"]:
            raise ValueError("parent report and restored committed cursor differ")
        expected_consumed = {m.pair_id: m.source for b in batches[:engine.cursor] for m in b.members}
        if inherited_consumed != expected_consumed:
            engine.abort()
            raise ValueError("consumed identity/source ledger must equal exact restored schedule prefix")
        cross_job = parent_report.get("cross_job_continuations", []) + [continuation]
        inherited_seconds = parent_report["training_seconds"]
        before = {n: tensor_sha({n: dict(model.named_parameters())[n]}) for n in probe_names}
        append_fit_event(directory / "fit-journal.jsonl", {"phase": "cross_job_resumed_committed_state",
            "created_utc": provenance()["created_utc"], **continuation})
    start_cursor = engine.cursor
    if max_new_updates is not None and (type(max_new_updates) is not int or max_new_updates < 1):
        raise ValueError("positive explicit section update budget required")
    section_end = len(batches) if max_new_updates is None else min(len(batches), start_cursor + max_new_updates)
    limit = RECIPE["pretrain_max_updates"] if node["name"] == "synthetic-pretrain" else RECIPE["gold_max_updates"]
    resume_boundary = min(128, max(1, limit // 2)) if limit else 128
    continuations = []
    first_intent = []
    def journal(event):
        stamp = provenance()["created_utc"]
        append_fit_event(directory / "fit-journal.jsonl", {"created_utc": stamp, **event})
        if not first_intent and event["phase"] == "batch_intent":
            first_intent.append(stamp)
    start, consumed, last = time.monotonic(), dict(inherited_consumed), None
    while engine.cursor < section_end:
        if (limit is not None and engine.cursor >= limit) or (seconds is not None and engine.cursor and time.monotonic() - start >= seconds):
            break
        batch = engine.next_batch()
        examples = [(m.pair_id, *encoded(m.pair_id)) for m in batch.members]
        last = engine.step(examples, journal=journal)
        consumed.update({m.pair_id: m.source for m in batch.members})
        if checkpoint and engine.cursor == resume_boundary and engine.cursor < len(batches):
            # Accepted manifest-last save + authenticated weights_only restore;
            # fresh optimizer/scheduler object, SAME model reference and host.
            # Every model/AdamW/scheduler/RNG/cursor tensor is restored, not reset.
            parent = save_checkpoint(engine, directory / f"resume-at-{engine.cursor}")
            parent_cursor, parent_signature = engine.cursor, engine.signature_sha256
            engine.abort()
            del engine
            gc.collect()
            engine = fresh_engine()
            load_checkpoint(engine, directory / f"resume-at-{parent_cursor}",
                            expected_manifest_sha256=parent["manifest_sha256"])
            continuations.append({"next_batch": parent_cursor, "manifest_sha256": parent["manifest_sha256"],
                "same_signature_after_restore": engine.signature_sha256 == parent_signature,
                "restored_next_batch": engine.cursor, "same_runner": True})
            append_fit_event(directory / "fit-journal.jsonl", {"phase": "resumed_from_committed_checkpoint",
                "created_utc": provenance()["created_utc"], **continuations[-1]})
        if progress is not None and (engine.cursor == start_cursor + 1 or engine.cursor % 250 == 0 or engine.cursor == section_end):
            progress({"optimizer_updates": engine.cursor, "scheduled_updates": len(batches),
                "section_start_batch": start_cursor, "section_target_batch": section_end,
                "committed_counts": last["committed_counts"], "section_training_seconds": time.monotonic() - start,
                "previous_sections_training_seconds": inherited_seconds})
        if engine.cursor == 1 or engine.cursor % 25 == 0 or engine.cursor == len(batches):
            print(json.dumps({"node": node["name"], "update": engine.cursor, "scheduled_updates": len(batches),
                "actual_pairs": last["committed_counts"]["pairs"], "loss": last["weighted_pair_loss"],
                "training_seconds": time.monotonic() - start}), flush=True)
    if last is None:
        raise ValueError("no committed DL batch; no task number may be claimed")
    elapsed = time.monotonic() - start
    after = {n: tensor_sha({n: dict(model.named_parameters())[n]}) for n in probe_names}
    if any(before[n] == after[n] for n in before):
        raise ValueError("first/last encoder blocks and token head must genuinely change")
    saved = save_checkpoint(engine, directory / "checkpoint") if checkpoint else None
    completed_epochs = {}
    for phase in phases:
        completed_epochs[phase["phase"]] = sum(
            all(i < engine.cursor for i, batch in enumerate(batches) if batch.phase == phase["phase"] and batch.epoch == epoch)
            for epoch in range(phase["epochs"]))
    report = {"node": node, "provenance": provenance(), "recipe": RECIPE, "binding": binding,
        "completed_epochs_by_phase": completed_epochs,
        "schedule": schedule, "optimizer_updates": engine.cursor, "complete_schedule": engine.cursor == len(batches),
        "first_batch_intent_utc": first_intent[0],
        "fit_global_first_batch_intent_utc": (parent_report.get("fit_global_first_batch_intent_utc", parent_report["first_batch_intent_utc"])
            if resume_from is not None else first_intent[0]),
        "training_seconds": inherited_seconds + elapsed,
        "this_section_training_seconds": elapsed, "section_start_batch": start_cursor,
        "section_end_batch": engine.cursor, "section_budget_updates": max_new_updates,
        "section_budget_completed": engine.cursor == section_end,
        "cross_job_continuations": cross_job,
        "explicit_max_optimizer_updates": limit, "checkpoint_continuations": continuations,
        "consumed_unique_gold_pairs": sum(s == "gold" for s in consumed.values()),
        "consumed_unique_synthetic_pairs": sum(s == "synthetic" for s in consumed.values()),
        "committed_counts": last["committed_counts"], "positive_weight": positive_weight,
        "class_weight_fit_mass": {"positive": positive, "negative": negative},
        "initial_model_sha256": initial_sha, "final_model_sha256": tensor_sha(model.state_dict()),
        "encoder_and_head_probe_changes": {n: {"before": before[n], "after": after[n]} for n in before},
        "all_parameters_trainable": all(p.requires_grad for p in model.parameters()), "checkpoint": saved,
        "checkpoint_selection_on_gold_or_VAL": False, "consumed_identity_sha256": digest(consumed)}
    write_json(directory / "consumed-ids.json", consumed)
    report["consumed_file_sha256"] = sha256(directory / "consumed-ids.json")
    write_json(directory / "fit.json", report)
    del engine, batches
    gc.collect()
    return report


def provision_small():
    from tools.v7_engineering_pilot import configure_cpu, provision, load_native
    from spanver.v7_token_model import build_token_classifier
    configure_cpu(RECIPE["CPU"])
    spec = read(ROOT / MODEL_AUDIT)["models"]["small"]
    folder = OUT / "upstream-small"
    identity = provision(spec, folder)
    encoder, tokenizer, loading = load_native(folder)
    return build_token_classifier(encoder).train(), tokenizer, {"source": identity, "loading": loading}


def shared_pretrain_source(*, reference_path=None):
    """Exact existing artifact authentication; no new admission stage or fit.

    Source CE fit excluded ALL gold551 labels; current gold/folds are still
    independently authenticated in each consumer. No local/legacy weights and
    no arbitrary external run input are admitted by this task-specific reuse.
    """
    # Frozen diagnostics may name the same pinned receipt explicitly; training
    # consumers keep their existing recipe-selected behavior unchanged.
    reference = read(ROOT / (reference_path or RECIPE["shared_pretrain_receipt"]))
    source, expected = reference["run"], reference["artifact"]
    run = gh(f"actions/runs/{source['id']}")
    artifact = gh(f"actions/artifacts/{expected['id']}")
    if (any(run[k] != source[k] for k in ("id", "head_sha", "head_branch", "path", "run_attempt", "event"))
            or run["status"] != "completed" or run["conclusion"] != "success"
            or artifact["digest"] != expected["digest"] or artifact["expired"]
            or artifact["workflow_run"]["id"] != source["id"]
            or artifact["workflow_run"]["head_sha"] != source["head_sha"]):
        raise ValueError("exact successful shared synthetic artifact differs")
    pre = read(ROOT / reference["report_path"])
    if (digest(pre) != reference["report_canonical_sha256"]
            or pre["model_file"] != reference["model_file"] or pre["gold_labels_used_for_synthetic_fit"] is not False
            or pre["VAL_or_held_opened"] is not False or pre["inputs"]["gold"]["contract"] != GOLD_CONTRACT
            or pre["generated_train_pairs"] != RECIPE["synthetic_train_pairs"]
            or any(pre["recipe"][k] != RECIPE[k] for k in ("model", "seed", "window", "effective_batch_size"))
            or pre["recipe"]["gamma"] != 0.):
        raise ValueError("pinned synthetic-only CE initialization or gold-exclusion contract differs")
    return reference


def verified_pretrain():
    pre = read(OUT / "pretrain/pretrain.json")
    if RECIPE.get("shared_pretrain_receipt"):
        reference = shared_pretrain_source()
        if digest(pre) != reference["report_canonical_sha256"]:
            raise ValueError("downloaded shared pretrain report differs from authenticated upstream aggregate")
    elif (pre["provenance"]["run_id"] != os.environ["GITHUB_RUN_ID"]
            or pre["provenance"]["sha"] != os.environ["GITHUB_SHA"] or pre["recipe"] != RECIPE):
        raise ValueError("same-run authenticated synthetic-only initial task state required")
    if sha256(OUT / "pretrain/model.safetensors") != pre["model_file"]["sha256"]:
        raise ValueError("exact initial model asset SHA required")
    return pre


def reuse_pretrain():
    directory = OUT / "pretrain"
    directory.mkdir(parents=True, exist_ok=False)
    reference = shared_pretrain_source()
    report = {"schema": "v7-learning-pretrain-reuse-v1", "iteration": ITERATION, "provenance": provenance(),
        "source_sha256": source_inventory(), "recipe": RECIPE, "shared_source": reference,
        "pretrain_fit_performed_in_this_run": False, "new_synthetic_optimizer_updates": 0,
        "upstream_actual_synthetic_updates": reference["actual_fit"]["optimizer_updates"],
        "upstream_actual_synthetic_unique": reference["actual_fit"]["consumed_unique_synthetic_pairs"],
        "consumers_download_exact_upstream_artifact_in_CI": True,
        "fresh_gold_optimizer_per_fold": True, "optimizer_resume_across_runners_claimed": False,
        "VAL_or_held_opened": False, "all_pass": True}
    write_json(directory / "shared-pretrain-reference.json", report)
    public(report, "pretrain-reuse")
    print(json.dumps({"shared_pretrain_run": reference["run"]["id"], "artifact_id": reference["artifact"]["id"],
        "synthetic_updates_reused": reference["actual_fit"]["optimizer_updates"],
        "new_synthetic_updates": 0}), flush=True)
    return report


def pretrain():
    if RECIPE.get("shared_pretrain_receipt"):
        return reuse_pretrain()
    from safetensors.torch import save_file
    from tools.v7_engineering_pilot import offline
    directory = OUT / "pretrain"
    directory.mkdir(parents=True, exist_ok=False)
    gold, gold_info = load_gold(OUT / "inputs-gold")
    synthetic, generation = load_synthetic(OUT / "generation", download=True)
    retained, isolation = isolate_fit(gold + synthetic, [r["pair_id"] for r in synthetic], [r["pair_id"] for r in gold])
    model, tokenizer, upstream = provision_small()
    encoded = Encoded(retained, tokenizer, directory)
    identity = {"gold": gold_info, "generation_report_sha256": sha256(ROOT / SYNTHETIC_SOURCES[RECIPE["synthetic_train_pairs"]]["report"]),
                "synthetic_isolation_from_all_gold": isolation, "user_waived_old_research_and_semantic_wait": True}
    phases = [{"phase": "synthetic", "epochs": RECIPE["synthetic_epochs"],
               "members": [{"pair_id": r["pair_id"], "source": "synthetic", "weight": 1.} for r in retained]}]
    with offline():
        result = fit(model, encoded, phases, {"name": "synthetic-pretrain", "gold_fit_ids": []}, directory / "fit",
            seconds=RECIPE["pretrain_training_seconds"], input_identity=identity, checkpoint=True)
        save_file({n: t.detach().contiguous() for n, t in model.state_dict().items()}, str(directory / "model.safetensors"))
    report = {"schema": "v7-learning-pretrain-v1", "iteration": ITERATION, "provenance": provenance(),
        "source_sha256": source_inventory(), "recipe": RECIPE, "upstream": upstream, "inputs": identity,
        "generated_train_pairs": RECIPE["synthetic_train_pairs"], "retained_train_pairs": len(retained),
        "measurement_scope": RECIPE["measurement_scope"], "toy_result": ITERATION == "small-ce-prefix-001",
        "fit": result, "model_file": {"sha256": sha256(directory / "model.safetensors"),
                                     "bytes": (directory / "model.safetensors").stat().st_size},
        "gold_labels_used_for_synthetic_fit": False, "training_performed": True, "VAL_or_held_opened": False,
        "semantic_review_completed": False, "all_pass": True}
    write_json(directory / "pretrain.json", report)
    public(report, "pretrain")
    return report


def infer(model, encoded, rows):
    import torch
    from spanver.v7_windows import aggregate_support_bags
    model.eval()
    result = {}
    with torch.inference_mode():
        for row in rows:
            plan, _ = encoded(row["pair_id"])
            logits = [model(torch.tensor([w.input_ids], dtype=torch.long),
                            torch.tensor([w.attention_mask], dtype=torch.long))[0] for w in plan.windows]
            bag = aggregate_support_bags(plan, logits)
            result[row["pair_id"]] = {"offsets": list(plan.answer.offsets),
                "probabilities": torch.softmax(bag, dim=-1)[:, 1].tolist(), "window_accounting": plan.audit()}
    return result


def decode(answer, scored, threshold):
    from spanver.v7_token_labels import probability_spans
    if threshold is None:
        return []
    n = len(scored["offsets"])
    return probability_spans(answer, scored["offsets"], [1] * n, [1] * n, scored["probabilities"], threshold=threshold)


def seven_counts(row, predicted):
    from spanver.evaluate import metrics
    m = metrics([row], lambda _: predicted)
    return [m["span_level"][k] for k in ("tp", "fp", "fn")] + [m["token_level"][k] for k in ("tp", "fp", "fn", "tn")]


def choose_threshold(rows, scores):
    """C ONLY: no model/meta fitting or outer labels enter this function."""
    import numpy as np
    from tools.bootstrap_v6 import rates
    matrices = np.empty((len(THRESHOLDS), len(rows), 7), dtype=np.int64)
    for j, row in enumerate(rows):
        cache = {}
        for i, threshold in enumerate(THRESHOLDS):
            predicted = decode(row["model_output"], scores[row["pair_id"]], threshold)
            key = tuple((s["start"], s["end"]) for s in predicted)
            if key not in cache:
                cache[key] = seven_counts(row, predicted)
            matrices[i, j] = cache[key]
    points = rates(matrices.sum(axis=1))
    eligible = [i for i, (_, fpr) in enumerate(points) if fpr <= RECIPE["calibration_tokenFPR_budget"]]
    winner = max(eligible, key=lambda i: (points[i, 0], -points[i, 1], i))
    return {"threshold": THRESHOLDS[winner], "all_empty": THRESHOLDS[winner] is None,
            "calibration_SpanF1": float(points[winner, 0]), "calibration_tokenFPR": float(points[winner, 1]),
            "budget": RECIPE["calibration_tokenFPR_budget"], "grid_index": winner,
            "outer_labels_used": False}, matrices


def choose_decoder(rows, scores):
    """C-only joint threshold/pooling/minimum/merge choice on fixed emissions.

    Raw runs remain a candidate. A one-token error is not unconditionally
    filtered. C controls the postprocessing FPR tradeoff; T never selects it.
    The binary head provides no genuine type posteriors, so no per-type policy
    or true-type routing is invented here.
    """
    import numpy as np
    from spanver.v7_decoding import decode_policy, policy_candidates
    from tools.bootstrap_v6 import rates
    candidates = policy_candidates(THRESHOLDS)
    matrices = np.empty((len(candidates), len(rows), 7), dtype=np.int64)
    for j, row in enumerate(rows):
        cache = {}
        for i, policy in enumerate(candidates):
            predicted = decode_policy(row["model_output"], scores[row["pair_id"]], policy)
            geometry = tuple((span["start"], span["end"]) for span in predicted)
            if geometry not in cache:
                cache[geometry] = seven_counts(row, predicted)
            matrices[i, j] = cache[geometry]
    points = rates(matrices.sum(axis=1))
    eligible = [i for i, (_, fpr) in enumerate(points) if fpr <= RECIPE["calibration_tokenFPR_budget"]]
    winner = max(eligible, key=lambda i: (points[i, 0], -points[i, 1], candidates[i]["threshold"] is None,
        -(i // (len(THRESHOLDS) - 1)), -1. if candidates[i]["threshold"] is None else candidates[i]["threshold"], -i))
    return {**candidates[winner], "all_empty": candidates[winner]["threshold"] is None,
        "calibration_SpanF1": float(points[winner, 0]), "calibration_tokenFPR": float(points[winner, 1]),
        "budget": RECIPE["calibration_tokenFPR_budget"], "grid_index": winner,
        "candidate_grid_size": len(candidates), "candidate_grid_sha256": digest(candidates),
        "outer_labels_used": False, "per_type_thresholds": False}, matrices, candidates


def lexical_scores(fit_rows, predict_rows, token_scores, directory, fold_index, *, include_native=False):
    """A-only fresh lexical model/IDF; no bundled task scores and no meta fit."""
    import numpy as np
    from sklearn.ensemble import HistGradientBoostingClassifier
    from spanver import lexical_v6, fresh_ranker
    from spanver.claims import candidate_spans
    from spanver.exact_forests import compile_forest
    from tools.levers_learning_v6 import build_pool, candidate_matrix
    from tools.train_detector_ranker import export
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=False)
    idf = lexical_v6.fit_idf(fit_rows)
    pool = build_pool(fit_rows, idf, extended=True)
    matrix, _ = candidate_matrix([pool], lexical_v6.FAMILIES)
    x, y, w = (matrix[k] for k in ("vectors", "labels", "weights"))
    if set(np.unique(y[w > 0])) != {0, 1}:
        raise ValueError("both lexical fit-local classes required")
    model = HistGradientBoostingClassifier(**RECIPE["lexical_parameters"], random_state=SEED + fold_index,
                                          early_stopping=False).fit(x, y, sample_weight=w)
    forest = export(model)
    forest["n_features"] = x.shape[1]
    predict = compile_forest(forest)
    if np.max(np.abs(model.predict_proba(x)[:, 1] - np.asarray([predict(v) for v in x]))) > 1e-10:
        raise ValueError("fresh lexical portable probability parity failed")
    np.savez_compressed(directory / "fit-matrix.npz", **matrix)
    write_json(directory / "model.json", forest)
    write_json(directory / "idf.json", idf)
    write_json(directory / "membership.json", {"fit_gold_ids": [r["pair_id"] for r in fit_rows],
        "fit_pair_offsets": pool.offsets, "fit_candidate_coordinates": pool.coords.tolist(),
        "no_neural_feature_substitution": True, "meta_fit_performed": False})
    result, native = {}, {}
    for row in predict_rows:
        answer, document = row["model_output"], row["document_text"]
        base, extra = fresh_ranker.Context(answer, document), lexical_v6.Context(answer, document, idf)
        scored = token_scores[row["pair_id"]]
        values = [0.] * len(scored["offsets"])
        coordinates, risks = [], []
        for start, end, fragment in candidate_spans(answer):
            risk = predict(list(base.vector(fragment, start, end)[0]) + extra.vector(fragment, start, end))
            coordinates.append([start, end]); risks.append(risk)
            for i, (a, b) in enumerate(scored["offsets"]):
                if a <= end and b > start:
                    values[i] = max(values[i], risk)
        result[row["pair_id"]] = {"offsets": scored["offsets"], "probabilities": values}
        native[row["pair_id"]] = {"coordinates": coordinates, "probabilities": risks}
    summary = {"fit_pairs": len(fit_rows), "fit_candidates": len(x), "idf_documents": idf["documents"],
        "fit_gold_ids_sha256": digest([r["pair_id"] for r in fit_rows]), "new_model_sha256": sha256(directory / "model.json"),
        "new_idf_sha256": sha256(directory / "idf.json"), "learned_stacking_head": False}
    if include_native:
        write_json(directory / "native-candidate-emissions.json", native)
        summary["native_candidate_geometry_preserved"] = True
        return result, summary, native
    return result, summary



def require_completed_diagnostics():
    """Mandatory measurement gate, not a quality target, timer or scheduler.

    Fail before any new stacking base fit until the exact dispatched diagnosis
    has completed and both authenticated aggregates have been archived. A weak
    measured result still counts as diagnosis; it never counts as quality PASS.
    """
    path = ROOT / "data/v7_learning_diagnostic_001_receipt.json"
    receipt = read(path)
    run = gh("actions/runs/47718824366")
    if (receipt["schema"] != "v7-learning-diagnostic-receipt-v1"
            or receipt["run"]["id"] != 47718824366
            or run["head_sha"] != "3ced59ec96c561e207e8c6b1e42f3249d0e9e9fc"
            or run["run_attempt"] != 1 or run["status"] != "completed" or run["conclusion"] != "success"
            or run["head_branch"] != "arena/a09b0669-smarty-chumkov" or run["event"] != "workflow_dispatch"
            or run["path"] != ".github/workflows/v7-pilot-log-diagnostic.yml"
            or receipt.get("diagnostics_1_and_2_complete") is not True):
        raise ValueError("complete exact-source synthetic-dev AND gold FP diagnostics required before next wave")
    reports = {}
    for name, schema in (("synthetic-dev", "v7-learning-diagnostic-synthetic-dev-v1"),
                         ("gold-OOF", "v7-learning-diagnostic-gold-OOF-v1")):
        spec = receipt["reports"][name]
        expected = f"docs/reports/v7-evidence/learning-diagnostic-001/{name}.json"
        if spec["path"] != expected or sha256(ROOT / expected) != spec["sha256"]:
            raise ValueError("unchanged archived diagnostic aggregate required")
        report = read(ROOT / expected)
        if (report["schema"] != schema or report["provenance"]["sha"] != run["head_sha"]
                or str(report["provenance"]["run_id"]) != str(run["id"])
                or not report["all_pass"] or report["VAL_or_held_opened"]):
            raise ValueError("diagnostic aggregate provenance/completion differs")
        reports[name] = report
    if (reports["synthetic-dev"]["evaluated_pairs"] != 1008
            or reports["synthetic-dev"]["new_optimizer_updates"] != 0
            or reports["gold-OOF"]["completed_outer_folds"] != list(range(5))
            or reports["gold-OOF"]["OOF_pairs"] != 551 or reports["gold-OOF"]["OOF_spans"] != 213
            or not reports["gold-OOF"]["original_OOF_exact_prediction_count_parity"]):
        raise ValueError("whole1008dev and whole5fold551gold diagnostics required, not partial measurement")
    return {"run_id": run["id"], "head_sha": run["head_sha"], "receipt_sha256": sha256(path),
            "completed_measurement_not_quality_waiver": True}


def nested_stacking(gold, chain, replay, encoded, pre, refit_scores, directory):
    """Execute BOTH bases' real A-only inner fits; no saved-outer substitution.

    Called ONLY by explicit opt-in recipes, after the diagnostic gate. The
    already performed A refit supplies C/T;3fresh encoder+lexical/IDF nodes
    supply every A meta row. All raw nodes, matrices and journals stay in CI.
    """
    import torch
    import numpy as np
    from safetensors.torch import load_file
    from tools.v7_engineering_pilot import offline, load_native
    from spanver.v7_token_model import build_token_classifier
    from spanver.v7_stacking import validate_exclusions, fit_meta, apply_meta
    require_completed_diagnostics()
    directory = Path(directory); directory.mkdir(parents=True, exist_ok=False)
    by_id = {r["pair_id"]: r for r in gold}; records, fits = [], []
    for node in chain["inner_OOF"]:
        inner = node["inner_fold"]; own_dir = directory / f"inner-{inner}"
        own_dir.mkdir(parents=True, exist_ok=False)
        fit_rows = [by_id[i] for i in node["fit_gold_ids"]]
        targets = [by_id[i] for i in node["predict_ids"]]
        isolated, isolation = isolate_fit(gold, node["fit_gold_ids"], node["excluded_gold_ids"])
        if [r["pair_id"] for r in isolated] != node["fit_gold_ids"]:
            raise ValueError("unchanged whole-source A-inner partition required")
        # CPU/provision were configured ONCE by the A refit. Repeatedly calling
        # configure_cpu would illegally reset PyTorch interop threads mid-run.
        with offline():
            base, _, _ = load_native(OUT / "upstream-small")
            model = build_token_classifier(base).train()
            model.load_state_dict(load_file(str(OUT / "pretrain/model.safetensors"), device="cpu"), strict=True)
            if tensor_sha(model.state_dict()) != pre["fit"]["final_model_sha256"]:
                raise ValueError("every inner base must start from the SAME synthetic-only state")
            torch.manual_seed(SEED + 100 * chain["outer_fold"] + inner + 1)
            trained = fit(model, encoded, gold_phases(fit_rows, replay, RECIPE),
                {"name": f"outer-{chain['outer_fold']}-inner-{inner}", **node}, own_dir / "fit",
                seconds=RECIPE["gold_training_seconds"],
                input_identity={"pretrain_model": pre["model_file"], "gold_inner_isolation": isolation,
                                "replay_already_excluded_from_ALL_gold": True}, checkpoint=True)
            encoder = infer(model, encoded, targets)
            lexical, lex_info = lexical_scores(fit_rows, targets, encoder, own_dir / "lexical", 10 * chain["outer_fold"] + inner + 1)
        record = {"inner_fold": inner, "node": node,
            "fit_gold_ids": {base: node["fit_gold_ids"] for base in ("encoder", "lexical", "idf")},
            "shared_pretrain_gold_labels_used": False, "scores": {"encoder": encoder, "lexical": lexical}}
        records.append(record); write_json(own_dir / "inner-emissions-and-membership.json", record)
        fits.append({"inner_fold": inner, "A_inner_fit_pairs": len(fit_rows), "meta_target_pairs": len(targets),
            **{k: trained[k] for k in ("optimizer_updates", "complete_schedule", "completed_epochs_by_phase",
                 "consumed_unique_gold_pairs", "consumed_unique_synthetic_pairs", "committed_counts")},
            "new_lexical_model_sha256": lex_info["new_model_sha256"], "new_IDF_sha256": lex_info["new_idf_sha256"],
            "encoder_membership_sha256": sha256(own_dir / "fit/membership.json"),
            "lexical_membership_sha256": sha256(own_dir / "lexical/membership.json"),
            "inner_emission_sha256": sha256(own_dir / "inner-emissions-and-membership.json")})
        del model, base; gc.collect()
    refit = {"fit_gold_ids": {base: chain["A_fit_ids"] for base in ("encoder", "lexical", "idf")},
             "shared_pretrain_gold_labels_used": False, "scores": refit_scores}
    validation = validate_exclusions(gold, chain, records, refit)
    meta, matrix = fit_meta([by_id[i] for i in chain["A_fit_ids"]], records)
    scored = apply_meta(refit_scores["encoder"], refit_scores["lexical"], meta)
    np.savez_compressed(directory / "A-inner-OOF-meta-matrix.npz", **matrix)
    write_json(directory / "meta-head.json", meta); write_json(directory / "C-T-meta-emissions.json", scored)
    write_json(directory / "graph-validation.json", validation)
    return scored, {"executed_inner_encoder_nodes": 3, "executed_inner_lexical_IDF_nodes": 3,
        "meta_fitted_on_A_inner_OOF_only": True, "validation": validation,
        "meta_fit_summary": {k: meta[k] for k in ("fit_A_pairs", "fit_tokens", "token_positive", "iterations",
                            "pair_normalized_total_weight", "C_or_T_used_for_meta_fit", "lexical_is_explicit_input")},
        "learned_weights_and_intercept_remain_in_CI_artifact": True,
        "meta_head_sha256": sha256(directory / "meta-head.json"), "inner_actual_counts": fits,
        "C_used_only_for_policy": True, "T_never_used_for_training_or_policy": True}

def fold(fold_index):
    import torch
    from safetensors.torch import load_file
    from tools.v7_engineering_pilot import offline
    from spanver.evaluate import metrics
    directory = OUT / "folds" / str(fold_index)
    directory.mkdir(parents=True, exist_ok=False)
    gold, gold_info = load_gold(OUT / "inputs-gold")
    synthetic, generation = load_synthetic(OUT / "generation", download=True)
    graph = nested_graph(gold)
    chain = graph["chains"][fold_index]
    write_json(directory / "proposed-DAG.json", graph)
    pre = verified_pretrain()
    by_id = {r["pair_id"]: r for r in gold}
    fitting = [by_id[i] for i in chain["A_fit_ids"]]
    calibration = [by_id[i] for i in chain["C_calibration_ids"]]
    targets = [by_id[i] for i in chain["outer_target_ids"]]
    retained, isolation = isolate_fit(gold + synthetic, [r["pair_id"] for r in synthetic], [r["pair_id"] for r in gold])
    worlds = sorted({r["source_group"] for r in retained}, key=lambda g: digest(["v7-replay", SEED, g]))[:RECIPE["replay_worlds"]]
    replay = [r for r in retained if r["source_group"] in set(worlds)]
    model, tokenizer, upstream = provision_small()
    model.load_state_dict(load_file(str(OUT / "pretrain/model.safetensors"), device="cpu"), strict=True)
    torch.manual_seed(SEED + fold_index)
    encoded = Encoded(gold + retained, tokenizer, directory)
    phases = gold_phases(fitting, replay, RECIPE)
    node = {"name": f"outer-{fold_index}-refit-A", **chain["refit_A"]}
    with offline():
        trained = fit(model, encoded, phases, node, directory / "fit", seconds=RECIPE["gold_training_seconds"],
            input_identity={"gold": gold_info, "pretrain_model": pre["model_file"], "synthetic_isolation": isolation,
                            "explicit_user_authorized_before_sample_review": True}, checkpoint=True)
        scores = infer(model, encoded, calibration + targets)
        lexical, lex_info = lexical_scores(fitting, calibration + targets, scores, directory / "lexical", fold_index)
    blended = {pid: {"offsets": source["offsets"], "probabilities": [
        (1. - RECIPE["lexical_blend"]) * a + RECIPE["lexical_blend"] * b
        for a, b in zip(source["probabilities"], lexical[pid]["probabilities"])]} for pid, source in scores.items()}
    results, predictions = {}, {}
    score_sets = {"encoder": scores, "fixed_blend": blended}
    stack_info = None
    if RECIPE.get("learned_meta_head"):
        del model; gc.collect()
        score_sets["nested_stack"], stack_info = nested_stacking(gold, chain, replay, encoded, pre,
            {"encoder": scores, "lexical": lexical}, directory / "nested-stacking")
    for arm, spec in ARM_SPECS.items():
        scored = score_sets[spec["score_source"]]
        if spec["decoder_search"]:
            from spanver.v7_decoding import decode_policy
            policy, matrices, grid = choose_decoder(calibration, scored)
            write_json(directory / f"{arm}-calibration-grid.json", grid)
            predicted = lambda r: decode_policy(r["model_output"], scored[r["pair_id"]], policy)
        else:
            policy, matrices = choose_threshold(calibration, scored)
            predicted = lambda r: decode(r["model_output"], scored[r["pair_id"]], policy["threshold"])
        np = __import__("numpy")
        np.savez_compressed(directory / f"{arm}-calibration-counts.npz", counts=matrices)
        predictions[arm] = {r["pair_id"]: predicted(r) for r in targets}
        results[arm] = {"policy": policy, "outer_metrics": metrics(targets, lambda r: predictions[arm][r["pair_id"]]),
                        "eligible_for_final_ensemble": spec["eligible_for_final_ensemble"]}
    write_json(directory / "scores.json", {"encoder": scores, "lexical": lexical, "fixed_blend": blended,
        **({"nested_stack": score_sets["nested_stack"]} if stack_info else {})})
    write_json(directory / "predictions.json", predictions)
    consumed = read(directory / "fit/consumed-ids.json")
    report = {"schema": "v7-learning-fold-v1", "iteration": ITERATION, "provenance": provenance(),
        "source_sha256": source_inventory(), "recipe": RECIPE, "outer_fold": fold_index,
        "measurement_scope": RECIPE["measurement_scope"], "toy_result": ITERATION == "small-ce-prefix-001",
        "fit_actual_counts": {k: trained[k] for k in ("consumed_unique_gold_pairs", "consumed_unique_synthetic_pairs",
            "optimizer_updates", "committed_counts", "complete_schedule", "completed_epochs_by_phase",
            "explicit_max_optimizer_updates", "positive_weight", "checkpoint_continuations")},
        "gold_pairs": len(gold), "gold_spans": GOLD_CONTRACT["spans"], "fold_summary": graph["outer_summary"],
        "role_counts": {"A": len(fitting), "C": len(calibration), "T": len(targets)},
        "node": node, "gold_fit": trained, "lexical": lex_info, "arms": results,
        "used_synthetic_ids": sorted(pid for pid, source in consumed.items() if source == "synthetic"),
        "pretrain_unique_synthetic_pairs": pre["fit"]["consumed_unique_synthetic_pairs"],
        "synthetic_initialization_source": {"run_id": pre["provenance"]["run_id"],
            "sha": pre["provenance"]["sha"], "model_file": pre["model_file"]},
        "gold_loss_scope": RECIPE.get("loss_scope", "own synthetic and gold fit"),
        "proposed_inner_OOF_nodes_executed": 3 if stack_info else 0,
        "encoder_gold_fit_nodes_executed": 4 if stack_info else 1,
        "lexical_gold_fit_nodes_executed": 4 if stack_info else 1,
        "nested_stacking": stack_info, "learned_meta_model_fitted": bool(stack_info),
        "fixed_blend_uses_no_fitted_meta_head": True, "semantic_review_completed": False,
        "VAL_or_held_opened": False, "runtime_promoted": False, "all_pass": True}
    write_json(directory / "fold-result.json", report)
    # Strip source identities/membership before the aggregate-only transport.
    public({k: v for k, v in report.items() if k not in {"node", "used_synthetic_ids", "gold_fit"}}, f"outer-{fold_index}")
    return report


def public(report, name):
    from tools.stage1_evidence import publish
    write_json(OUT / "public" / f"{name}.json", report)
    publish(report)


def collect():
    import numpy as np
    from spanver.evaluate import metrics
    from spanver.v7_inputs import components
    from tools.bootstrap_v6 import rates, weights
    directory = OUT / "OOF"
    directory.mkdir(parents=True, exist_ok=False)
    gold, gold_info = load_gold(OUT / "inputs-gold")
    graph = nested_graph(gold)
    pre = verified_pretrain()
    predictions = {arm: {} for arm in ARMS}
    folds, fit_counts, used_synthetic = [], [], set(read(OUT / "pretrain/fit/consumed-ids.json"))
    for path in sorted((OUT / "downloaded-folds").rglob("fold-result.json")):
        own = read(path)
        index = own["outer_fold"]
        if (index in folds or own["provenance"]["run_id"] != os.environ["GITHUB_RUN_ID"]
                or own["provenance"]["sha"] != os.environ["GITHUB_SHA"] or own["recipe"] != RECIPE
                or own["VAL_or_held_opened"] is not False):
            raise ValueError("unique same-run source-matched OOF folds required")
        scored = read(path.parent / "predictions.json")
        for arm in ARMS:
            if set(scored[arm]) != set(graph["chains"][index]["outer_target_ids"]):
                raise ValueError("unchanged complete outer targets required for each reported fold")
            predictions[arm].update(scored[arm])
        used_synthetic.update(own["used_synthetic_ids"])
        fit_counts.append({"outer_fold": index, "roles": own["role_counts"],
            "DL_unique_gold_fit_pairs": own["gold_fit"]["consumed_unique_gold_pairs"],
            "DL_gold_presentations": own["gold_fit"]["committed_counts"]["gold_pairs"],
            "DL_synthetic_presentations": own["gold_fit"]["committed_counts"]["synthetic_pairs"],
            "optimizer_updates": own["gold_fit"]["optimizer_updates"],
            "complete_schedule": own["gold_fit"]["complete_schedule"],
            "completed_epochs_by_phase": own["gold_fit"]["completed_epochs_by_phase"],
            "positive_weight": own["gold_fit"]["positive_weight"],
            "checkpoint_continuations": own["gold_fit"]["checkpoint_continuations"],
            "nested_inner_actual_counts": own.get("nested_stacking", {}).get("inner_actual_counts", []) if own.get("nested_stacking") else []})
        folds.append(index)
    evaluated = [r for r in gold if r["pair_id"] in predictions[ARMS[0]]]
    if not evaluated:
        raise ValueError("no completed task fold; no numerical result exists")
    groups = components(evaluated)
    draws = weights(len(groups), RECIPE["resamples"], SEED) if len(groups) > 1 else None
    arms, matrices = {}, {}
    for arm in ARMS:
        raw = metrics(evaluated, lambda r: predictions[arm][r["pair_id"]])
        counts = np.asarray([seven_counts(r, predictions[arm][r["pair_id"]]) for r in evaluated], dtype=np.int64)
        matrices[arm] = counts
        ci = None
        if draws is not None:
            grouped = np.asarray([counts[g].sum(axis=0) for g in groups])
            interval = np.quantile(rates(draws @ grouped), [.025, .975], axis=0, method="linear")
            ci = {key: interval[:, i].tolist() for i, key in enumerate(("SpanF1", "tokenFPR"))}
        arms[arm] = {"metrics": raw, "SpanF1": raw["span_level"]["f1"], "tokenFPR": raw["token_level"]["fpr"],
            "pairFPR_distinct_metric": raw["pair_existence"]["fpr"], "CI95_source_component_conditional": ci,
            "eligible_for_final_ensemble": ARM_SPECS[arm]["eligible_for_final_ensemble"],
            "contract_quality_met_on_this_OOF": raw["span_level"]["f1"] >= .50 and raw["token_level"]["fpr"] <= .40}
    np.savez_compressed(directory / "OOF-seven-counts.npz", **matrices)
    if draws is not None:
        np.savez_compressed(directory / "source-component-bootstrap-weights.npz", weights=draws)
    write_json(directory / "row-order.json", {"pair_ids": [r["pair_id"] for r in evaluated], "source_components": groups})
    write_json(directory / "OOF-predictions.json", predictions)
    report = {"schema": "v7-learning-OOF-v1", "iteration": ITERATION, "provenance": provenance(),
        "recipe": RECIPE, "source_sha256": source_inventory(), "gold_source": gold_info,
        "measurement_scope": RECIPE["measurement_scope"], "toy_result": ITERATION == "small-ce-prefix-001",
        "pretrain_optimizer_updates": pre["fit"]["optimizer_updates"],
        "pretrain_complete_schedule": pre["fit"]["complete_schedule"],
        "synthetic_initialization_source": {"run_id": pre["provenance"]["run_id"],
            "sha": pre["provenance"]["sha"], "model_file": pre["model_file"]},
        "gold_loss_scope": RECIPE.get("loss_scope", "own synthetic and gold fit"),
        "new_synthetic_pretrain_fit_performed": not bool(RECIPE.get("shared_pretrain_receipt")),
        "lexical_required_in_final_ensemble": True,
        "generated_train_pairs": pre["generated_train_pairs"], "pretrain_unique_synthetic_pairs": pre["fit"]["consumed_unique_synthetic_pairs"],
        "pretrain_presentations": pre["fit"]["committed_counts"]["synthetic_pairs"],
        "cycle_unique_synthetic_pairs_including_gold_replay": len(used_synthetic), "gold_reference_pool_pairs": len(gold),
        "OOF_evaluated_pairs": len(evaluated), "OOF_evaluated_spans": sum(len(r["spans"]) for r in evaluated),
        "completed_outer_folds": sorted(folds), "complete_five_fold_OOF": set(folds) == set(range(5)),
        "fit_actual_counts": fit_counts, "arms": arms, "resamples": RECIPE["resamples"],
        "CI_limits": "conditional on trained fits/calibration choices; not a full retraining/model-selection bootstrap",
        "comparison_is_development_not_new_independent_test": True,
        "proposed_inner_DAG_executed": bool(RECIPE.get("learned_meta_head")),
        "learned_meta_model_fitted": bool(RECIPE.get("learned_meta_head")),
        "executed_inner_encoder_nodes": 3 * len(folds) if RECIPE.get("learned_meta_head") else 0,
        "executed_inner_lexical_IDF_nodes": 3 * len(folds) if RECIPE.get("learned_meta_head") else 0,
        "executed_meta_fit_nodes": len(folds) if RECIPE.get("learned_meta_head") else 0,
        "semantic_review_completed": False,
        "VAL_or_held_opened": False, "runtime_promoted": False, "all_pass": True,
        "PASS_means": "honest completed fold results archived, including weak metrics; NOT product or speed acceptance"}
    write_json(directory / "result.json", report)
    summary_path = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary_path:
        scope = "TOY: pipeline only, NOT paradigm/campaign baseline" if report["toy_result"] else RECIPE["measurement_scope"]
        lines = ["# V7: actual data and OOF", "", f"Scope: **{scope}**", "",
            "| Hypothesis | Scope | Generated TRAIN | Actually pretrained unique | OOF pairs | SpanF1 | tokenFPR | Span TP/FP/FN | Token TP/FP/FN/TN | pairFPR (different metric) |",
            "|---|---|---:|---:|---:|---:|---:|---|---|---:|"]
        for arm in ARMS:
            point = arms[arm]
            span, token = point["metrics"]["span_level"], point["metrics"]["token_level"]
            span_counts = "/".join(str(span[k]) for k in ("tp", "fp", "fn"))
            token_counts = "/".join(str(token[k]) for k in ("tp", "fp", "fn", "tn"))
            lines.append(f"| {arm} | {scope} | {pre['generated_train_pairs']} | {pre['fit']['consumed_unique_synthetic_pairs']} | {len(evaluated)} | {point['SpanF1']:.6f} | {point['tokenFPR']:.6f} | {span_counts} | {token_counts} | {point['pairFPR_distinct_metric']:.6f} |")
        lines += ["", f"Completed outer folds: {sorted(folds)}; gold reference pool: {len(gold)}. VAL/held closed.",
                  "Per-fold actual gold/replay consumption, completed epochs, raw matrices and conditional source-component CIs: OOF result artifact.",
                  "Lexical remains mandatory in the final ensemble; pure DL arms are diagnostics, not an authorization to drop it."]
        with Path(summary_path).open("a", encoding="utf-8") as handle:
            handle.write("\n".join(lines) + "\n")
    public(report, "OOF")
    print(json.dumps({"OOF_pairs": len(evaluated), "actual_synthetic": len(used_synthetic),
                      "results": {a: {k: arms[a][k] for k in ("SpanF1", "tokenFPR", "pairFPR_distinct_metric")} for a in ARMS}}), flush=True)
    return report


def run(stage, fold_index=None):
    try:
        if RECIPE.get("require_completed_diagnostics"):
            require_completed_diagnostics()
        if stage == "expand":
            return expand()
        if stage == "pretrain":
            return pretrain()
        if stage == "fold" and fold_index in range(5):
            return fold(fold_index)
        if stage == "collect":
            return collect()
        raise ValueError("explicit numerical stage and valid outer fold required")
    except BaseException as error:
        import traceback
        target = OUT / ("expanded-generation" if stage == "expand" else "pretrain" if stage == "pretrain" else f"folds/{fold_index}" if stage == "fold" else "OOF")
        target.mkdir(parents=True, exist_ok=True)
        (target / "failure-traceback.txt").write_text(traceback.format_exc(), encoding="utf-8")
        failure = {"schema": "v7-learning-failure-v1", "iteration": ITERATION, "provenance": provenance(),
            "stage": stage, "fold": fold_index, "error_type": type(error).__name__, "all_pass": False,
            "quality_result": None, "no_favorable_retry_or_substitute_number": True}
        write_json(target / "failure.json", failure)
        try:
            public(failure, f"failure-{stage}-{fold_index}")
        except Exception:
            pass  # Keep the original error; full private traceback stays in CI.
        raise
