# SPDX-License-Identifier: MIT
"""Isolated wave5 start/end experiment; the binary MIL/evaluator stay frozen.

Two independent binary heads, not token membership disguised as boundaries.
Full context x answer coverage, first-context minimum and exact dropout replay
are retained independently for each head. No file, corpus or network IO here.
"""
from dataclasses import asdict
import math

from spanver.v7_inputs import digest
from spanver.v7_fit_engine import MILFitEngine, COUNTERS, runtime_fingerprint
from spanver.v7_streaming_mil import _validate_model, _validate_plan


def build_boundary_classifier(encoder):
    import torch
    from torch import nn
    hidden = getattr(getattr(encoder, 'config', None), 'hidden_size', None)
    if not isinstance(encoder, nn.Module) or type(hidden) is not int or hidden < 1:
        raise ValueError('parameterized native encoder with hidden_size required')

    class StartEndClassifier(nn.Module):
        def __init__(self):
            super().__init__()
            self.encoder = encoder
            for parameter in encoder.parameters():
                parameter.requires_grad_(True)
            # [not_start, start, not_end, end]; all four parameters are trained.
            self.token_head = nn.Linear(hidden, 4)

        def forward(self, input_ids, attention_mask):
            states = self.encoder(input_ids=input_ids, attention_mask=attention_mask).last_hidden_state
            logits = self.token_head(states)
            if logits.shape != (*input_ids.shape, 4) or not torch.isfinite(logits).all():
                raise ValueError('finite explicit start/end logits required')
            return logits
    return StartEndClassifier()


def boundary_labels(answer, offsets, spans):
    """Inclusive character gold -> first/last overlapping ORIGINAL subword.

    No rounding of gold coordinates or membership-edge inference: separate
    touching spans keep their separate supplied endpoints. A subword whose
    offsets repeat shares the endpoint target, so Unicode splits are not lost.
    """
    from spanver.v7_token_labels import answer_labels
    answer_labels(answer, offsets, [1] * len(offsets), [1] * len(offsets), spans)
    result = [[0, 0] for _ in offsets]
    for span in spans:
        touched = [i for i, (a, b) in enumerate(offsets) if a <= span['end'] and b > span['start']]
        if not touched:
            raise ValueError('every gold span needs original start/end coverage')
        first, last = offsets[touched[0]], offsets[touched[-1]]
        for i in touched:
            if tuple(offsets[i]) == tuple(first): result[i][0] = 1
            if tuple(offsets[i]) == tuple(last): result[i][1] = 1
    return result


def boundary_loss(deltas, labels, *, positive_weight=1., gamma=0.):
    import torch
    from spanver.v7_token_model import masked_token_loss
    if deltas.ndim != 2 or deltas.shape[1] != 2 or labels.shape != deltas.shape:
        raise ValueError('two explicit endpoint labels per original answer token required')
    losses = []
    for channel in range(2):
        value = deltas[:, channel]
        logits = torch.stack((-.5 * value, .5 * value), dim=-1)[None]
        losses.append(masked_token_loss(logits, labels[:, channel][None], positive_weight=positive_weight, gamma=gamma))
    return (losses[0] + losses[1]) / 2.


def _deltas(model, window):
    import torch
    logits = model(torch.tensor([window.input_ids]), torch.tensor([window.attention_mask]))
    if (logits.shape != (1, len(window.input_ids), 4) or logits.dtype != torch.float32
            or logits.device.type != 'cpu' or not torch.isfinite(logits).all()):
        raise ValueError('native CPU fp32 four-logit start/end output required')
    logits = logits[0].reshape(len(window.input_ids), 2, 2)
    return logits[..., 1] - logits[..., 0]


def aggregate_boundary(model, plan):
    """Inference aggregation, SAME first-min per endpoint as training."""
    import torch
    _validate_plan(plan)
    best = torch.full((len(plan.answer.ids), 2), float('inf'))
    with torch.no_grad():
        for window in plan.windows:
            original = torch.tensor(window.owned_answer_indices)
            value = _deltas(model, window)[list(window.owned_positions)]
            best[original] = torch.minimum(best[original], value)
    if not torch.isfinite(best).all(): raise ValueError('complete endpoint coverage required')
    return best


