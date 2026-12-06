"""Authored original strings/offsets/random tensors only; no corpus/tokenizer/model download."""
import copy
from dataclasses import replace
import re
import pytest
from spanver import v7_windows as w
from spanver.v7_token_labels import answer_labels, probability_spans


def stream(text, first=4):
    offsets = [(m.start(), m.end()) for m in re.finditer(r"\S+", text)]
    return w.TokenStream(text, list(range(first, first + len(offsets))), offsets)


def plan():
    return w.build_window_plan(stream("Справка до помехи факт позже ещё свидетельство конец"),
        stream("📎 верно 12 ещё 12 и финал", 20), cls_id=1, sep_id=2,
        max_length=10, context_capacity=4, answer_capacity=3, context_overlap=2, answer_overlap=1)


def logits_for(p, deltas):
    import torch
    result = []
    for window in p.windows:
        logits = torch.full((len(window.input_ids), 2), 30., dtype=torch.float32)
        for pos, original in zip(window.answer_positions, window.answer_token_indices):
            logits[pos] = torch.tensor([0., deltas[window.context_index][original]])
        result.append(logits.requires_grad_())
    return result


def test_full_original_context_and_answer_coverage_with_no_topk_cap():
    p = plan()
    assert len(p.context_chunks) > 1 and len(p.answer_chunks) > 1
    assert len(p.windows) == len(p.context_chunks) * len(p.answer_chunks)
    assert {i for a, b in p.context_chunks for i in range(a, b)} == set(range(len(p.context.ids)))
    assert {i for a, b in p.answer_chunks for i in range(a, b)} == set(range(len(p.answer.ids)))
    owners = [i for chunk in range(len(p.answer_chunks)) for i, owner in enumerate(p.answer_owners) if owner == chunk]
    assert sorted(owners) == list(range(len(p.answer.ids)))
    assert len(set(owners)) == len(owners)
    for window in p.windows:
        assert len(window.input_ids) == len(window.offsets) == len(window.sequence_ids) == len(window.attention_mask) <= 10
        assert window.input_ids[0] == 1 and window.input_ids[-1] == 2
        assert all(window.sequence_ids[pos] == 1 for pos in window.owned_positions)
        assert tuple(window.answer_token_indices[pos - window.answer_positions[0]] for pos in window.owned_positions) == window.owned_answer_indices
    a = p.audit()
    assert a["unique_owned_answer_tokens_for_loss"] == len(p.answer.ids)
    assert a["window_caps_or_random_drops_applied"] is False
    assert a["actual_unpadded_model_tokens_including_overlap_and_specials"] > len(p.context.ids) + len(p.answer.ids)


def test_offsets_are_global_unicode_not_retokenized_or_first_substring_match():
    p = plan()
    indices = [i for i, (a, b) in enumerate(p.answer.offsets) if p.answer.text[a:b] == "12"]
    assert len(indices) == 2 and p.answer.offsets[indices[0]] != p.answer.offsets[indices[1]]
    for window in p.windows:
        for pos, original in zip(window.answer_positions, window.answer_token_indices):
            assert window.offsets[pos] == p.answer.offsets[original]
            assert window.input_ids[pos] == p.answer.ids[original]
    # Global original offsets still cover the emoji as one Unicode code point.
    assert p.answer.offsets[0] == (0, 1)


def test_owner_is_label_independent_deterministic_and_prefers_more_context():
    a, b = plan(), plan()
    assert a == b
    for index, owner in enumerate(a.answer_owners):
        begin, end = a.answer_chunks[owner]
        margin = min(index - begin, end - index - 1)
        possible = [min(index - x, y - index - 1) for x, y in a.answer_chunks if x <= index < y]
        assert margin == max(possible)
    assert a.audit()["labels_used_to_choose_windows_or_owners"] is False


def test_byte_fallback_overlap_groups_cannot_be_split_or_have_two_owners():
    answer = w.TokenStream("📎 да", [4, 5, 6, 7], [(0, 1), (0, 1), (0, 1), (2, 4)])
    context = stream("факт контекст")
    p = w.build_window_plan(context, answer, cls_id=1, sep_id=2, max_length=9,
        context_capacity=2, answer_capacity=4, context_overlap=0, answer_overlap=2)
    assert len(set(p.answer_owners[:3])) == 1
    with pytest.raises(ValueError, match="group cannot fit"):
        w.build_window_plan(context, answer, cls_id=1, sep_id=2, max_length=7,
            context_capacity=2, answer_capacity=2, context_overlap=0, answer_overlap=1)


