"""Original CPU, exact first-winner replay for full-coverage support MIL.

This module does no IO and is NOT a task-training entry point. It trades one
extra forward on winning windows for bounded activation memory; it never caps
context/answer coverage or attaches document labels to individual windows.

The reference objective is v7_windows.aggregate_support_bags followed by one
pair-normalized CE/focal loss. Its min(dim=0) has a first-index tie derivative.
We preserve that derivative AND PyTorch CPU dropout RNG, not just the loss.
Only stateless, CPU fp32 training modules are supported in this first version.
GPU, autocast, BatchNorm/stateful forward and concurrent optimizer use are not
silently accepted. A replay mismatch aborts the fit; never step partial grads.
"""
import math

from spanver.v7_windows import WindowPlan


def _validate_model(model):
    import torch
    if not isinstance(model, torch.nn.Module) or not model.training:
        raise ValueError("actual CPU training module required")
    params = tuple(model.parameters())
    if not params or any(p.device.type != "cpu" or p.dtype != torch.float32 or not p.requires_grad for p in params):
        raise ValueError("all parameters must be trainable CPU fp32; no mixed/frozen/GPU fallback")
    if torch.is_autocast_enabled("cpu") or not torch.is_grad_enabled():
        raise ValueError("ordinary fp32 gradient-enabled training context required")
    if any(isinstance(m, torch.nn.modules.batchnorm._BatchNorm) for m in model.modules()):
        raise ValueError("stateful BatchNorm is not supported by exact replay")
    return params


def _validate_plan(plan):
    if not isinstance(plan, WindowPlan) or not plan.windows or not plan.context_chunks or not plan.answer_chunks:
        raise ValueError("complete full-coverage window plan required")
    ncontext = len(plan.context_chunks)
    if len(plan.windows) != ncontext * len(plan.answer_chunks):
        raise ValueError("full ordered context x answer product required")
    for chunks, count in ((plan.context_chunks, len(plan.context.ids)), (plan.answer_chunks, len(plan.answer.ids))):
        previous_start, previous_end = -1, 0
        for interval in chunks:
            if (not isinstance(interval, (tuple, list)) or len(interval) != 2
                    or any(type(i) is not int for i in interval)):
                raise ValueError("integer original chunk ranges required")
            a, b = interval
            if not 0 <= a < b <= count or a <= previous_start or a > previous_end or b <= previous_end:
                raise ValueError("original chunks must progress with full coverage, never a capped subset")
            previous_start, previous_end = a, b
        if chunks[0][0] != 0 or previous_end != count:
            raise ValueError("every original context and answer token must be covered")
    if (len(plan.answer_owners) != len(plan.answer.ids)
            or any(type(i) is not int or i not in range(len(plan.answer_chunks)) for i in plan.answer_owners)):
        raise ValueError("one explicit valid owner per original answer token required")
    if type(plan.max_length) is not int or plan.max_length < 5:
        raise ValueError("explicit bounded native window length required")
    cls_id, sep_id = plan.windows[0].input_ids[0], plan.windows[0].input_ids[-1]
    if any(type(i) is not int or i < 0 for i in (cls_id, sep_id)) or cls_id == sep_id:
        raise ValueError("distinct native integer special IDs required")
    owners = []
    for aidx, arange in enumerate(plan.answer_chunks):
        group = plan.windows[aidx * ncontext:(aidx + 1) * ncontext]
        owned = tuple(i for i in range(*arange) if plan.answer_owners[i] == aidx)
        owners.extend(owned)
        for cidx, window in enumerate(group):
            crange = plan.context_chunks[cidx]
            start = crange[1] - crange[0] + 2
            expected = (cls_id, *plan.context.ids[slice(*crange)], sep_id, *plan.answer.ids[slice(*arange)], sep_id)
            offsets = ((0, 0), *plan.context.offsets[slice(*crange)], (0, 0), *plan.answer.offsets[slice(*arange)], (0, 0))
            sequences = (None, *([0] * (crange[1] - crange[0])), None, *([1] * (arange[1] - arange[0])), None)
            if (window.context_index != cidx or window.answer_index != aidx or window.context_range != crange
                    or window.answer_range != arange or window.owned_answer_indices != owned
                    or window.owned_positions != tuple(start + i - arange[0] for i in owned)
                    or window.answer_positions != tuple(range(start, start + arange[1] - arange[0]))
                    or window.answer_token_indices != tuple(range(*arange)) or window.offsets != offsets
                    or window.sequence_ids != sequences or len(expected) > plan.max_length
                    or window.input_ids != expected or window.attention_mask != (1,) * len(expected)):
                raise ValueError("unchanged native IDs/offsets, ordered bags and unique owners required")
    if sorted(owners) != list(range(len(plan.answer.ids))):
        raise ValueError("every original answer token must have one label owner")


