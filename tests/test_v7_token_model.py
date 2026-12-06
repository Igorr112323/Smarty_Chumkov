"""Tiny authored random ModernBERT only; real pretrained/task training is forbidden."""
import copy
import pytest

torch = pytest.importorskip("torch")
pytest.importorskip("transformers")
from spanver.v7_token_model import build_token_classifier, masked_token_loss


def tiny():
    from transformers import ModernBertConfig, ModernBertModel
    torch.set_num_threads(1)
    torch.manual_seed(23)
    config = ModernBertConfig(vocab_size=32, hidden_size=16, intermediate_size=32, num_hidden_layers=2,
                             num_attention_heads=2, max_position_embeddings=128, local_attention=8,
                             global_attn_every_n_layers=2, reference_compile=False, attention_dropout=0.,
                             embedding_dropout=0., mlp_dropout=0., pad_token_id=0, cls_token_id=1, sep_token_id=2)
    config._attn_implementation = "eager"
    return ModernBertModel(config)


def inputs():
    ids = torch.tensor([[1, 4, 2, 8, 9, 2], [1, 5, 2, 10, 11, 2]])
    labels = torch.tensor([[-100, -100, -100, 1, 0, -100], [-100, -100, -100, 0, 1, -100]])
    return ids, torch.ones_like(ids), labels


def test_genuine_token_model_has_one_binary_output_per_position_not_cls_pooling():
    base = tiny()
    for p in base.parameters():
        p.requires_grad_(False)  # factory must not inherit a frozen-feature setup
    model = build_token_classifier(base)
    ids, mask, _ = inputs()
    assert model(ids, mask).shape == (2, 6, 2)
    assert all(p.requires_grad for p in model.encoder.parameters())
    assert model.token_head.out_features == 2


def test_native_first_and_last_blocks_and_token_head_really_change_after_answer_loss():
    model = build_token_classifier(tiny()).train()
    before = {n: p.detach().clone() for n, p in model.named_parameters()}
    ids, mask, labels = inputs()
    optimizer = torch.optim.SGD(model.parameters(), lr=.1)
    optimizer.zero_grad()
    loss = masked_token_loss(model(ids, mask), labels, [8., 1.])
    loss.backward()
    assert any(p.grad is not None and torch.count_nonzero(p.grad) for n, p in model.named_parameters() if n.startswith("encoder.layers.0."))
    assert model.token_head.weight.grad is not None and torch.count_nonzero(model.token_head.weight.grad)
    optimizer.step()
    for prefix in ("encoder.layers.0.", "encoder.layers.1.", "token_head."):
        assert any(not torch.equal(before[n], p) for n, p in model.named_parameters() if n.startswith(prefix))


def test_masked_context_special_and_padding_logits_have_exactly_zero_direct_loss_gradient():
    logits = torch.tensor([[[2., -1.], [.1, .3], [1., 0.], [.8, -.4]]], requires_grad=True)
    labels = torch.tensor([[-100, 1, -100, 0]])
    loss = masked_token_loss(logits, labels)
    loss.backward()
    assert torch.equal(logits.grad[0, 0], torch.zeros(2))
    assert torch.equal(logits.grad[0, 2], torch.zeros(2))
    assert torch.count_nonzero(logits.grad[0, 1]) and torch.count_nonzero(logits.grad[0, 3])
    changed = logits.detach().clone()
    changed[0, 0] = torch.tensor([-100., 100.])
    changed[0, 2] = torch.tensor([100., -100.])
    assert masked_token_loss(changed, labels).item() == pytest.approx(loss.item())


