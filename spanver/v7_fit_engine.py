"""Original CPU-fp32 streaming-MIL optimizer lifecycle; NOT a task entry point.

No corpus/network IO, sampler workers, external generators, AMP/CUDA, teacher,
calibration or fit permissions. Explicit complete phase membership is required.
Only commit-boundary continuation is supported. ANY failed batch poisons this
object: discard it and restore a separately authenticated committed checkpoint.
"""
from dataclasses import asdict, dataclass
import math
import os
import platform
import random
import sys

from spanver.v7_inputs import digest, valid_sha
from spanver.v7_streaming_mil import _validate_model, streaming_mil_backward

BINDING_KEYS = {"numerical_plan_sha256", "source_inventory_sha256", "initial_model_sha256", "tokenizer_sha256",
                "data_admission_sha256", "fit_membership_sha256", "graph_node_sha256"}
COUNTERS = ("optimizer_updates", "pairs", "gold_pairs", "synthetic_pairs", "answer_tokens", "active_answer_tokens",
            "forward_windows", "replayed_windows", "first_pass_model_tokens", "replay_model_tokens")


@dataclass(frozen=True)
class Member:
    pair_id: str
    source: str
    weight: float


@dataclass(frozen=True)
class Batch:
    phase: str
    epoch: int
    members: tuple


def build_schedule(phases, *, effective_batch_size, seed):
    """Deterministic label-blind SHA order, all rows/epochs, no dropped remainder.

    This specifies NO actual curriculum hyperparameters. Gold/replay membership,
    weights and epochs must be preregistered externally for EACH fit node. A
    uniformly high weight on a gold-only batch cancels in a weighted mean;
    high relative gold influence needs an explicitly mixed/replayed schedule.
    """
    if (not isinstance(phases, list) or not phases or type(effective_batch_size) is not int
            or effective_batch_size < 1 or type(seed) is not int or seed < 0):
        raise ValueError("complete explicit phases, effective batch size and seed required")
    names, batches, counts, origins = set(), [], [], {}
    for phase in phases:
        if (not isinstance(phase, dict) or set(phase) != {"phase", "epochs", "members"}
                or not isinstance(phase["phase"], str) or not phase["phase"] or phase["phase"] in names
                or type(phase["epochs"]) is not int or phase["epochs"] < 1
                or not isinstance(phase["members"], list) or not phase["members"]):
            raise ValueError("unique named phases with positive full epochs and explicit membership required")
        names.add(phase["phase"]); members = []; ids = set()
        for m in phase["members"]:
            if (not isinstance(m, dict) or set(m) != {"pair_id", "source", "weight"}
                    or not isinstance(m["pair_id"], str) or not m["pair_id"] or m["pair_id"] in ids
                    or m["source"] not in {"gold", "synthetic"} or isinstance(m["weight"], bool)
                    or not isinstance(m["weight"], (int, float)) or not math.isfinite(m["weight"]) or m["weight"] <= 0):
                raise ValueError("unique TRAIN members with explicit finite positive weights and origin required")
            if m["pair_id"] in origins and origins[m["pair_id"]] != m["source"]:
                raise ValueError("pair origin cannot change between curriculum phases")
            origins[m["pair_id"]] = m["source"]
            ids.add(m["pair_id"]); members.append(Member(m["pair_id"], m["source"], float(m["weight"])))
        for epoch in range(phase["epochs"]):
            ordered = sorted(members, key=lambda m: (digest(["v7-fit-order", seed, phase["phase"], epoch, m.pair_id]), m.pair_id))
            for start in range(0, len(ordered), effective_batch_size):
                batches.append(Batch(phase["phase"], epoch, tuple(ordered[start:start + effective_batch_size])))
        counts.append({"phase": phase["phase"], "epochs": phase["epochs"], "pairs_per_epoch": len(members),
                       "gold_per_epoch": sum(m.source == "gold" for m in members),
                       "synthetic_per_epoch": sum(m.source == "synthetic" for m in members),
                       "optimizer_updates": phase["epochs"] * math.ceil(len(members) / effective_batch_size)})
    batches = tuple(batches)
    return batches, {"schedule_sha256": digest([asdict(b) for b in batches]), "seed": seed,
                     "effective_batch_size": effective_batch_size, "phases": counts,
                     "total_optimizer_updates": len(batches), "total_pair_presentations": sum(len(b.members) for b in batches),
                     "incomplete_last_batch_dropped": False, "workers_or_prefetch": 0}


