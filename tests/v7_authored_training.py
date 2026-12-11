"""Tiny authored test machinery, never a corpus/pretrained-model helper."""
import random
import re

from spanver import v7_windows as w
from spanver.v7_fit_engine import BINDING_KEYS, MILFitEngine
from spanver.v7_inputs import digest


def phases():
    synthetic = [{"pair_id": f"s{i}", "source": "synthetic", "weight": 1.} for i in range(5)]
    gold = [{"pair_id": f"g{i}", "source": "gold", "weight": 4.} for i in range(3)]
    return [{"phase": "authored-synthetic", "epochs": 2, "members": synthetic},
            {"phase": "authored-gold-with-replay", "epochs": 2, "members": gold + [dict(m) for m in synthetic[:2]]}]


def plan():
    def stream(text, first):
        offsets = tuple((m.start(), m.end()) for m in re.finditer(r"\S+", text))
        return w.TokenStream(text, tuple(range(first, first + len(offsets))), offsets)
    return w.build_window_plan(stream("факт шум ещё факт потом контекст конец", 3), stream("📎 верно 12 ещё 12", 25),
        cls_id=1, sep_id=2, max_length=10, context_capacity=4, answer_capacity=3, context_overlap=1, answer_overlap=1)


def model(dropout=.3):
    import torch
    class AuthoredStatelessModel(torch.nn.Module):
        def __init__(self):
            super().__init__()
            self.embedding = torch.nn.Embedding(64, 8)
            self.linear = torch.nn.Linear(8, 8)
            self.dropout = torch.nn.Dropout(dropout)
            self.head = torch.nn.Linear(8, 2)
        def forward(self, ids, mask):
            x = self.embedding(ids)
            context = (x * mask[..., None]).sum(1, keepdim=True) / mask.sum(1, keepdim=True)[..., None]
            return self.head(self.dropout(torch.tanh(self.linear(x + context))))
    return AuthoredStatelessModel().train()


def make_engine(*, seed=771, binding=None, curriculum=None, dropout=.3, scheduler_kind="sequential", reverse=False, native=False, gamma=0., positive_weight=1.):
    import numpy as np
    import torch
    torch.manual_seed(seed); np.random.seed(seed + 1); random.seed(seed + 2)
    if native:
        from transformers import ModernBertConfig, ModernBertModel
        from spanver.v7_token_model import build_token_classifier
        config = ModernBertConfig(vocab_size=64, hidden_size=16, intermediate_size=32, num_hidden_layers=2,
            num_attention_heads=2, max_position_embeddings=128, local_attention=8, global_attn_every_n_layers=2,
            reference_compile=False, attention_dropout=dropout, embedding_dropout=dropout, mlp_dropout=dropout,
            pad_token_id=0, cls_token_id=1, sep_token_id=2)
        config._attn_implementation = "eager"
        learner = build_token_classifier(ModernBertModel(config)).train()
    else: learner = model(dropout)
    params = list(learner.parameters())
    if reverse: params.reverse()
    optimizer = torch.optim.AdamW(params, lr=.002, weight_decay=.01, foreach=False, fused=False,
                                  capturable=False, differentiable=False)
    types = torch.optim.lr_scheduler
    if scheduler_kind == "sequential":
        scheduler = types.SequentialLR(optimizer, [types.LinearLR(optimizer, start_factor=.25, end_factor=1., total_iters=2),
                                                  types.LinearLR(optimizer, start_factor=1., end_factor=.1, total_iters=6)], milestones=[2])
    elif scheduler_kind == "linear": scheduler = types.LinearLR(optimizer, start_factor=1., end_factor=.1, total_iters=8)
    else: scheduler = types.ConstantLR(optimizer, factor=.7, total_iters=3)
    # These SHA values bind an authored fixture, NOT authenticated task assets.
    binding = binding or {key: digest(["AUTHORED-NOT-A-TASK-PERMIT", key]) for key in BINDING_KEYS}
    return MILFitEngine(learner, optimizer, scheduler, phases() if curriculum is None else curriculum,
                        effective_batch_size=3, seed=20261203, binding=binding, gamma=gamma, positive_weight=positive_weight)


def examples(engine):
    import torch
    batch = engine.next_batch(); p = plan()
    return [(m.pair_id, p, torch.tensor([0, 1, -100, int(m.pair_id[-1]) % 2, 1])) for m in batch.members]


def advance(engine, count=None, *, journal=lambda _: None):
    import numpy as np
    count = len(engine.batches) - engine.cursor if count is None else count
    draws = []
    for _ in range(count):
        # Driver-level global RNG use is saved as well as model dropout.
        draws.append([random.random(), float(np.random.random())])
        engine.step(examples(engine), journal=journal)
    return draws


def assert_tree_equal(a, b):
    import torch
    if type(a) is torch.Tensor:
        assert type(b) is torch.Tensor and a.dtype == b.dtype and a.shape == b.shape and torch.equal(a, b)
    elif isinstance(a, dict):
        assert isinstance(b, dict) and a.keys() == b.keys()
        for k in a: assert_tree_equal(a[k], b[k])
    elif isinstance(a, (list, tuple)):
        assert type(a) is type(b) and len(a) == len(b)
        for x, y in zip(a, b): assert_tree_equal(x, y)
    else: assert type(a) is type(b) and a == b


import pytest


@pytest.fixture
def deterministic_runtime():
    import torch
    old = torch.are_deterministic_algorithms_enabled()
    warn = torch.is_deterministic_algorithms_warn_only_enabled()
    threads = torch.get_num_threads()
    torch.use_deterministic_algorithms(True); torch.set_num_threads(2)
    try: yield
    finally:
        torch.use_deterministic_algorithms(old, warn_only=warn); torch.set_num_threads(threads)