def _logits(model, window):
    import torch
    ids = torch.tensor([window.input_ids], dtype=torch.long)
    mask = torch.tensor([window.attention_mask], dtype=torch.long)
    logits = model(ids, mask)
    if (not isinstance(logits, torch.Tensor) or tuple(logits.shape) != (1, len(window.input_ids), 2)
            or logits.device.type != "cpu" or logits.dtype != torch.float32 or not torch.isfinite(logits).all()):
        raise ValueError("finite CPU fp32 native two-logit emissions required")
    return logits[0]


def streaming_mil_backward(model, plan, labels, *, gamma=0.0, positive_weight=1.0, gradient_scale=1.0):
    """Accumulate the exact one-pair MIL derivative; NEVER zero/step parameters.

    gradient_scale is an externally preregistered weight / accumulation divisor.
    A one-pair 'gold weight' inside a normalized weighted mean would cancel; the
    trainer must instead normalize the entire effective batch's weights first.
    Labels are original answer-token labels only, never context/window labels.

    Existing parameter gradients are accumulated. On ANY error callers must
    discard partial gradients and mark the fit failed, not save a continuation
    cursor or optimizer-step them. Global RNG advances as for the complete first
    pass only; replay does not consume a second set of dropout samples.
    """
    import torch
    from spanver.v7_token_model import masked_token_loss
    _validate_model(model)
    _validate_plan(plan)
    if (isinstance(gradient_scale, bool) or not isinstance(gradient_scale, (int, float))
            or not math.isfinite(gradient_scale) or gradient_scale <= 0):
        raise ValueError("finite positive effective-batch gradient scale required")
    if (not isinstance(labels, torch.Tensor) or labels.dtype not in {torch.int32, torch.int64}
            or labels.device.type != "cpu" or labels.shape != (len(plan.answer.ids),)
            or not ((labels == -100) | (labels == 0) | (labels == 1)).all() or not (labels != -100).any()):
        raise ValueError("complete original integer answer labels with at least one active token required")
    # Validate loss knobs before the model sees any window.
    masked_token_loss(torch.zeros((1, len(labels), 2)), labels[None], gamma=gamma, positive_weight=positive_weight)
    best = torch.full((len(labels),), float("inf"))
    winners = torch.full((len(labels),), -1, dtype=torch.long)
    states, recorded = [], []
    # Keep small RNG states and owned emissions, not full window activations.
    with torch.no_grad():
        for index, window in enumerate(plan.windows):
            states.append(torch.get_rng_state().clone())
            output = _logits(model, window)
            positions = torch.tensor(window.owned_positions, dtype=torch.long)
            original = torch.tensor(window.owned_answer_indices, dtype=torch.long)
            delta = output[positions, 1] - output[positions, 0]
            recorded.append(delta.detach().clone())
            improve = delta < best[original]  # Strict < preserves FIRST context on exact ties.
            owned = original[improve]
            best[owned] = delta[improve]
            winners[owned] = index
    if not torch.isfinite(best).all() or (winners < 0).any():
        raise ValueError("all context windows and original answer tokens must participate")
    delta_leaf = best.detach().requires_grad_()
    bag = torch.stack((-.5 * delta_leaf, .5 * delta_leaf), dim=-1)
    loss = masked_token_loss(bag[None], labels[None], gamma=gamma, positive_weight=positive_weight)
    derivative, = torch.autograd.grad(loss * float(gradient_scale), delta_leaf)
    replayed, replay_tokens = 0, 0
    for index, window in enumerate(plan.windows):
        original = torch.tensor(window.owned_answer_indices, dtype=torch.long)
        selected = winners[original] == index
        # Ignored labels have a zero derivative, but a winning window is still
        # replayed if needed by ANY active owned token. No label-guided coverage.
        if not (selected & (labels[original] != -100)).any():
            continue
        with torch.random.fork_rng(devices=[]):
            torch.set_rng_state(states[index])
            output = _logits(model, window)
            positions = torch.tensor(window.owned_positions, dtype=torch.long)
            delta = output[positions, 1] - output[positions, 0]
            if not torch.equal(delta.detach(), recorded[index]):
                raise ValueError("replay output changed: stateful/non-deterministic forward; abort, do not optimizer-step")
            (delta[selected] * derivative[original[selected]]).sum().backward()
        replayed += 1
        replay_tokens += len(window.input_ids)
    if not replayed:
        raise ValueError("at least one genuine full-encoder replay backward required")
    return {"pair_normalized_loss": float(loss.detach()), "gradient_scale": float(gradient_scale),
            "all_context_answer_windows_forwarded": len(plan.windows), "winning_windows_replayed_with_backward": replayed,
            "first_pass_model_tokens": sum(len(w.input_ids) for w in plan.windows), "replay_model_tokens": replay_tokens,
            "unique_answer_tokens": len(labels), "active_loss_answer_tokens": int((labels != -100).sum()),
            "context_window_caps_applied": False, "global_rng_advanced_by_replay": False,
            "gradient_equivalence_requires_stateless_exact_replay": True,
            "optimizer_step_performed": False, "contract_speed_gate_measured": False}
