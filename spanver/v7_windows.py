"""Authored V7 full-coverage window/MIL mechanics, not training authority.

No file/network/model loading. Tokenize an UNTRUNCATED native ModernBERT pair
once; retain original Unicode offsets and IDs, never re-tokenize text slices.
Every answer chunk is paired with EVERY context chunk. Answer ownership is
label-independent and unique; repeated windows must not multiply pair weight.

A support bag uses min hallucination log-odds == max support probability across
context windows. Do not assign whole-document negative labels independently to
a window missing its evidence. This is an explicit architectural hypothesis,
not a claim that window-local support solves cross-window multi-hop reasoning.
"""
from bisect import bisect_left, bisect_right
from dataclasses import dataclass


@dataclass(frozen=True)
class TokenStream:
    text: str
    ids: tuple
    offsets: tuple

    def __post_init__(self):
        if not isinstance(self.text, str) or not self.text or not self.text.strip():
            raise ValueError("nonempty unchanged source text required")
        if not isinstance(self.ids, (list, tuple)) or not isinstance(self.offsets, (list, tuple)):
            raise ValueError("explicit untruncated token IDs and offsets required")
        if not self.ids or len(self.ids) != len(self.offsets):
            raise ValueError("one original offset per actual token required")
        if any(type(i) is not int or i < 0 for i in self.ids):
            raise ValueError("nonnegative integer token IDs, not booleans")
        checked, previous, cursor, missing = [], -1, 0, 0
        for interval in self.offsets:
            if (not isinstance(interval, (tuple, list)) or len(interval) != 2
                    or any(type(v) is not int for v in interval)):
                raise ValueError("explicit integer end-exclusive Unicode offsets required")
            a, b = interval
            if not 0 <= a < b <= len(self.text) or a < previous:
                raise ValueError("ordered original token offsets within unchanged text required")
            if a > cursor:
                missing += sum(not c.isspace() for c in self.text[cursor:a])
            cursor, previous = max(cursor, b), a
            checked.append((a, b))
        missing += sum(not c.isspace() for c in self.text[cursor:])
        if missing:
            raise ValueError("unmapped nonspace source characters; no silent truncation/normalization")
        object.__setattr__(self, "ids", tuple(self.ids))
        object.__setattr__(self, "offsets", tuple(checked))


def native_pair_streams(tokenizer, context, answer):
    """Extract real sequence IDs from one native, untruncated fast encoding.

    Explicitly refuses another template, missing answer boundary or padding.
    No guessing from answer token count, no decode/encode round trip. A caller
    must use a separately authorized pinned tokenizer; this function loads none.
    """
    if not getattr(tokenizer, "is_fast", False):
        raise ValueError("explicit native fast tokenizer required")
    cls, sep = getattr(tokenizer, "cls_token_id", None), getattr(tokenizer, "sep_token_id", None)
    if type(cls) is not int or type(sep) is not int or min(cls, sep) < 0 or cls == sep:
        raise ValueError("distinct native CLS/SEP IDs required")
    encoded = tokenizer(context, answer, add_special_tokens=True, truncation=False, padding=False,
                        return_offsets_mapping=True, return_attention_mask=True, return_special_tokens_mask=True)
    seq = encoded.sequence_ids()
    ids, offsets = encoded["input_ids"], encoded["offset_mapping"]
    if not isinstance(seq, list) or len(seq) != len(ids) or len(offsets) != len(ids):
        raise ValueError("complete native pair sequence IDs and offsets required")
    context_ids = [i for i, s in zip(ids, seq) if s == 0 and type(s) is int]
    answer_ids = [i for i, s in zip(ids, seq) if s == 1 and type(s) is int]
    expected_seq = [None] + [0] * len(context_ids) + [None] + [1] * len(answer_ids) + [None]
    if (seq != expected_seq or any(type(s) is not int for s in seq if s is not None)
            or ids != [cls, *context_ids, sep, *answer_ids, sep]
            or encoded["attention_mask"] != [1] * len(ids)
            or encoded["special_tokens_mask"] != [int(s is None) for s in seq]):
        raise ValueError("exact native CLS context SEP answer SEP template required")
    left = TokenStream(context, context_ids, [o for o, s in zip(offsets, seq) if s == 0])
    right = TokenStream(answer, answer_ids, [o for o, s in zip(offsets, seq) if s == 1])
    return left, right, cls, sep


