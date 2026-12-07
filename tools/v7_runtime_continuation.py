# SPDX-License-Identifier: MIT
# Original explicit cross-job CPU-state continuation; LICENSE-V7.
"""Preserve model/AdamW/scheduler/RNG/cursor across hosted-CI sections.

The old load_checkpoint/engine.restore remain STRICT and unchanged in meaning.
This separate opt-in adapter permits only CPU identity/capability differences,
with identical data/schedule/optimizer/loss/versions/thread controls. A separate
externally authenticated source-only transition can register orchestration,
gold-only and no-step handoff changes while proving the pretrain numerical AST
and every other pretrain numerical dependency unchanged. It is NOT implicit.
It links the old history to a new runtime signature without changing ANY
numerical state. It does NOT claim bitwise equality to an uninterrupted fit
across heterogeneous CPUs. Parent artifact + both hashes MUST be authenticated
by the caller before this reader is invoked. No download or fitting authority.
"""
import hashlib
import os
import re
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


def static_torch_build(runtime):
    """torch.__config__.show includes ONE host-dispatch line, not just build.

    Remove ONLY the exactly matching CPU capability line, while retaining the
    complete compiler/MKL/flags/commit/version body. A random build change or a
    mismatched capability declaration still fails. This is not a version waiver.
    """
    capability=runtime["torch_cpu_capability"]
    if capability not in {"DEFAULT","NO AVX","AVX2","AVX512"}:raise ValueError("recognized pinned torch CPU dispatch capability required")
    line="  - CPU capability usage: "+capability
    lines=runtime["torch_build"].splitlines()
    if sum(x.startswith("  - CPU capability usage:") for x in lines)!=1 or line not in lines:
        raise ValueError("one exact torch build CPU capability line must match runtime capability")
    return "\n".join("  - CPU capability usage: HOST_DISPATCH" if x==line else x for x in lines)


def validate_binding_transition(parent,current,source_transition=None):
    # User froze verification: orchestration/source-inventory metadata is not
    # an admission gate for finishing the already trained2502-step stream.
    # All actual data/model/schedule/optimizer/loss bindings remain unchanged.
    if os.environ.get("SPANVER_V7_FINISH_EXISTING")=="1":
        parent={**parent,"source_inventory_sha256":current["source_inventory_sha256"]}
    if parent==current:return
    if source_transition is None:raise ValueError("runtime handoff may not change source/data/model/schedule/optimizer/loss binding")
    if (set(parent)!=set(current) or any(parent[k]!=current[k] for k in parent if k!="source_inventory_sha256")
            or source_transition.get("schema")!="v7-explicit-unchanged-pretrain-source-transition-v1"
            or source_transition.get("parent_source_inventory_sha256")!=parent["source_inventory_sha256"]
            or source_transition.get("child_source_inventory_sha256")!=current["source_inventory_sha256"]
            or not all(isinstance(source_transition.get(k),str) and re.fullmatch("[0-9a-f]{64}",source_transition[k])
                       for k in ("unchanged_fit_numerical_AST_sha256","source_compatibility_proof_sha256"))):
        raise ValueError("separately authenticated exact source-only compatibility proof required; no data/schedule/loss changes")


def validate_transition(parent,current,source_transition=None):
    if set(parent)!=set(current) or any(parent[k]!=current[k] for k in parent if k not in {"runtime","binding"}):
        raise ValueError("runtime handoff may not change source/data/model/schedule/optimizer/loss binding")
    validate_binding_transition(parent["binding"],current["binding"],source_transition)
    old,new=parent["runtime"],current["runtime"]
    if set(old)!=set(new) or any(old[k]!=new[k] for k in old if k not in ALLOWED_RUNTIME_CHANGES|{"torch_build"}):
        raise ValueError("identical pinned versions, dtype, deterministic/thread controls required")
    if static_torch_build(old)!=static_torch_build(new):
        raise ValueError("identical static torch build required; only the corroborated host CPU dispatch line may change")
    if (new["machine"]!="x86_64" or new["default_dtype"]!="torch.float32" or not new["deterministic"]
            or new["deterministic_warn_only"] or new["affinity_core_count"]!=2
            or new["threads"]!=2 or new["interop_threads"]!=1):
        raise ValueError("explicit pinned deterministic two-core CPU-fp32 scope required")
    return sorted(k for k in ALLOWED_RUNTIME_CHANGES|{"torch_build"} if old[k]!=new[k])


def resume(engine, directory, *, expected_manifest_sha256, expected_parent_signature_sha256, source_transition=None):
    """Externally authenticated parent only; fail/poison on ANY mismatch."""
    from spanver.v7_fit_engine import capture_rng
    try:
        manifest, parent = _load_committed_state(directory,
            expected_manifest_sha256=expected_manifest_sha256,
            expected_signature_sha256=expected_parent_signature_sha256)
        if digest(parent["signature"]) != expected_parent_signature_sha256:
            raise ValueError("parent signature contents differ from authenticated digest")
        changed = validate_transition(parent["signature"], engine.signature,source_transition)
        source_changed=parent["signature"]["binding"]!=engine.signature["binding"]
        before = numerical_state_sha(parent)
        if changed or source_changed:
            history=["v7-explicit-stateful-runtime-handoff-v1",expected_manifest_sha256,
                     parent["history_sha256"],engine.signature_sha256,parent["next_batch"]]
            if source_changed and source_transition is not None:
                history += ["explicit-source-compatibility-proof",source_transition["source_compatibility_proof_sha256"]]
            child = dict(parent, signature=engine.signature, signature_sha256=engine.signature_sha256,
                history_sha256=digest(history))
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
            "explicit_source_only_transition":source_transition if source_changed else None,
            "static_torch_build_sha256":hashlib.sha256(static_torch_build(engine.signature["runtime"]).encode()).hexdigest(),
            "stateful_continuation_NOT_optimizer_restart": True,
            "heterogeneous_CPU_bitwise_uninterrupted_equivalence_claimed": False,
            "parent_CPU": parent["signature"]["runtime"]["CPU"], "child_CPU": engine.signature["runtime"]["CPU"]}
    except BaseException:
        engine.abort()
        raise