def test_gamma_zero_equals_pair_normalized_weighted_cross_entropy():
    logits = torch.tensor([[[.1, .2], [1., -.5]], [[-.3, .7], [.4, .8]]], dtype=torch.float64)
    labels = torch.tensor([[0, 1], [1, -100]])
    a = torch.nn.functional.cross_entropy(logits[0], labels[0], reduction="none")
    b = torch.nn.functional.cross_entropy(logits[1, :1], labels[1, :1], reduction="none")
    expected = ((a[0] + 2 * a[1]) / 2 * 8 + 2 * b[0]) / 9
    actual = masked_token_loss(logits, labels, [8., 1.], positive_weight=2., gamma=0.)
    assert actual.item() == pytest.approx(expected.item(), abs=1e-12)


def test_focal_gamma_two_downweights_easy_tokens_more_than_hard_tokens():
    easy = torch.tensor([[[4., 0.]]])
    hard = torch.tensor([[[.1, 0.]]])
    labels = torch.tensor([[0]])
    easy_ratio = masked_token_loss(easy, labels, gamma=2.) / masked_token_loss(easy, labels, gamma=0.)
    hard_ratio = masked_token_loss(hard, labels, gamma=2.) / masked_token_loss(hard, labels, gamma=0.)
    assert 0 < easy_ratio < hard_ratio < 1


def test_high_gold_weight_does_not_change_token_normalization_or_duplicate_pairs():
    logits = torch.tensor([[[.1, .2], [1., -.5]], [[-.3, .7], [.4, .8]]])
    labels = torch.tensor([[0, 1], [1, 0]])
    gold = masked_token_loss(logits[:1], labels[:1])
    synthetic = masked_token_loss(logits[1:], labels[1:])
    combined = masked_token_loss(logits, labels, [8., 1.])
    assert combined.item() == pytest.approx(((8 * gold + synthetic) / 9).item())


@pytest.mark.parametrize("kwargs", [
    {"gamma": -1}, {"gamma": float("nan")}, {"gamma": True},
    {"positive_weight": 0}, {"positive_weight": float("inf")}, {"positive_weight": False},
])
def test_invalid_loss_hyperparameters_fail(kwargs):
    with pytest.raises(ValueError):
        masked_token_loss(torch.zeros(1, 1, 2), torch.zeros(1, 1, dtype=torch.long), **kwargs)


@pytest.mark.parametrize("weights", [[0.], [-1.], [float("nan")], [1., 2.], [True]])
def test_bad_pair_weights_fail(weights):
    with pytest.raises(ValueError):
        masked_token_loss(torch.zeros(1, 1, 2), torch.zeros(1, 1, dtype=torch.long), weights)


@pytest.mark.parametrize("labels", [
    torch.tensor([[-100]]), torch.tensor([[-1]]), torch.tensor([[2]]), torch.tensor([[True]]), torch.tensor([[.0]]),
])
def test_empty_answer_or_wrong_label_space_is_not_a_zero_loss_success(labels):
    with pytest.raises(ValueError):
        masked_token_loss(torch.zeros(1, 1, 2), labels)


def test_nonfinite_logits_and_wrong_native_shapes_fail():
    with pytest.raises(ValueError):
        masked_token_loss(torch.full((1, 1, 2), float("nan")), torch.zeros(1, 1, dtype=torch.long))
    with pytest.raises(ValueError):
        masked_token_loss(torch.zeros(1, 1, 1), torch.zeros(1, 1, dtype=torch.long))
    model = build_token_classifier(tiny())
    ids, _, _ = inputs()
    with pytest.raises(ValueError):
        model(ids, torch.ones(2, 3, dtype=torch.long))


def test_tiny_authored_fit_is_deterministic_not_best_of_seeds():
    states = []
    ids, mask, labels = inputs()
    for _ in range(2):
        model = build_token_classifier(tiny()).train()
        optimizer = torch.optim.SGD(model.parameters(), lr=.1)
        optimizer.zero_grad()
        masked_token_loss(model(ids, mask), labels).backward()
        optimizer.step()
        states.append(copy.deepcopy(model.state_dict()))
    assert states[0].keys() == states[1].keys()
    assert all(torch.equal(states[0][k], states[1][k]) for k in states[0])
