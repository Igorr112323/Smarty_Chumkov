"""Tiny random/authored CPU examples only, no pretrained or task fits."""
import copy
from dataclasses import asdict
import math
import pytest
from spanver import v7_fit_engine as m
from spanver.v7_inputs import digest
from v7_authored_training import (advance, assert_tree_equal, deterministic_runtime, examples, make_engine, phases)

pytestmark = pytest.mark.usefixtures("deterministic_runtime")


def test_schedule_is_explicit_full_epochs_weighted_replay_with_no_dropped_final_batch():
    before = m.capture_rng(); program = phases()
    schedule, summary = m.build_schedule(program, effective_batch_size=3, seed=20261203)
    assert_tree_equal(before, m.capture_rng())
    assert len(schedule) == 8 and summary["total_pair_presentations"] == 20
    assert summary["total_optimizer_updates"] == 8 and not summary["incomplete_last_batch_dropped"]
    assert summary["workers_or_prefetch"] == 0
    for phase in program:
        expected = {x["pair_id"]: (x["source"], x["weight"]) for x in phase["members"]}
        for epoch in range(phase["epochs"]):
            members = [x for b in schedule if b.phase == phase["phase"] and b.epoch == epoch for x in b.members]
            assert len(members) == len(expected) and {x.pair_id: (x.source, x.weight) for x in members} == expected
    reversed_members = copy.deepcopy(program)
    for p in reversed_members: p["members"].reverse()
    assert m.build_schedule(reversed_members, effective_batch_size=3, seed=20261203) == (schedule, summary)
    assert summary["schedule_sha256"] == digest([asdict(b) for b in schedule])


@pytest.mark.parametrize("kind", ["duplicate", "bad_source", "changed_source", "zero_weight", "infinite_weight", "bool_weight", "epochs", "empty"])
def test_invalid_schedule_never_silently_resamples_or_repairs(kind):
    p = phases()
    if kind == "duplicate": p[0]["members"].append(p[0]["members"][0])
    elif kind == "bad_source": p[0]["members"][0]["source"] = "val"
    elif kind == "changed_source": p[1]["members"][-1]["source"] = "gold"
    elif kind == "zero_weight": p[0]["members"][0]["weight"] = 0.
    elif kind == "infinite_weight": p[0]["members"][0]["weight"] = math.inf
    elif kind == "bool_weight": p[0]["members"][0]["weight"] = True
    elif kind == "epochs": p[0]["epochs"] = True
    else: p = []
    with pytest.raises(ValueError): m.build_schedule(p, effective_batch_size=3, seed=20261203)


@pytest.mark.parametrize("cut", [0, 1, 3, 4, 5, 7, 8])
@pytest.mark.parametrize("scheduler_kind", ["sequential", "linear", "constant"])
def test_interruption_at_update_phase_and_short_batch_boundaries_matches_every_state_and_RNG_exactly(cut, scheduler_kind):
    continuous = make_engine(scheduler_kind=scheduler_kind)
    expected_draws = advance(continuous); expected = continuous.snapshot()
    interrupted = make_engine(scheduler_kind=scheduler_kind)
    first_draws = advance(interrupted, cut); saved = interrupted.snapshot()
    resumed = make_engine(seed=998, scheduler_kind=scheduler_kind)  # Construction consumes DIFFERENT RNG; restore it LAST.
    resumed.restore(saved)
    last_draws = advance(resumed)
    assert first_draws + last_draws == expected_draws
    assert_tree_equal(expected, resumed.snapshot())
    assert expected["committed_counts"]["optimizer_updates"] == 8
    assert expected["committed_counts"]["gold_pairs"] == 6 and expected["committed_counts"]["synthetic_pairs"] == 14
    assert all(p.grad is None for p in resumed.model.parameters())
    with pytest.raises(ValueError, match="all registered"): resumed.next_batch()


