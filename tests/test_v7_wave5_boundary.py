# SPDX-License-Identifier: MIT
"""Authored tiny tensors/strings only; no campaign/pretrained IO."""
from copy import deepcopy
import re

import pytest
import torch

from spanver import v7_boundary as b
from spanver.v7_inputs import digest
from tools.v7_checkpoint import save_checkpoint, load_checkpoint
from v7_authored_training import model as binary_model, plan, deterministic_runtime, assert_tree_equal


def learner(dropout=.25):
    m = binary_model(dropout)
    m.head = torch.nn.Linear(8, 4)
    return m


def labels(p):
    result = torch.zeros((len(p.answer.ids), 2), dtype=torch.long)
    result[1, 0] = 1; result[3, 1] = 1
    result[2] = -100
    return result


def reference(model, p, targets, *, gamma=0.):
    emissions = [b._deltas(model, window)[list(window.owned_positions)] for window in p.windows]
    values = []
    for original in range(len(p.answer.ids)):
        choices = [emissions[k][list(window.owned_answer_indices).index(original)]
                   for k, window in enumerate(p.windows) if original in window.owned_answer_indices]
        values.append(torch.stack(choices).min(dim=0).values)
    return b.boundary_loss(torch.stack(values), targets, gamma=gamma, positive_weight=2.5)


def test_exact_inclusive_spans_have_separate_start_end_targets():
    answer = '😀 факт ещё факт'
    offsets = [(0, 1), (0, 1), (2, 6), (7, 10), (11, 15)]
    spans = [{'start': 0, 'end': 5, 'text': answer[0:6], 'type': 'contradiction'},
             {'start': 7, 'end': 14, 'text': answer[7:15], 'type': 'contradiction'}]
    result = b.boundary_labels(answer, offsets, spans)
    assert result == [[1, 0], [1, 0], [0, 1], [1, 0], [0, 1]]
    assert b.boundary_labels(answer, offsets, []) == [[0, 0]] * 5
    with pytest.raises(ValueError): b.boundary_labels(answer, offsets, [{**spans[0], 'text': 'WRONG'}])


@pytest.mark.parametrize('gamma', [0., 2.])
@pytest.mark.parametrize('dropout', [0., .3])
def test_endpoint_streaming_matches_full_graph_gradients_and_rng(deterministic_runtime, gamma, dropout):
    torch.manual_seed(931); first = learner(dropout); second = deepcopy(first); p = plan(); y = labels(p)
    rng = torch.get_rng_state().clone()
    loss = reference(first, p, y, gamma=gamma); (loss * .37).backward(); after = torch.get_rng_state().clone()
    torch.set_rng_state(rng)
    result = b.streaming_boundary_backward(second, p, y, gamma=gamma, positive_weight=2.5, gradient_scale=.37)
    assert result['pair_normalized_loss'] == pytest.approx(float(loss.detach()), abs=2e-7)
    assert result['all_context_answer_windows_forwarded'] == len(p.windows)
    assert torch.equal(torch.get_rng_state(), after)
    for a, c in zip(first.parameters(), second.parameters()):
        torch.testing.assert_close(a.grad, c.grad, atol=2e-7, rtol=3e-6)
    torch.testing.assert_close(torch.sigmoid(b.aggregate_boundary(second.eval(), p)),
                               torch.sigmoid(b.aggregate_boundary(first.eval(), p)), atol=0, rtol=0)


def engine():
    from spanver.v7_fit_engine import BINDING_KEYS
    torch.manual_seed(887); m = learner()
    optimizer = torch.optim.AdamW(m.parameters(), lr=.002, foreach=False, fused=False, capturable=False, differentiable=False)
    scheduler = torch.optim.lr_scheduler.LinearLR(optimizer, start_factor=1., end_factor=.1, total_iters=6)
    phases = [{'phase': 'AUTHORED-ENDPOINTS', 'epochs': 2,
               'members': [{'pair_id': 'authored'+str(i), 'source': 'gold', 'weight': 2.} for i in range(3)]}]
    binding = {key: digest(['AUTHORED-NOT-TASK', key]) for key in BINDING_KEYS}
    return b.BoundaryFitEngine(m, optimizer, scheduler, phases, effective_batch_size=2, seed=11, binding=binding, positive_weight=2.5)


def step(engine, journal):
    p = plan(); return engine.step([(m.pair_id, p, labels(p)) for m in engine.next_batch().members], journal=journal)


def test_boundary_engine_durable_commit_checkpoint_and_exact_resume(tmp_path, deterministic_runtime):
    first = engine(); a = []; step(first, a.append); step(first, a.append)
    checkpoint = save_checkpoint(first, tmp_path/'checkpoint')
    for _ in range(2): step(first, a.append)
    expected = first.snapshot()
    resumed = engine(); load_checkpoint(resumed, tmp_path/'checkpoint', expected_manifest_sha256=checkpoint['manifest_sha256'])
    events = []
    for _ in range(2): step(resumed, events.append)
    assert_tree_equal(expected, resumed.snapshot())
    assert [e['completed_batch'] for e in events if e['phase'] == 'batch_committed'] == [2, 3]
    assert all(e['history_sha256'] == digest({k: v for k, v in e.items() if k != 'history_sha256'})
               for e in events if e['phase'] == 'batch_committed')


def test_wrong_membership_labels_cannot_silently_train_boundary_heads(deterministic_runtime):
    m = learner(); p = plan()
    with pytest.raises(ValueError, match='complete integer start/end'):
        b.streaming_boundary_backward(m, p, torch.zeros(len(p.answer.ids), dtype=torch.long))
    fit = engine()
    def fail_commit(event):
        if event['phase'] == 'batch_committed': raise OSError('AUTHORED disk failure')
    with pytest.raises(OSError): step(fit, fail_commit)
    assert fit.failed and fit.cursor == 0
    with pytest.raises(ValueError): fit.snapshot()