@pytest.mark.parametrize("ids,offsets", [
    ([True], [(0, 2)]), ([-1], [(0, 2)]), ([4], [(0, 3)]), ([4], [(0, 0)]),
    ([4], [(True, 2)]), ([4], [(0, 1)]), ([4, 5], [(0, 2)]), ([4, 5], [(1, 2), (0, 1)]),
])
def test_bad_or_incomplete_stream_fails_without_offset_repair(ids, offsets):
    with pytest.raises(ValueError):
        w.TokenStream("да", ids, offsets)


@pytest.mark.parametrize("change", [
    {"max_length": True}, {"cls_id": True}, {"sep_id": 1}, {"context_capacity": 0},
    {"answer_capacity": 9}, {"answer_overlap": 3}, {"context_overlap": -1}, {"answer_overlap": True},
])
def test_bad_budgets_or_native_special_ids_fail(change):
    kwargs = dict(cls_id=1, sep_id=2, max_length=10, context_capacity=4, answer_capacity=3,
                  context_overlap=2, answer_overlap=1)
    kwargs.update(change)
    with pytest.raises(ValueError):
        w.build_window_plan(stream("контекст"), stream("ответ"), **kwargs)


class Encoding(dict):
    def sequence_ids(self):
        return self.seq


class AuthoredNativeTokenizer:
    is_fast, cls_token_id, sep_token_id = True, 1, 2

    def __call__(self, context, answer, **options):
        assert options["truncation"] is False and options["padding"] is False
        a, b = stream(context), stream(answer, 100)
        seq = [None] + [0] * len(a.ids) + [None] + [1] * len(b.ids) + [None]
        encoding = Encoding(input_ids=[1, *a.ids, 2, *b.ids, 2],
            offset_mapping=[(0, 0), *a.offsets, (0, 0), *b.offsets, (0, 0)],
            attention_mask=[1] * len(seq), special_tokens_mask=[int(s is None) for s in seq])
        encoding.seq = seq
        return encoding


def test_native_pair_uses_real_sequence_ids_and_original_untruncated_encoding():
    c, a, cls, sep = w.native_pair_streams(AuthoredNativeTokenizer(), "длинный контекст ещё", "📎 число 12")
    assert c.text == "длинный контекст ещё" and a.text == "📎 число 12" and (cls, sep) == (1, 2)
    assert c.ids == (4, 5, 6) and a.ids == (100, 101, 102)


def test_real_fast_tokenizer_with_entirely_authored_wordlevel_vocabulary_never_downloads():
    pytest.importorskip("tokenizers")
    from tokenizers import Tokenizer
    from tokenizers.models import WordLevel
    from tokenizers.pre_tokenizers import Whitespace
    from tokenizers.processors import TemplateProcessing
    from transformers import PreTrainedTokenizerFast
    vocab = {"[PAD]": 0, "[CLS]": 1, "[SEP]": 2, "[UNK]": 3, "факт": 4, "ещё": 5, "📎": 6, "12": 7}
    raw = Tokenizer(WordLevel(vocab, unk_token="[UNK]"))
    raw.pre_tokenizer = Whitespace()
    raw.post_processor = TemplateProcessing(single="[CLS] $A [SEP]", pair="[CLS] $A [SEP] $B:1 [SEP]:1",
        special_tokens=[("[CLS]", 1), ("[SEP]", 2)])
    tokenizer = PreTrainedTokenizerFast(tokenizer_object=raw, pad_token="[PAD]", cls_token="[CLS]",
                                        sep_token="[SEP]", unk_token="[UNK]")
    c, a, cls, sep = w.native_pair_streams(tokenizer, "факт ещё факт", "📎 12 ещё 12")
    assert c.ids == (4, 5, 4) and a.ids == (6, 7, 5, 7) and (cls, sep) == (1, 2)
    assert a.offsets == ((0, 1), (2, 4), (5, 8), (9, 11))