def test_snapshot_clones_moments_parameters_and_rng_not_live_state_dict_aliases():
    e = make_engine(); advance(e, 1); saved = e.snapshot(); frozen = m.plain_tree(saved)
    advance(e, 1)
    assert_tree_equal(saved, frozen)
    assert any(not __import__("torch").equal(saved["model"][n], p) for n, p in e.model.state_dict().items())


@pytest.mark.parametrize("gamma,positive_weight", [(0., 1.), (2., 3.)])
def test_full_effective_batch_weights_match_joint_objective_before_clipping_and_update(gamma, positive_weight):
    import torch
    from spanver.v7_token_model import masked_token_loss
    from spanver.v7_windows import aggregate_support_bags
    e = make_engine(dropout=0., gamma=gamma, positive_weight=positive_weight); advance(e, 4)  # Enter explicit mixed gold/replay phase.
    batch = e.next_batch(); data = examples(e)
    reference_model = copy.deepcopy(e.model)
    reference_optimizer = torch.optim.AdamW(reference_model.parameters(), lr=.002, weight_decay=.01,
        foreach=False, fused=False, capturable=False, differentiable=False)
    reference_optimizer.load_state_dict(copy.deepcopy(e.optimizer.state_dict()))
    total = math.fsum(x.weight for x in batch.members); joint = 0.
    for (_, p, labels), member in zip(data, batch.members):
        outputs = [reference_model(torch.tensor([w.input_ids]), torch.tensor([w.attention_mask]))[0] for w in p.windows]
        bag = aggregate_support_bags(p, outputs)
        joint = joint + member.weight / total * masked_token_loss(bag[None], labels[None], gamma=gamma, positive_weight=positive_weight)
    joint.backward()
    norm = torch.nn.utils.clip_grad_norm_(reference_model.parameters(), e.max_grad_norm, foreach=False, error_if_nonfinite=True)
    reference_optimizer.step()
    events = []; actual = e.step(data, journal=events.append)
    assert actual["weighted_pair_loss"] == pytest.approx(float(joint.detach()), abs=1e-7)
    assert actual["gradient_norm_before_clip"] == pytest.approx(float(norm), abs=1e-6)
    for a, b in zip(e.model.parameters(), reference_model.parameters()): assert torch.allclose(a, b, atol=1e-7, rtol=1e-5)
    assert [x["phase"] for x in events] == ["batch_intent", "batch_committed"]
    assert actual["increments"]["pairs"] == len(batch.members)


@pytest.mark.parametrize("failure", ["second_backward", "nonfinite_gradient", "optimizer_partial", "scheduler_partial", "intent_journal", "commit_journal"])
def test_any_partial_backward_update_or_journal_failure_poisoned_no_cursor_advance_or_checkpoint(monkeypatch, failure):
    import torch
    e = make_engine(); before = {n: p.detach().clone() for n, p in e.model.named_parameters()}; events = []
    actual_backward = m.streaming_mil_backward; calls = []
    def backward(*args, **kwargs):
        calls.append(1)
        if failure == "second_backward" and len(calls) == 2: raise RuntimeError("authored replay failure")
        result = actual_backward(*args, **kwargs)
        if failure == "nonfinite_gradient": next(e.model.parameters()).grad.fill_(float("nan"))
        return result
    monkeypatch.setattr(m, "streaming_mil_backward", backward)
    if failure == "optimizer_partial":
        def broken_optimizer():
            with torch.no_grad(): next(e.model.parameters()).add_(1.)
            raise RuntimeError("authored partial optimizer failure")
        monkeypatch.setattr(e.optimizer, "step", broken_optimizer)
    elif failure == "scheduler_partial":
        def broken_scheduler(self): raise RuntimeError("authored post-optimizer scheduler failure")
        # Instance-level assignment adds a callable to state_dict and is
        # correctly rejected BEFORE optimizer; inject at the class instead.
        monkeypatch.setattr(type(e.scheduler), "step", broken_scheduler)
        assert set(e.scheduler.state_dict()) == set(e._initial_scheduler)
    def journal(event):
        events.append(event)
        if (failure == "intent_journal" and event["phase"] == "batch_intent") or (failure == "commit_journal" and event["phase"] == "batch_committed"):
            raise OSError("authored durable journal failure")
    with pytest.raises((ValueError, RuntimeError, OSError)) as raised: e.step(examples(e), journal=journal)
    if failure == "scheduler_partial": assert str(raised.value) == "authored post-optimizer scheduler failure"
    assert e.failed and e.cursor == 0 and all(p.grad is None for p in e.model.parameters())
    assert events[-1]["phase"] == "batch_failed" and events[-1]["must_discard_fit_object"]
    with pytest.raises(ValueError): e.snapshot()
    with pytest.raises(ValueError): e.step([], journal=events.append)
    if failure in {"second_backward", "nonfinite_gradient", "intent_journal"}:
        assert all(torch.equal(p, before[n]) for n, p in e.model.named_parameters()) and not e.optimizer.state
    else:
        assert any(not torch.equal(p, before[n]) for n, p in e.model.named_parameters())  # Cannot rollback by pretending cursor0 is resumable.


