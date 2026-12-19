"""All strings, token IDs and randomly initialized learners here are authored."""
import copy
from dataclasses import replace
import re
import pytest
from spanver import v7_windows as w
from spanver.v7_streaming_mil import streaming_mil_backward
from spanver.v7_token_model import masked_token_loss


def plan():
    def stream(text, first):
        offsets = [(m.start(), m.end()) for m in re.finditer(r"\S+", text)]
        return w.TokenStream(text, tuple(range(first, first + len(offsets))), offsets)
    return w.build_window_plan(stream("факт рано помеха потом факт очень поздно", 4),
        stream("📎 верно 12 ещё 12 и конец", 25), cls_id=1, sep_id=2, max_length=10,
        context_capacity=4, answer_capacity=3, context_overlap=2, answer_overlap=1)


def learner(dropout=.35):
    import torch
    class AuthoredContextualLearner(torch.nn.Module):
        def __init__(self):
            super().__init__()
            self.emb = torch.nn.Embedding(64, 12)
            self.linear = torch.nn.Linear(12, 12)
            self.dropout = torch.nn.Dropout(dropout)
            self.head = torch.nn.Linear(12, 2)
            self.calls = []
        def forward(self, ids, mask):
            self.calls.append((torch.is_grad_enabled(), ids.shape[1]))
            x = self.emb(ids)
            context = (x * mask[..., None]).sum(1, keepdim=True) / mask.sum(1, keepdim=True)[..., None]
            return self.head(self.dropout(torch.tanh(self.linear(x + context))))
    return AuthoredContextualLearner().train()


def reference(model, p, labels, *, gamma=0., positive_weight=1.):
    import torch
    emissions = []
    for win in p.windows:
        emissions.append(model(torch.tensor([win.input_ids]), torch.tensor([win.attention_mask]))[0])
    logits = w.aggregate_support_bags(p, emissions)
    return masked_token_loss(logits[None], labels[None], gamma=gamma, positive_weight=positive_weight)


@pytest.mark.parametrize("dropout", [0., .4])
@pytest.mark.parametrize("gamma,positive_weight", [(0., 1.), (2., 3.)])
def test_streaming_matches_entire_bag_loss_gradients_parameter_step_and_dropout_rng(dropout, gamma, positive_weight):
    import torch
    torch.manual_seed(771)
    p = plan()
    a = learner(dropout)
    b = copy.deepcopy(a)
    labels = torch.tensor([0, 1, -100, 0, 1, 0, 1])
    initial = {name: param.detach().clone() for name, param in a.named_parameters()}
    opta = torch.optim.AdamW(a.parameters(), lr=1e-3, foreach=False)
    optb = torch.optim.AdamW(b.parameters(), lr=1e-3, foreach=False)
    torch.manual_seed(313)
    expected_loss = reference(a, p, labels, gamma=gamma, positive_weight=positive_weight)
    (expected_loss * .25).backward()
    expected_rng = torch.get_rng_state().clone()
    torch.manual_seed(313)
    actual = streaming_mil_backward(b, p, labels, gamma=gamma, positive_weight=positive_weight, gradient_scale=.25)
    assert actual["pair_normalized_loss"] == float(expected_loss.detach())
    assert torch.equal(expected_rng, torch.get_rng_state())
    for (name, pa), (_, pb) in zip(a.named_parameters(), b.named_parameters()):
        assert pa.grad is not None and pb.grad is not None
        assert torch.allclose(pa.grad, pb.grad, atol=1e-7, rtol=1e-5), name
    assert actual["all_context_answer_windows_forwarded"] == len(p.windows)
    assert actual["first_pass_model_tokens"] == p.audit()["actual_unpadded_model_tokens_including_overlap_and_specials"]
    assert 0 < actual["winning_windows_replayed_with_backward"] <= len(p.windows)
    assert all(enabled is False for enabled, _ in b.calls[:len(p.windows)])
    assert all(enabled is True for enabled, _ in b.calls[len(p.windows):])
    assert len(b.calls) == len(p.windows) + actual["winning_windows_replayed_with_backward"]
    assert actual["optimizer_step_performed"] is False
    assert all(torch.equal(param, initial[name]) for name, param in b.named_parameters())
    opta.step(); optb.step()
    assert any(not torch.equal(param, initial[name]) for name, param in b.named_parameters())
    for pa, pb in zip(a.parameters(), b.parameters()):
        assert torch.allclose(pa, pb, atol=1e-7, rtol=1e-5)


def test_exact_ties_replay_first_context_only_and_do_not_duplicate_pair_weight():
    import torch
    p = plan(); model = learner(0.)
    with torch.no_grad():
        for parameter in model.parameters():
            parameter.zero_()
    labels = torch.tensor([0, 1, 0, 0, 1, 0, 1])
    result = streaming_mil_backward(model, p, labels)
    assert result["winning_windows_replayed_with_backward"] == len(p.answer_chunks)
    assert result["active_loss_answer_tokens"] == len(p.answer.ids)
    expected = [len(p.windows[i * len(p.context_chunks)].input_ids) for i in range(len(p.answer_chunks))]
    assert [length for enabled, length in model.calls if enabled] == expected
    assert result["pair_normalized_loss"] == pytest.approx(.69314718)