def streaming_boundary_backward(model, plan, labels, *, gamma=0., positive_weight=1., gradient_scale=1.):
    import torch
    _validate_model(model); _validate_plan(plan)
    if (not isinstance(labels, torch.Tensor) or labels.dtype not in {torch.int32, torch.int64}
            or labels.device.type != 'cpu' or labels.shape != (len(plan.answer.ids), 2)
            or not ((labels == -100) | (labels == 0) | (labels == 1)).all()
            or not (labels != -100).any(dim=0).all() or isinstance(gradient_scale, bool)
            or not math.isfinite(gradient_scale) or gradient_scale <= 0):
        raise ValueError('complete integer start/end labels and finite positive gradient scale required')
    boundary_loss(torch.zeros(labels.shape), labels, positive_weight=positive_weight, gamma=gamma)
    best = torch.full(labels.shape, float('inf'))
    winners = torch.full(labels.shape, -1, dtype=torch.long)
    states, recorded = [], []
    with torch.no_grad():
        for index, window in enumerate(plan.windows):
            states.append(torch.get_rng_state().clone())
            original = torch.tensor(window.owned_answer_indices)
            delta = _deltas(model, window)[list(window.owned_positions)]
            recorded.append(delta.clone())
            improve = delta < best[original]  # Strict < => same first-context tie derivative.
            best[original] = torch.where(improve, delta, best[original])
            winners[original] = torch.where(improve, index, winners[original])
    if not torch.isfinite(best).all() or (winners < 0).any():
        raise ValueError('no endpoint/window truncation allowed')
    leaf = best.detach().requires_grad_()
    loss = boundary_loss(leaf, labels, positive_weight=positive_weight, gamma=gamma)
    derivative, = torch.autograd.grad(loss * gradient_scale, leaf)
    replayed = replay_tokens = 0
    for index, window in enumerate(plan.windows):
        original = torch.tensor(window.owned_answer_indices)
        selected = winners[original] == index
        if not (selected & (labels[original] != -100)).any(): continue
        with torch.random.fork_rng(devices=[]):
            torch.set_rng_state(states[index])
            delta = _deltas(model, window)[list(window.owned_positions)]
            if not torch.equal(delta.detach(), recorded[index]):
                raise ValueError('boundary replay changed; abort without optimizer commit')
            (delta[selected] * derivative[original][selected]).sum().backward()
        replayed += 1; replay_tokens += len(window.input_ids)
    if not replayed: raise ValueError('actual full-encoder boundary backward required')
    return {'pair_normalized_loss': float(loss.detach()), 'all_context_answer_windows_forwarded': len(plan.windows),
            'winning_windows_replayed_with_backward': replayed,
            'first_pass_model_tokens': sum(len(w.input_ids) for w in plan.windows), 'replay_model_tokens': replay_tokens,
            'unique_answer_tokens': len(labels), 'active_loss_answer_tokens': int((labels != -100).any(dim=1).sum()),
            'global_rng_advanced_by_replay': False, 'explicit_start_end_heads': True}


class BoundaryFitEngine(MILFitEngine):
    """Same pinned optimizer/checkpoint lifecycle; ONLY the objective is new.

    The frozen parent's validation, snapshot and restore are inherited intact.
    step is kept explicit to avoid process-global patches of the binary path.
    The recipe/model/membership binding identifies this scientific objective.
    """
    def step(self, examples, *, journal):
        import torch
        batch = self.next_batch()
        if not callable(journal): raise ValueError('durable fit journal required')
        try:
            if (not isinstance(examples, list) or len(examples) != len(batch.members)
                    or any(not isinstance(e, tuple) or len(e) != 3 or e[0] != m.pair_id
                           for e, m in zip(examples, batch.members))):
                raise ValueError('exact ordered complete batch identities required')
            _validate_model(self.model); self._validate_live_lifecycle()
            if runtime_fingerprint() != self.signature['runtime'] or any(p.grad is not None for p in self.model.parameters()):
                raise ValueError('unchanged deterministic runtime; no uncommitted gradients')
            batch_sha = digest(asdict(batch))
            journal({'phase': 'batch_intent', 'next_batch': self._cursor, 'batch_sha256': batch_sha,
                     'parent_history_sha256': self._history})
            total = math.fsum(m.weight for m in batch.members)
            if not math.isfinite(total): raise ValueError('finite batch divisor required')
            increments = {k: 0 for k in COUNTERS}; loss = 0.
            used_lrs = [float(g['lr']) for g in self.optimizer.param_groups]
            for (_, plan, labels), member in zip(examples, batch.members):
                result = streaming_boundary_backward(self.model, plan, labels, gamma=self.gamma,
                    positive_weight=self.positive_weight, gradient_scale=member.weight / total)
                loss += member.weight / total * result['pair_normalized_loss']
                increments['pairs'] += 1; increments[member.source + '_pairs'] += 1
                for key, field in (('answer_tokens', 'unique_answer_tokens'), ('active_answer_tokens', 'active_loss_answer_tokens'),
                        ('forward_windows', 'all_context_answer_windows_forwarded'), ('replayed_windows', 'winning_windows_replayed_with_backward'),
                        ('first_pass_model_tokens', 'first_pass_model_tokens'), ('replay_model_tokens', 'replay_model_tokens')):
                    increments[key] += result[field]
            if any(p.grad is None or not torch.isfinite(p.grad).all() for p in self.model.parameters()):
                raise ValueError('every encoder and endpoint parameter needs a finite gradient')
            norm = torch.nn.utils.clip_grad_norm_(self.model.parameters(), self.max_grad_norm, error_if_nonfinite=True, foreach=False)
            self.optimizer.step(); self.scheduler.step()
            if any(not torch.isfinite(p).all() for p in self.model.parameters()): raise ValueError('nonfinite post-update weights')
            next_lrs = [float(g['lr']) for g in self.optimizer.param_groups]
            if (any(not math.isfinite(v) or v < 0 for v in used_lrs + next_lrs)
                    or next_lrs != self.scheduler.get_last_lr()): raise ValueError('inconsistent committed scheduler')
            self.optimizer.zero_grad(set_to_none=True); increments['optimizer_updates'] = 1
            counts = {k: self._counts[k] + increments[k] for k in COUNTERS}
            event = {'phase': 'batch_committed', 'completed_batch': self._cursor, 'batch_sha256': batch_sha,
                     'curriculum_phase': batch.phase, 'epoch': batch.epoch, 'weighted_pair_loss': loss,
                     'gradient_norm_before_clip': float(norm), 'learning_rates_used': used_lrs, 'next_learning_rates': next_lrs,
                     'increments': increments, 'committed_counts': counts, 'parent_history_sha256': self._history}
            history = digest(event); journal({**event, 'history_sha256': history})
            self._counts, self._history, self._cursor = counts, history, self._cursor + 1
            return {**event, 'history_sha256': history}
        except BaseException as error:
            self.abort()
            try:
                journal({'phase': 'batch_failed', 'next_batch': self._cursor, 'error_type': type(error).__name__,
                         'must_discard_fit_object': True, 'parent_history_sha256': self._history})
            except BaseException: pass
            raise