def plain_tree(value, *, clone=True):
    """Clone plain CPU tensor/primitive state only; no numpy objects/classes.

    Cloning is intentional: state_dict() values otherwise alias live weights.
    Full optimizer snapshots cost memory; this is NOT an O(1)-memory claim.
    """
    import torch
    if type(value) is torch.Tensor:
        if value.device.type != "cpu" or value.layout != torch.strided or not torch.isfinite(value).all():
            raise ValueError("finite dense CPU checkpoint tensors required")
        return value.detach().clone() if clone else value
    if isinstance(value, dict):
        if any(type(k) not in {str, int} for k in value): raise ValueError("plain checkpoint keys required")
        return {k: plain_tree(v, clone=clone) for k, v in value.items()}
    if type(value) in {tuple, list}: return type(value)(plain_tree(v, clone=clone) for v in value)
    if value is None or type(value) in {str, int, bool}: return value
    if type(value) is float and math.isfinite(value): return value
    raise ValueError("only finite primitive/tensor checkpoint state is supported")


def capture_rng():
    import numpy as np
    import torch
    kind, keys, pos, has_gauss, cached = np.random.get_state()
    return {"torch_cpu": torch.get_rng_state().clone(), "python": random.getstate(),
            "numpy": {"kind": kind, "keys": [int(k) for k in keys], "position": int(pos),
                      "has_gauss": int(has_gauss), "cached_gaussian": float(cached)}}


def validate_rng(state):
    import numpy as np
    import torch
    if not isinstance(state, dict) or set(state) != {"torch_cpu", "python", "numpy"}:
        raise ValueError("complete CPU/Python/numpy RNG states required")
    a = state["numpy"]
    if (not isinstance(a, dict) or set(a) != {"kind", "keys", "position", "has_gauss", "cached_gaussian"}
            or a["kind"] != "MT19937" or not isinstance(a["keys"], list) or len(a["keys"]) != 624
            or any(type(k) is not int or not 0 <= k < 2**32 for k in a["keys"])
            or type(a["position"]) is not int or not 0 <= a["position"] <= 624
            or type(a["has_gauss"]) is not int or a["has_gauss"] not in {0, 1}
            or type(a["cached_gaussian"]) is not float or not math.isfinite(a["cached_gaussian"])):
        raise ValueError("plain exact global MT19937 state required; no external numpy Generator fallback")
    numpy_state = (a["kind"], np.array(a["keys"], dtype=np.uint32), a["position"], a["has_gauss"], a["cached_gaussian"])
    # Validate with independent generators BEFORE mutating any global state.
    np.random.RandomState(0).set_state(numpy_state)
    random.Random(0).setstate(state["python"])
    torch.Generator(device="cpu").set_state(state["torch_cpu"])
    return numpy_state


def restore_rng(state):
    import numpy as np
    import torch
    numpy_state = validate_rng(state)
    random.setstate(state["python"]); np.random.set_state(numpy_state); torch.set_rng_state(state["torch_cpu"])


