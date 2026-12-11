"""Original V7 genuine token-classifier building blocks; no downloads or IO.

No trainer/OOF/VAL entry point is provided here. Actual pretrained provisioning,
full curriculum, exports and task runs need their own sealed numerical plan.
Torch is imported lazily so source/label preparation stays stdlib-only.
"""
import math


def build_token_classifier(encoder):
    """A trainable encoder plus two logits at EVERY position, not CLS pooling."""
    import torch
    from torch import nn

    hidden = getattr(getattr(encoder, "config", None), "hidden_size", None)
    if type(hidden) is not int or hidden <= 0:
        raise ValueError("native encoder with an explicit hidden size required")
    if not isinstance(encoder, nn.Module) or not any(True for _ in encoder.parameters()):
        raise ValueError("actual parameterized encoder required")

    class AnswerTokenClassifier(nn.Module):
        def __init__(self):
            super().__init__()
            self.encoder = encoder
            for parameter in self.encoder.parameters():
                parameter.requires_grad_(True)
            self.token_head = nn.Linear(hidden, 2)

        def forward(self, input_ids, attention_mask):
            if input_ids.ndim != 2 or attention_mask.shape != input_ids.shape:
                raise ValueError("batched IDs and matching attention mask required")
            outputs = self.encoder(input_ids=input_ids, attention_mask=attention_mask)
            states = outputs.last_hidden_state
            if states.ndim != 3 or states.shape[:2] != input_ids.shape or states.shape[-1] != hidden:
                raise ValueError("actual per-token encoder hidden states required")
            logits = self.token_head(states)
            if not torch.isfinite(logits).all():
                raise ValueError("nonfinite native token logits")
            return logits

    return AnswerTokenClassifier()


def masked_token_loss(logits, labels, pair_weights=None, *, positive_weight=1.0, gamma=0.0):
    """Pair-normalized CE/focal on unmasked answer tokens, with gold weighting.

    gamma=0 is CE. Context/special/padding labels -100 contribute exactly zero.
    Weights must originate only from the fit subset in a registered trainer.
    Focal is not a noise-correction or probability-calibration guarantee.
    """
    import torch
    import torch.nn.functional as F

    for name, value in (("positive_weight", positive_weight), ("gamma", gamma)):
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
            raise ValueError(f"finite {name} required")
    if positive_weight <= 0 or gamma < 0:
        raise ValueError("positive class weight >0 and focal gamma >=0 required")
    if logits.ndim != 3 or logits.shape[-1] != 2 or labels.shape != logits.shape[:2]:
        raise ValueError("two logits per token and matching labels required")
    if labels.dtype not in {torch.int32, torch.int64} or not torch.isfinite(logits).all():
        raise ValueError("integer labels and finite logits required")
    if not ((labels == -100) | (labels == 0) | (labels == 1)).all():
        raise ValueError("labels must be ignored/context -100 or answer 0/1")
    active = labels != -100
    counts = active.sum(dim=1)
    if logits.shape[0] == 0 or (counts == 0).any():
        raise ValueError("every training row must have at least one labelled answer token")
    target = labels.clamp_min(0).long()
    log_pt = F.log_softmax(logits, dim=-1).gather(-1, target.unsqueeze(-1)).squeeze(-1)
    pt = log_pt.exp()
    token_weights = torch.where(target == 1, float(positive_weight), 1.0)
    losses = -log_pt * (1.0 - pt).pow(float(gamma)) * token_weights
    per_pair = (losses * active.to(logits.dtype)).sum(dim=1) / counts.to(logits.dtype)
    if pair_weights is None:
        weights = torch.ones_like(per_pair)
    else:
        if isinstance(pair_weights, torch.Tensor) and pair_weights.dtype == torch.bool:
            raise ValueError("boolean pair weights are not a numerical weighting policy")
        if not isinstance(pair_weights, torch.Tensor):
            if (not isinstance(pair_weights, (list, tuple))
                    or any(isinstance(x, bool) or not isinstance(x, (int, float)) for x in pair_weights)):
                raise ValueError("explicit finite positive pair weights required")
        weights = torch.as_tensor(pair_weights, dtype=logits.dtype, device=logits.device)
        if weights.shape != per_pair.shape or not torch.isfinite(weights).all() or (weights <= 0).any():
            raise ValueError("one finite positive weight per pair required")
    return (per_pair * weights).sum() / weights.sum()