def test_wrong_batch_identity_does_not_forward_or_advance(monkeypatch):
    e = make_engine(); data = examples(e); data[0] = ("wrong", data[0][1], data[0][2])
    def refuse(*_, **__): raise AssertionError("identity validation must precede model calls")
    monkeypatch.setattr(m, "streaming_mil_backward", refuse)
    with pytest.raises(ValueError, match="identities"): e.step(data, journal=lambda _: None)
    assert e.failed and e.cursor == 0


@pytest.mark.parametrize("key", sorted(m.BINDING_KEYS))
def test_changed_data_model_tokenizer_source_plan_fit_or_graph_binding_cannot_resume(key):
    e = make_engine(); advance(e, 1); state = e.snapshot(); binding = dict(e.binding); binding[key] = "b" * 64
    fresh = make_engine(binding=binding)
    with pytest.raises(ValueError, match="binding"): fresh.restore(state)
    assert fresh.failed


@pytest.mark.parametrize("kind", ["cursor", "counts", "window_counts", "shape", "nonfinite", "optimizer_order", "moments", "moment_step", "scheduler_epoch", "scheduler_config", "python_rng", "numpy_rng", "torch_rng"])
def test_corrupt_complete_state_is_rejected_not_restarted(kind):
    import torch
    e = make_engine(); advance(e, 3); state = e.snapshot(); fresh = make_engine()
    if kind == "cursor": state["next_batch"] += 1
    elif kind == "counts": state["committed_counts"]["gold_pairs"] += 1
    elif kind == "window_counts": state["committed_counts"]["replayed_windows"] = 0
    elif kind == "shape": state["model"]["head.weight"] = state["model"]["head.weight"][:, :1]
    elif kind == "nonfinite": state["model"]["head.weight"][0, 0] = math.nan
    elif kind == "optimizer_order": state["optimizer"]["param_groups"][0]["params"].reverse()
    elif kind == "moments": state["optimizer"]["state"][0].pop("exp_avg")
    elif kind == "moment_step": state["optimizer"]["state"][0]["step"].add_(1.)
    elif kind == "scheduler_epoch": state["scheduler"]["last_epoch"] += 1
    elif kind == "scheduler_config": state["scheduler"]["_schedulers"][0]["total_iters"] += 1
    elif kind == "python_rng": state["rng"]["python"] = (9, (), None)
    elif kind == "numpy_rng": state["rng"]["numpy"]["keys"][0] = 2**32
    else: state["rng"]["torch_cpu"] = torch.zeros(3, dtype=torch.uint8)
    with pytest.raises((ValueError, RuntimeError, KeyError, TypeError)): fresh.restore(state)
    assert fresh.failed and fresh.cursor == 0
    with pytest.raises(ValueError): fresh.snapshot()