def _groups(stream):
    # Byte-fallback pieces can share/overlap character offsets. Never cut a
    # group at a chunk boundary or assign its pieces different answer owners.
    groups, left, right = [], 0, stream.offsets[0][1]
    for i, (a, b) in enumerate(stream.offsets[1:], 1):
        if a >= right:
            groups.append((left, i))
            left = i
        right = max(right, b)
    groups.append((left, len(stream.ids)))
    return groups


def _chunks(stream, capacity, overlap):
    if (type(capacity) is not int or capacity < 1 or type(overlap) is not int
            or not 0 <= overlap < capacity):
        raise ValueError("positive token capacity and bounded integer overlap required")
    groups = _groups(stream)
    if any(b - a > capacity for a, b in groups):
        raise ValueError("overlap-offset token group cannot fit; never split or drop it")
    boundaries = [0, *[b for _, b in groups]]
    chunks, start = [], 0
    while start < len(stream.ids):
        end = boundaries[bisect_right(boundaries, start + capacity) - 1]
        if end <= start:
            raise ValueError("chunk cannot progress without losing tokens")
        chunks.append((start, end))
        if end == len(stream.ids):
            break
        # Largest overlap not exceeding the requested budget, subject to whole
        # offset groups and strict progress. This can be less than overlap.
        start = boundaries[bisect_left(boundaries, max(start + 1, end - overlap))]
    return tuple(chunks), groups


def _owners(chunks, groups, count):
    owners, best = [-1] * count, [-1] * count
    starts = [a for a, _ in groups]
    for window, (left, right) in enumerate(chunks):
        first, last = bisect_left(starts, left), bisect_left(starts, right)
        for a, b in groups[first:last]:
            margin = min(a - left, right - b)
            if margin > best[a]:  # earliest chunk breaks exact ties
                for i in range(a, b):
                    owners[i], best[i] = window, margin
    if any(i < 0 for i in owners):
        raise ValueError("every original answer token requires exactly one label-independent owner")
    return tuple(owners)


@dataclass(frozen=True)
class PackedWindow:
    context_index: int
    answer_index: int
    context_range: tuple
    answer_range: tuple
    input_ids: tuple
    offsets: tuple
    sequence_ids: tuple
    attention_mask: tuple
    answer_positions: tuple
    answer_token_indices: tuple
    owned_answer_indices: tuple
    owned_positions: tuple


@dataclass(frozen=True)
class WindowPlan:
    context: TokenStream
    answer: TokenStream
    context_chunks: tuple
    answer_chunks: tuple
    answer_owners: tuple
    windows: tuple
    max_length: int

    def audit(self):
        return {"context_tokens": len(self.context.ids), "answer_tokens": len(self.answer.ids),
                "context_chunks": len(self.context_chunks), "answer_chunks": len(self.answer_chunks),
                "all_cross_product_windows": len(self.windows),
                "actual_unpadded_model_tokens_including_overlap_and_specials": sum(len(w.input_ids) for w in self.windows),
                "unique_owned_answer_tokens_for_loss": len(self.answer_owners),
                "max_actual_window_tokens": max(len(w.input_ids) for w in self.windows),
                "all_original_nonspace_characters_covered": True,
                "window_caps_or_random_drops_applied": False,
                "labels_used_to_choose_windows_or_owners": False,
                "cross_window_reasoning_guaranteed": False}