def cpu_identity():
    """System metadata, not corpus IO. Only homogeneous pinned Linux CI scope."""
    from pathlib import Path
    path = Path("/proc/cpuinfo")
    if not path.is_file() or not hasattr(os, "sched_getaffinity"):
        raise ValueError("exact-resume scope requires identifiable Linux CI CPUs")
    affinity = os.sched_getaffinity(0); identities = {}
    fields = {"vendor_id", "cpu family", "model", "model name", "stepping", "flags"}
    observed = set()
    for block in path.read_text().strip().split("\n\n"):
        info = dict(line.split(":", 1) for line in block.splitlines() if ":" in line)
        info = {k.strip(): v.strip() for k, v in info.items()}
        if "processor" not in info or int(info["processor"]) not in affinity: continue
        if not fields <= set(info): raise ValueError("complete CPU vendor/family/model/stepping/ISA metadata required")
        observed.add(int(info["processor"]))
        identity = {key: info[key] for key in fields}; identity["flags"] = sorted(info["flags"].split())
        identities[digest(identity)] = identity
    if observed != affinity or len(identities) != 1:
        raise ValueError("all affinity CPUs must be identified and homogeneous; no cross-ISA continuation")
    return next(iter(identities.values()))


def runtime_fingerprint():
    import numpy as np
    import torch
    return {"python": sys.version, "torch": str(torch.__version__), "torch_git": torch.version.git_version,
            "numpy": np.__version__, "machine": platform.machine(), "libc": list(platform.libc_ver()), "CPU": cpu_identity(),
            "torch_build": torch.__config__.show(), "torch_cpu_capability": torch.backends.cpu.get_cpu_capability(),
            "threads": torch.get_num_threads(), "interop_threads": torch.get_num_interop_threads(),
            "affinity_core_count": len(os.sched_getaffinity(0)) if hasattr(os, "sched_getaffinity") else None,
            "deterministic": torch.are_deterministic_algorithms_enabled(),
            "deterministic_warn_only": torch.is_deterministic_algorithms_warn_only_enabled(),
            "mkldnn": torch.backends.mkldnn.enabled, "matmul_precision": torch.get_float32_matmul_precision(),
            "default_dtype": str(torch.get_default_dtype())}


def scheduler_signature(scheduler, optimizer):
    import torch
    types = torch.optim.lr_scheduler
    if scheduler.optimizer is not optimizer: raise ValueError("one exact optimizer/scheduler lifecycle required")
    if type(scheduler) is types.LinearLR:
        config = {"type": "LinearLR", "start_factor": scheduler.start_factor, "end_factor": scheduler.end_factor,
                  "total_iters": scheduler.total_iters}
    elif type(scheduler) is types.ConstantLR:
        config = {"type": "ConstantLR", "factor": scheduler.factor, "total_iters": scheduler.total_iters}
    elif type(scheduler) is types.SequentialLR:
        if (any(type(s) not in {types.LinearLR, types.ConstantLR} for s in scheduler._schedulers)
                or any(type(m) is not int or m <= 0 for m in scheduler._milestones)
                or list(scheduler._milestones) != sorted(set(scheduler._milestones))):
            raise ValueError("flat LinearLR/ConstantLR sequence with increasing positive milestones required")
        config = {"type": "SequentialLR", "milestones": list(scheduler._milestones),
                  "schedulers": [scheduler_signature(s, optimizer) for s in scheduler._schedulers]}
    else:
        raise ValueError("only state-dict-complete built-in LinearLR/ConstantLR/SequentialLR; no lambda/opaque scheduler")
    return config


