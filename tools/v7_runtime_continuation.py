# SPDX-License-Identifier: MIT
# Original explicit cross-job CPU-state continuation; LICENSE-V7.
"""Preserve model/AdamW/scheduler/RNG/cursor across hosted-CI sections.

The old load_checkpoint/engine.restore remain STRICT and unchanged in meaning.
This separate opt-in adapter permits only CPU identity/capability differences,
with identical source/data/schedule/optimizer/loss/versions/thread controls.
It links the old history to a new runtime signature without changing ANY
numerical state. It does NOT claim bitwise equality to an uninterrupted fit
across heterogeneous CPUs. Parent artifact + both hashes MUST be authenticated
by the caller before this reader is invoked. No download or fitting authority.
"""
import hashlib
from spanver.v7_inputs import canonical, digest
from tools.v7_checkpoint import _load_committed_state

ALLOWED_RUNTIME_CHANGES = frozenset({"CPU", "torch_cpu_capability"})


def numerical_state_sha(state):
    """Complete typed tree digest, including every moment and all RNG states."""
    import torch
    h = hashlib.sha256()
    def visit(value):
        if type(value) is torch.Tensor:
            if value.device.type != "cpu": raise ValueError("CPU-only continuation")
            h.update(canonical(["tensor", str(value.dtype), list(value.shape)]))
            h.update(value.detach().contiguous().numpy().tobytes())
        elif isinstance(value, dict):
            h.update(canonical(["dict", len(value)]))
            for key in sorted(value, key=lambda k: canonical([type(k).__name__, k])):
                h.update(canonical([type(key).__name__, key])); visit(value[key])
        elif type(value) in (tuple, list):
            h.update(canonical([type(value).__name__, len(value)]))
            for item in value: visit(item)
        elif value is None or type(value) in (str, int, bool, float):
            h.update(canonical([type(value).__name__, value]))
        else: raise ValueError("plain finite CPU numerical state required")
    for field in ("model", "optimizer", "scheduler", "rng"):
        h.update(canonical(field)); visit(state[field])
    return h.hexdigest()


def validate_transition(parent, current):
    if (set(parent) != set(current) or any(parent[k] != current[k] for k in parent if k != "runtime")):
        raise ValueError("runtime handoff may not change source/data/model/schedule/optimizer/loss binding")
    old, new = parent["runtime"], current["runtime"]
    if set(old) != set(new) or any(old[k] != new[k] for k in old if k not in ALLOWED_RUNTIME_CHANGES):
        raise ValueError("identical pinned versions, dtype, deterministic/thread controls required")
    if (new["machine"] != "x86_64" or new["default_dtype"] != "torch.float32" or not new["deterministic"]
            or new["deterministic_warn_only"] or new["affinity_core_count"] != 2
            or new["threads"] != 2 or new["interop_threads"] != 1):
        raise ValueError("explicit pinned deterministic two-core CPU-fp32 scope required")
    return sorted(k for k in ALLOWED_RUNTIME_CHANGES if old[k] != new[k])


def resume(engine, directory, *, expected_manifest_sha256, expected_parent_signature_sha256):
    """Externally authenticated parent only; fail/poison on ANY mismatch."""
    from spanver.v7_fit_engine import capture_rng
    try:
        manifest, parent = _load_committed_state(directory,
            expected_manifest_sha256=expected_manifest_sha256,
            expected_signature_sha256=expected_parent_signature_sha256)
        if digest(parent["signature"]) != expected_parent_signature_sha256:
            raise ValueError("parent signature contents differ from authenticated digest")
        changed = validate_transition(parent["signature"], engine.signature)
        before = numerical_state_sha(parent)
        if changed:
            child = dict(parent, signature=engine.signature, signature_sha256=engine.signature_sha256,
                history_sha256=digest(["v7-explicit-stateful-runtime-handoff-v1", expected_manifest_sha256,
                    parent["history_sha256"], engine.signature_sha256, parent["next_batch"]]))
        else:
            child = parent
        engine.restore(child)
        after = numerical_state_sha({"model": dict(engine.model.state_dict()), "optimizer": engine.optimizer.state_dict(),
                                     "scheduler": engine.scheduler.state_dict(), "rng": capture_rng()})
        if before != after or engine.cursor != manifest["next_batch"]:
            raise ValueError("model/moments/scheduler/RNG/cursor changed during state handoff")
        return {"schema":"v7-explicit-stateful-runtime-handoff-v1",
            "parent_manifest_sha256": expected_manifest_sha256,
            "parent_history_sha256":parent["history_sha256"],"child_history_sha256":child["history_sha256"],
            "handoff_has_no_optimizer_step":True,
            "parent_signature_sha256": expected_parent_signature_sha256,
            "child_signature_sha256": engine.signature_sha256, "restored_next_batch": engine.cursor,
            "numerical_state_sha256_before_and_after": before, "all_numerical_state_unchanged": True,
            "changed_runtime_fields": changed, "same_runner": False,
            "stateful_continuation_NOT_optimizer_restart": True,
            "heterogeneous_CPU_bitwise_uninterrupted_equivalence_claimed": False,
            "parent_CPU": parent["signature"]["runtime"]["CPU"], "child_CPU": engine.signature["runtime"]["CPU"]}
    except BaseException:
        engine.abort()
        raise