def build_window_plan(context, answer, *, cls_id, sep_id, max_length, context_capacity, answer_capacity,
                      context_overlap, answer_overlap):
    if not isinstance(context, TokenStream) or not isinstance(answer, TokenStream):
        raise ValueError("validated original token streams required")
    if type(cls_id) is not int or type(sep_id) is not int or min(cls_id, sep_id) < 0 or cls_id == sep_id:
        raise ValueError("distinct nonnegative native special IDs required")
    if (type(max_length) is not int or max_length < 5
            or type(context_capacity) is not int or type(answer_capacity) is not int
            or context_capacity + answer_capacity + 3 > max_length):
        raise ValueError("context and answer budgets plus three native specials must fit")
    contexts, _ = _chunks(context, context_capacity, context_overlap)
    answers, groups = _chunks(answer, answer_capacity, answer_overlap)
    owners = _owners(answers, groups, len(answer.ids))
    windows = []
    for aidx, (aa, ab) in enumerate(answers):
        owned = tuple(i for i in range(aa, ab) if owners[i] == aidx)
        for cidx, (ca, cb) in enumerate(contexts):
            answer_start = cb - ca + 2
            windows.append(PackedWindow(
                context_index=cidx, answer_index=aidx, context_range=(ca, cb), answer_range=(aa, ab),
                input_ids=(cls_id, *context.ids[ca:cb], sep_id, *answer.ids[aa:ab], sep_id),
                offsets=((0, 0), *context.offsets[ca:cb], (0, 0), *answer.offsets[aa:ab], (0, 0)),
                sequence_ids=(None, *([0] * (cb - ca)), None, *([1] * (ab - aa)), None),
                attention_mask=(1,) * (cb - ca + ab - aa + 3),
                answer_positions=tuple(range(answer_start, answer_start + ab - aa)),
                answer_token_indices=tuple(range(aa, ab)), owned_answer_indices=owned,
                owned_positions=tuple(answer_start + i - aa for i in owned)))
    return WindowPlan(context, answer, contexts, answers, owners, tuple(windows), max_length)


def aggregate_support_bags(plan, window_logits):
    """Differentiable min hallucination log-odds; one output per original token.

    Inference/export of EACH native encoder/head remains two logits per token.
    This aggregator is outside that graph. All context chunks must be present.
    Pair-normalized CE/focal is applied ONCE to the reconstructed token sequence,
    not once per overlapping window. Max-support can admit spurious support;
    multi-hop/truncation/length diagnostics and OOF measurement remain required.
    """
    import torch
    if not isinstance(plan, WindowPlan) or not isinstance(window_logits, (list, tuple)):
        raise ValueError("explicit full window plan and ordered window logits required")
    if len(window_logits) != len(plan.windows) or not window_logits:
        raise ValueError("every registered context-answer window is required; no early exit or cap")
    first = window_logits[0]
    if not isinstance(first, torch.Tensor):
        raise ValueError("native differentiable tensor logits required")
    for logits, window in zip(window_logits, plan.windows):
        if (not isinstance(logits, torch.Tensor) or logits.ndim != 2 or tuple(logits.shape) != (len(window.input_ids), 2)
                or not logits.is_floating_point() or not torch.isfinite(logits).all()
                or logits.device != first.device or logits.dtype != first.dtype):
            raise ValueError("complete finite two-class logits with identical device/dtype required")
    merged, indices = [], []
    contexts = len(plan.context_chunks)
    for aidx in range(len(plan.answer_chunks)):
        offset = aidx * contexts
        windows = plan.windows[offset:offset + contexts]
        if tuple(w.context_index for w in windows) != tuple(range(contexts)) or any(w.answer_index != aidx for w in windows):
            raise ValueError("complete ordered support bags required")
        owned = windows[0].owned_answer_indices
        if not owned:
            continue
        candidates = []
        for j, window in enumerate(windows):
            logits = window_logits[offset + j]
            pos = torch.tensor(window.owned_positions, device=logits.device, dtype=torch.long)
            selected = logits.index_select(0, pos)
            candidates.append(selected[:, 1] - selected[:, 0])
        merged.append(torch.stack(candidates).min(dim=0).values)
        indices.extend(owned)
    if sorted(indices) != list(range(len(plan.answer.ids))):
        raise ValueError("unique complete original answer ownership required")
    order = torch.tensor(sorted(range(len(indices)), key=indices.__getitem__), device=first.device, dtype=torch.long)
    delta = torch.cat(merged).index_select(0, order)
    return torch.stack((-.5 * delta, .5 * delta), dim=-1)