class MILFitEngine:
    def __init__(self, model, optimizer, scheduler, phases, *, effective_batch_size, seed, binding,
                 gamma=0., positive_weight=1., max_grad_norm=1.):
        import torch
        _validate_model(model)
        if (torch.get_default_dtype() != torch.float32 or not torch.are_deterministic_algorithms_enabled()
                or torch.is_deterministic_algorithms_warn_only_enabled()
                or type(optimizer) is not torch.optim.AdamW or optimizer.state
                or any(optimizer.defaults.get(k) is not False for k in ("foreach", "fused", "capturable", "differentiable"))):
            raise ValueError("deterministic CPU fp32 with fresh explicit non-fused/non-foreach AdamW required")
        if not isinstance(binding, dict) or set(binding) != BINDING_KEYS or not all(valid_sha(v) for v in binding.values()):
            raise ValueError("complete separately authenticated plan/data/tokenizer/model/fit-node SHA binding required")
        for name, value in (("gamma", gamma), ("positive_weight", positive_weight), ("max_grad_norm", max_grad_norm)):
            if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value < 0 or (name != "gamma" and value == 0):
                raise ValueError("explicit finite supported loss/gradient knobs required")
        self.model, self.optimizer, self.scheduler = model, optimizer, scheduler
        self.batches, self.schedule_summary = build_schedule(phases, effective_batch_size=effective_batch_size, seed=seed)
        self.binding = dict(binding)
        self.gamma, self.positive_weight, self.max_grad_norm = float(gamma), float(positive_weight), float(max_grad_norm)
        names = {id(p): n for n, p in model.named_parameters()}; seen = []
        groups = []
        for group in optimizer.param_groups:
            if not group["params"] or any(id(p) not in names for p in group["params"]):
                raise ValueError("optimizer may contain every and only the trainable model parameters")
            seen.extend(id(p) for p in group["params"])
            groups.append([names[id(p)] for p in group["params"]])
        if len(seen) != len(set(seen)) or set(seen) != set(names):
            raise ValueError("each trainable parameter exactly once, in pinned optimizer group order")
        self._initial_optimizer = plain_tree(optimizer.state_dict())
        self._initial_scheduler = plain_tree(scheduler.state_dict())
        if self._initial_scheduler.get("last_epoch") != 0:
            raise ValueError("fresh scheduler at update0 required; progress belongs in authenticated checkpoint")
        self.signature = {"binding": self.binding, "schedule": self.schedule_summary,
                          "loss": {"gamma": self.gamma, "positive_weight": self.positive_weight, "max_grad_norm": self.max_grad_norm},
                          "model_state": {n: {"shape": list(t.shape), "dtype": str(t.dtype)} for n, t in model.state_dict().items()},
                          "optimizer_parameter_order": groups, "optimizer_defaults": plain_tree(optimizer.defaults),
                          "initial_optimizer": self._initial_optimizer, "scheduler": scheduler_signature(scheduler, optimizer),
                          "initial_scheduler": self._initial_scheduler, "runtime": runtime_fingerprint(),
                          "workers": 0, "checkpoint_only_after_complete_effective_batch": True}
        self.signature_sha256 = digest(self.signature)  # Initial optimizer/scheduler contain primitives, not moment tensors.
        self._cursor, self._poisoned = 0, False
        self._counts = {k: 0 for k in COUNTERS}; self._history = digest(["v7-fit-start", self.signature_sha256])
        if any(p.grad is not None for p in model.parameters()): raise ValueError("fresh lifecycle requires no preexisting gradients")

    @property
    def cursor(self): return self._cursor

    @property
    def failed(self): return self._poisoned

    def abort(self):
        """A failed persistence/driver operation must also forbid future commits."""
        self._poisoned = True
        self.optimizer.zero_grad(set_to_none=True)

    def next_batch(self):
        if self._poisoned: raise ValueError("failed fit object must be discarded; no continuation of partial work")
        if self._cursor == len(self.batches): raise ValueError("all registered batches completed; no extra epoch/step")
        return self.batches[self._cursor]

    def step(self, examples, *, journal):
        """examples are ordered (pair_id, complete_WindowPlan, answer_labels).

        journal(event) MUST durably flush/fsync in the future task runner. Its
        intent happens before numerical work; a failed commit append also
        poisons this object. Retries are NEVER automatic. Attempted partial
        compute remains in that run's journal, not silently zeroed on resume.
        """
        import torch
        batch = self.next_batch()
        if not callable(journal): raise ValueError("explicit durable fit journal callback required")
        try:
            if (not isinstance(examples, list) or len(examples) != len(batch.members)
                    or any(not isinstance(e, tuple) or len(e) != 3 or e[0] != member.pair_id
                           for e, member in zip(examples, batch.members))):
                raise ValueError("exact ordered full effective batch identities required")
            _validate_model(self.model)
            self._validate_live_lifecycle()
            if runtime_fingerprint() != self.signature["runtime"] or any(p.grad is not None for p in self.model.parameters()):
                raise ValueError("unchanged deterministic runtime and no uncommitted gradients required")
            batch_sha = digest(asdict(batch))
            journal({"phase": "batch_intent", "next_batch": self._cursor, "batch_sha256": batch_sha,
                     "parent_history_sha256": self._history})
            total_weight = math.fsum(m.weight for m in batch.members)
            if not math.isfinite(total_weight): raise ValueError("finite full effective-batch weight divisor required")
            increments = {k: 0 for k in COUNTERS}; loss = 0.
            used_lrs = [float(g["lr"]) for g in self.optimizer.param_groups]
            for (_, plan, labels), member in zip(examples, batch.members):
                result = streaming_mil_backward(self.model, plan, labels, gamma=self.gamma,
                    positive_weight=self.positive_weight, gradient_scale=member.weight / total_weight)
                loss += member.weight / total_weight * result["pair_normalized_loss"]
                increments["pairs"] += 1; increments[member.source + "_pairs"] += 1
                for key, field in (("answer_tokens", "unique_answer_tokens"), ("active_answer_tokens", "active_loss_answer_tokens"),
                        ("forward_windows", "all_context_answer_windows_forwarded"), ("replayed_windows", "winning_windows_replayed_with_backward"),
                        ("first_pass_model_tokens", "first_pass_model_tokens"), ("replay_model_tokens", "replay_model_tokens")):
                    increments[key] += result[field]
            if any(p.grad is None or not torch.isfinite(p.grad).all() for p in self.model.parameters()):
                raise ValueError("every trainable parameter must have a finite gradient before optimizer commit")
            norm = torch.nn.utils.clip_grad_norm_(self.model.parameters(), self.max_grad_norm, error_if_nonfinite=True, foreach=False)
            self.optimizer.step(); self.scheduler.step()
            if any(not torch.isfinite(p).all() for p in self.model.parameters()): raise ValueError("nonfinite post-update parameter; abort fit")
            next_lrs = [float(g["lr"]) for g in self.optimizer.param_groups]
            if any(not math.isfinite(v) or v < 0 for v in used_lrs + next_lrs) or next_lrs != self.scheduler.get_last_lr():
                raise ValueError("finite consistent committed scheduler/optimizer learning rates required")
            self.optimizer.zero_grad(set_to_none=True)
            increments["optimizer_updates"] = 1
            counts = {k: self._counts[k] + increments[k] for k in COUNTERS}
            event = {"phase": "batch_committed", "completed_batch": self._cursor, "batch_sha256": batch_sha,
                     "curriculum_phase": batch.phase, "epoch": batch.epoch, "weighted_pair_loss": loss,
                     "gradient_norm_before_clip": float(norm), "learning_rates_used": used_lrs, "next_learning_rates": next_lrs,
                     "increments": increments, "committed_counts": counts, "parent_history_sha256": self._history}
            history = digest(event); journal({**event, "history_sha256": history})
            self._counts, self._history, self._cursor = counts, history, self._cursor + 1
            return {**event, "history_sha256": history}
        except BaseException as error:
            self._poisoned = True; self.optimizer.zero_grad(set_to_none=True)
            try: journal({"phase": "batch_failed", "next_batch": self._cursor, "error_type": type(error).__name__,
                          "must_discard_fit_object": True, "parent_history_sha256": self._history})
            except BaseException: pass  # Preserve ORIGINAL failure; an absent terminal journal is not a commit.
            raise

    def snapshot(self):
        if self._poisoned: raise ValueError("failed/partially updated fit must not produce a resumable checkpoint")
        _validate_model(self.model)
        self._validate_live_lifecycle()
        if any(p.grad is not None for p in self.model.parameters()): raise ValueError("checkpoint only at complete effective-batch boundaries")
        if runtime_fingerprint() != self.signature["runtime"]: raise ValueError("runtime changed during fit")
        return plain_tree({"schema": "v7-streaming-fit-checkpoint-v1", "signature_sha256": self.signature_sha256,
                           "signature": self.signature, "next_batch": self._cursor, "committed_counts": self._counts,
                           "history_sha256": self._history, "model": dict(self.model.state_dict()),
                           "optimizer": self.optimizer.state_dict(), "scheduler": self.scheduler.state_dict(), "rng": capture_rng()})

    def _validate_live_lifecycle(self):
        names = {id(p): n for n, p in self.model.named_parameters()}
        order = [[names.get(id(p)) for p in g["params"]] for g in self.optimizer.param_groups]
        if (order != self.signature["optimizer_parameter_order"] or self.optimizer.defaults != self.signature["optimizer_defaults"]
                or {"gamma": self.gamma, "positive_weight": self.positive_weight, "max_grad_norm": self.max_grad_norm} != self.signature["loss"]):
            raise ValueError("optimizer parameter identity/order, defaults and loss knobs must remain pinned throughout fit")
        self._validate_optimizer(self.optimizer.state_dict(), self._cursor)
        self._validate_scheduler(self.scheduler.state_dict(), self._initial_scheduler, self._cursor)
        if self.scheduler.get_last_lr() != [g["lr"] for g in self.optimizer.param_groups]:
            raise ValueError("scheduler and optimizer must describe the same next update")

    def _validate_optimizer(self, state, cursor):
        import torch
        initial = self._initial_optimizer
        if (not isinstance(state, dict) or set(state) != {"state", "param_groups"}
                or len(state["param_groups"]) != len(initial["param_groups"])): raise ValueError("optimizer group/state schema differs")
        parameters = []
        for actual, expected, live in zip(state["param_groups"], initial["param_groups"], self.optimizer.param_groups):
            if (set(actual) != set(expected) or any(actual[k] != expected[k] for k in expected if k != "lr")
                    or type(actual["lr"]) not in {int, float} or not math.isfinite(actual["lr"]) or actual["lr"] < 0):
                raise ValueError("pinned optimizer parameter order/configuration differs")
            parameters.extend(zip(actual["params"], live["params"], [actual["amsgrad"]] * len(actual["params"])))
        if set(state["state"]) != ({i for i, _, _ in parameters} if cursor else set()):
            raise ValueError("one complete AdamW moment/step record for every committed parameter required")
        for index, parameter, amsgrad in parameters:
            if not cursor: break
            own = state["state"][index]
            fields = {"step", "exp_avg", "exp_avg_sq"} | ({"max_exp_avg_sq"} if amsgrad else set())
            if set(own) != fields: raise ValueError("complete AdamW moments required")
            if (type(own["step"]) is not torch.Tensor or own["step"].shape != () or own["step"].item() != cursor):
                raise ValueError("AdamW step differs from committed batch cursor")
            for key in fields - {"step"}:
                t = own[key]
                if type(t) is not torch.Tensor or t.shape != parameter.shape or t.dtype != parameter.dtype:
                    raise ValueError("AdamW moments must align to pinned model parameter order/shapes")

    def _validate_scheduler(self, state, initial, elapsed):
        if not isinstance(state, dict) or set(state) != set(initial): raise ValueError("complete scheduler state schema required")
        dynamic = {"last_epoch", "_last_lr", "_step_count", "_get_lr_called_within_step", "_schedulers"}
        if (any(state[k] != initial[k] for k in initial if k not in dynamic)
                or type(state["last_epoch"]) is not int or state["last_epoch"] != initial["last_epoch"] + elapsed
                or ("_step_count" in initial and state["_step_count"] != initial["_step_count"] + elapsed)
                or not isinstance(state.get("_last_lr"), list)
                or len(state["_last_lr"]) != len(self.optimizer.param_groups)
                or any(type(v) not in {int, float} or not math.isfinite(v) or v < 0 for v in state["_last_lr"])):
            raise ValueError("scheduler configuration/progress must match exact committed cursor")
        if "_schedulers" in initial:
            if not isinstance(state["_schedulers"], list) or len(state["_schedulers"]) != len(initial["_schedulers"]):
                raise ValueError("every sequential scheduler state required")
            milestones = initial["_milestones"]
            for i, (child, origin) in enumerate(zip(state["_schedulers"], initial["_schedulers"])):
                start = 0 if i == 0 else milestones[i - 1]
                end = milestones[i] - 1 if i < len(milestones) else elapsed
                calls = max(0, min(elapsed, end) - start + (i != 0))
                self._validate_scheduler(child, origin, calls)

    def restore(self, state):
        """Fresh object only. On restore failure DISCARD even if partly mutated.

        Instantiate the SAME optimizer and scheduler first; load their states,
        then restore RNG LAST. No weights_only=False or implicit restart.
        """
        import torch
        if self._poisoned or self._cursor or self.optimizer.state:
            raise ValueError("checkpoint restoration requires an unused fresh fit object")
        try:
            required = {"schema", "signature_sha256", "signature", "next_batch", "committed_counts", "history_sha256",
                        "model", "optimizer", "scheduler", "rng"}
            if (not isinstance(state, dict) or set(state) != required or state["schema"] != "v7-streaming-fit-checkpoint-v1"
                    or state["signature_sha256"] != self.signature_sha256 or state["signature"] != self.signature
                    or not valid_sha(state["history_sha256"]) or type(state["next_batch"]) is not int
                    or not 0 <= state["next_batch"] <= len(self.batches)):
                raise ValueError("exact source/data/model/tokenizer/schedule/runtime binding and cursor required")
            cursor = state["next_batch"]; counts = state["committed_counts"]
            if (not isinstance(counts, dict) or set(counts) != set(COUNTERS)
                    or any(type(v) is not int or v < 0 for v in counts.values()) or counts["optimizer_updates"] != cursor
                    or counts["pairs"] != sum(len(b.members) for b in self.batches[:cursor])
                    or any(counts[source + "_pairs"] != sum(m.source == source for b in self.batches[:cursor] for m in b.members)
                           for source in ("gold", "synthetic"))):
                raise ValueError("committed update/pair/source counters must match exact schedule prefix")
            if (counts["active_answer_tokens"] > counts["answer_tokens"]
                    or counts["active_answer_tokens"] < counts["pairs"]
                    or counts["replayed_windows"] < counts["pairs"] or counts["replayed_windows"] > counts["forward_windows"]
                    or counts["first_pass_model_tokens"] < counts["forward_windows"]
                    or counts["replay_model_tokens"] < counts["replayed_windows"]
                    or (cursor == 0 and (any(counts.values()) or state["history_sha256"] != self._history))):
                raise ValueError("complete consistent committed window/token accounting required")
            validate_rng(state["rng"])
            current = self.model.state_dict()
            if not isinstance(state["model"], dict) or set(state["model"]) != set(current): raise ValueError("exact model state keys required")
            for name, t in state["model"].items():
                if type(t) is not torch.Tensor or t.device.type != "cpu" or t.shape != current[name].shape or t.dtype != current[name].dtype or not torch.isfinite(t).all():
                    raise ValueError("exact finite original model tensor shapes/dtypes required")
            self._validate_optimizer(state["optimizer"], cursor)
            self._validate_scheduler(state["scheduler"], self._initial_scheduler, cursor)
            if state["scheduler"].get("_last_lr") != [g["lr"] for g in state["optimizer"]["param_groups"]]:
                raise ValueError("complete scheduler state and committed learning rates required")
            # weights_only-safe plain-tree validation (including ALL moment tensors).
            plain_tree(state, clone=False)
            self.model.load_state_dict(state["model"], strict=True)
            self.optimizer.load_state_dict(state["optimizer"]); self.scheduler.load_state_dict(state["scheduler"])
            if scheduler_signature(self.scheduler, self.optimizer) != self.signature["scheduler"]:
                raise ValueError("scheduler configuration changed in checkpoint")
            restore_rng(state["rng"])
            self._cursor, self._counts, self._history = cursor, dict(counts), state["history_sha256"]
        except BaseException:
            self._poisoned = True; self.optimizer.zero_grad(set_to_none=True)
            raise