def test_effective_batch_weights_are_normalized_outside_individual_pairs():
    import torch
    p = plan(); a = learner(0.); b = copy.deepcopy(a)
    y1 = torch.tensor([0, 1, 0, 1, 0, 1, 0]); y2 = 1 - y1
    loss1 = reference(a, p, y1); loss2 = reference(a, p, y2)
    (.8 * loss1 + .2 * loss2).backward()
    streaming_mil_backward(b, p, y1, gradient_scale=.8)
    streaming_mil_backward(b, p, y2, gradient_scale=.2)
    for pa, pb in zip(a.parameters(), b.parameters()):
        assert torch.allclose(pa.grad, pb.grad, atol=1e-7, rtol=1e-5)


def test_ignored_answer_tokens_do_not_skip_any_first_pass_context_window():
    import torch
    p = plan(); model = learner(.2)
    labels = torch.full((len(p.answer.ids),), -100, dtype=torch.long); labels[-1] = 1
    result = streaming_mil_backward(model, p, labels)
    assert len([1 for enabled, _ in model.calls if not enabled]) == len(p.windows)
    assert result["active_loss_answer_tokens"] == 1 and result["unique_answer_tokens"] == 7


@pytest.mark.parametrize("patch", ["eval", "frozen", "fp64", "bad_labels", "all_ignored", "scale", "shape", "order", "omission"])
def test_bad_scope_shapes_training_state_and_incomplete_bags_fail_before_forward(patch):
    import torch
    p = plan(); model = learner(); labels = torch.zeros(len(p.answer.ids), dtype=torch.long); extra = {}
    if patch == "eval": model.eval()
    elif patch == "frozen": next(model.parameters()).requires_grad_(False)
    elif patch == "fp64": model.double()
    elif patch == "bad_labels": labels[0] = 2
    elif patch == "all_ignored": labels.fill_(-100)
    elif patch == "scale": extra["gradient_scale"] = True
    elif patch == "shape": labels = labels[:-1]
    elif patch == "order": p = replace(p, windows=tuple(reversed(p.windows)))
    else: p = replace(p, windows=p.windows[:-1])
    with pytest.raises(ValueError):
        streaming_mil_backward(model, p, labels, **extra)
    assert model.calls == []


def test_nonreplayed_stateful_forward_is_rejected_not_silently_approximated():
    import torch
    class Stateful(learner().__class__):
        def __init__(self):
            super().__init__(); self.count = 0
        def forward(self, ids, mask):
            self.count += 1
            x = super().forward(ids, mask)
            return x + torch.tensor([0., float(self.count)])
    p = plan(); model = Stateful()
    with pytest.raises(ValueError, match="replay output changed"):
        streaming_mil_backward(model, p, torch.zeros(len(p.answer.ids), dtype=torch.long))


def test_tiny_native_modernbert_replay_has_full_first_last_head_gradients_and_reference_equivalence():
    import torch
    from transformers import ModernBertConfig, ModernBertModel
    from spanver.v7_token_model import build_token_classifier
    torch.set_num_threads(1); torch.manual_seed(781)
    config = ModernBertConfig(vocab_size=64, hidden_size=16, intermediate_size=32, num_hidden_layers=2,
        num_attention_heads=2, max_position_embeddings=128, local_attention=8, global_attn_every_n_layers=2,
        reference_compile=False, attention_dropout=.1, embedding_dropout=.1, mlp_dropout=.1,
        pad_token_id=0, cls_token_id=1, sep_token_id=2)
    config._attn_implementation = "eager"
    a = build_token_classifier(ModernBertModel(config)).train(); b = copy.deepcopy(a)
    p = plan(); labels = torch.tensor([0, 1, 0, 0, 1, 0, 1])
    torch.manual_seed(345); expected = reference(a, p, labels); expected.backward()
    rng = torch.get_rng_state().clone()
    torch.manual_seed(345); actual = streaming_mil_backward(b, p, labels)
    assert actual["pair_normalized_loss"] == float(expected.detach()) and torch.equal(rng, torch.get_rng_state())
    for (name, pa), (_, pb) in zip(a.named_parameters(), b.named_parameters()):
        assert pa.grad is not None and pb.grad is not None, name
        assert torch.allclose(pa.grad, pb.grad, atol=2e-7, rtol=1e-5), name
    for prefix in ("encoder.layers.0.", "encoder.layers.1.", "token_head."):
        assert any(p.grad is not None and torch.count_nonzero(p.grad) for n, p in b.named_parameters() if n.startswith(prefix))


def test_no_grad_and_cpu_autocast_are_not_accepted_as_training():
    import torch
    p = plan(); model = learner(); labels = torch.zeros(len(p.answer.ids), dtype=torch.long)
    with torch.no_grad(), pytest.raises(ValueError, match="fp32 gradient-enabled"):
        streaming_mil_backward(model, p, labels)
    with torch.autocast("cpu", dtype=torch.bfloat16), pytest.raises(ValueError, match="fp32 gradient-enabled"):
        streaming_mil_backward(model, p, labels)