@pytest.mark.parametrize("kind", ["missing_sequence", "other_template", "truncated", "padding"])
def test_native_adapter_never_guesses_boundary_accepts_partial_text_or_wrong_template(kind):
    class Bad(AuthoredNativeTokenizer):
        def __call__(self, context, answer, **options):
            e = super().__call__(context, answer, **options)
            if kind == "missing_sequence":
                e.seq = [None] * len(e.seq)
            elif kind == "other_template":
                e["input_ids"][0] = 2
            elif kind == "truncated":
                index = next(i for i, s in enumerate(e.seq) if s == 1)
                e["offset_mapping"][index] = (0, 1)
            else:
                e["attention_mask"][-2] = 0
            return e
    with pytest.raises(ValueError):
        w.native_pair_streams(Bad(), "контекст тут", "ошибка")


def test_support_outside_first_window_keeps_globally_supported_token_negative():
    torch = pytest.importorskip("torch")
    p = plan()
    deltas = [[4.] * len(p.answer.ids) for _ in p.context_chunks]
    deltas[-1][2] = -5.  # source evidence only in a late window
    result = w.aggregate_support_bags(p, logits_for(p, deltas))
    assert result.shape == (len(p.answer.ids), 2)
    assert result.softmax(-1)[2, 1] < .01
    assert result.softmax(-1)[0, 1] > .95
    expected = torch.tensor([-5., 4.])
    assert torch.allclose(result[[2, 0], 1] - result[[2, 0], 0], expected)


def test_bag_loss_has_gradients_only_at_owned_answer_emissions_not_context_or_special_outputs():
    torch = pytest.importorskip("torch")
    import torch.nn.functional as F
    p = plan()
    deltas = [[1. + cidx] * len(p.answer.ids) for cidx in range(len(p.context_chunks))]
    source = logits_for(p, deltas)
    output = w.aggregate_support_bags(p, source)
    target = torch.tensor([i % 2 for i in range(len(p.answer.ids))])
    F.cross_entropy(output, target).backward()
    owned_seen = []
    for window, logits in zip(p.windows, source):
        if logits.grad is None:
            continue
        hits = (logits.grad.abs().sum(-1) > 0).nonzero().flatten().tolist()
        assert set(hits) <= set(window.owned_positions)
        if window.context_index == 0:
            owned_seen.extend(window.owned_answer_indices)
        else:
            assert hits == []
    assert sorted(owned_seen) == list(range(len(p.answer.ids)))


def test_window_omission_wrong_shape_nan_and_wrong_context_order_are_rejected():
    torch = pytest.importorskip("torch")
    p = plan()
    source = logits_for(p, [[1.] * len(p.answer.ids) for _ in p.context_chunks])
    for bad in (source[:-1], [x[:, :1] for x in source], [torch.full_like(x, float("nan")) for x in source]):
        with pytest.raises(ValueError):
            w.aggregate_support_bags(p, bad)
    corrupted = replace(p, windows=tuple(reversed(p.windows)))
    with pytest.raises(ValueError, match="support bags"):
        w.aggregate_support_bags(corrupted, list(reversed(source)))


def test_oracle_token_round_trip_discloses_boundary_merging_not_contract_metric_change():
    from spanver.evaluate import metrics
    answer = "12 34"
    offsets = [(0, 2), (3, 5)]
    spans = [{"start": 0, "end": 1, "text": "12"}, {"start": 3, "end": 4, "text": "34"}]
    labels = answer_labels(answer, offsets, [1, 1], [1, 1], spans)["labels"]
    decoded = probability_spans(answer, offsets, [1, 1], [1, 1], labels, threshold=.5)
    assert len(decoded) == 1 and decoded[0]["text"] == answer
    # Perfect binary-token supervision cannot represent these two adjacent
    # positive spans separately. IoU=.4 against either gold => no matched TP.
    report = metrics([{"model_output": answer, "spans": spans}], lambda _: decoded)
    assert report["span_level"]["tp"] == 0 and report["span_level"]["fn"] == 2
    assert report["token_level"]["f1"] == 1.


def test_contract_whitespace_endpoint_rule_not_silently_replaced_by_subword_overlap():
    from spanver.evaluate import metrics
    answer = "x12y"
    gold = [{"start": 1, "end": 2, "text": "12"}]
    labels = answer_labels(answer, [(0, 4)], [1], [1], gold)
    assert labels["labels"] == [1]
    report = metrics([{"model_output": answer, "spans": gold}], lambda _: copy.deepcopy(gold))
    assert report["span_level"]["f1"] == 1. and report["token_level"]["tp"] == 0
    assert report["tokenization"]["coverage"] == "either token endpoint inside inclusive span"