def test_parameter_group_order_change_and_schedule_change_are_not_a_new_fit_resume():
    e = make_engine(); advance(e, 1); state = e.snapshot()
    reverse = make_engine(reverse=True)
    with pytest.raises(ValueError, match="binding"): reverse.restore(state)
    program = phases(); program[1]["members"][0]["weight"] = 8.
    changed = make_engine(curriculum=program)
    with pytest.raises(ValueError, match="binding"): changed.restore(state)


def test_snapshot_with_uncommitted_gradient_or_failed_engine_cannot_be_resumable():
    import torch
    e = make_engine(); p = next(e.model.parameters()); p.grad = torch.zeros_like(p)
    with pytest.raises(ValueError, match="boundaries"): e.snapshot()
    e.abort()
    with pytest.raises(ValueError, match="failed"): e.snapshot()


def test_tiny_random_native_modernbert_resume_is_also_exact_not_only_authored_linear_model():
    continuous = make_engine(native=True); advance(continuous); expected = continuous.snapshot()
    interrupted = make_engine(native=True); advance(interrupted, 3); saved = interrupted.snapshot()
    fresh = make_engine(native=True, seed=998); fresh.restore(saved); advance(fresh)
    assert_tree_equal(expected, fresh.snapshot())
    for prefix in ("encoder.layers.0.", "encoder.layers.1.", "token_head."):
        assert any(not __import__("torch").equal(t, saved["model"][n]) for n, t in expected["model"].items() if n.startswith(prefix))


@pytest.mark.parametrize('kind', ['lambda_scheduler', 'used_optimizer', 'frozen', 'eval', 'fp64', 'missing_binding'])
def test_unsupported_or_nonfresh_training_lifecycles_are_rejected(kind):
    import torch
    e = make_engine(); scheduler = e.scheduler; binding = dict(e.binding)
    if kind == 'lambda_scheduler': scheduler = torch.optim.lr_scheduler.LambdaLR(e.optimizer, lambda _: 1.)
    elif kind == 'used_optimizer': advance(e, 1)
    elif kind == 'frozen': next(e.model.parameters()).requires_grad_(False)
    elif kind == 'eval': e.model.eval()
    elif kind == 'fp64': e.model.double()
    else: binding.pop(next(iter(binding)))
    with pytest.raises(ValueError):
        m.MILFitEngine(e.model, e.optimizer, scheduler, phases(), effective_batch_size=3, seed=20261203, binding=binding)


@pytest.mark.parametrize('kind', ['parameter_order', 'loss_knob', 'runtime'])
def test_lifecycle_or_runtime_cannot_change_silently_midfit(monkeypatch, kind):
    e = make_engine(); advance(e, 1)
    if kind == 'parameter_order': e.optimizer.param_groups[0]['params'].reverse()
    elif kind == 'loss_knob': e.gamma = 2.
    else:
        original = m.runtime_fingerprint
        monkeypatch.setattr(m, 'runtime_fingerprint', lambda: {**original(), 'threads': 999})
    with pytest.raises(ValueError): e.step(examples(e), journal=lambda _: None)
    assert e.failed and e.cursor == 1


def test_instance_scheduler_monkeypatch_is_invalid_state_and_rejected_before_any_optimizer_work(monkeypatch):
    e = make_engine()
    def invalid_instance_step(): raise RuntimeError('must not reach this invalid callable state')
    monkeypatch.setattr(e.scheduler, 'step', invalid_instance_step)
    assert 'step' in e.scheduler.state_dict() and 'step' not in e._initial_scheduler
    def refuse(*_, **__): raise AssertionError('schema guard must precede actual model forward')
    monkeypatch.setattr(m, 'streaming_mil_backward', refuse)
    with pytest.raises(ValueError, match='scheduler state schema'): e.step(examples(e), journal=lambda _: None)
    assert e.failed and e.cursor == 0 and not e.optimizer.state
