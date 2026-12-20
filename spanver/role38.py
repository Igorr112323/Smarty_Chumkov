"""Score the presence of unsupported assertions independently of span geometry.

Channels are the pair and unit maps for *one* request after support38.attach.
The caller owns the decision threshold. Neither domain nor any training or
validation data is used at inference time.
"""
from math import exp, fsum

from . import discourse38, slots38
from .levels38 import intervals


def features(answer, document, channels, *, discourse=True, slots=True, local=False):
    """Bounded features shared between the validation experiment and runtime."""
    pair, units = channels
    x = {}
    for key in ("guard", "semantic", "hybrid", "gap", "novelty", "quantity",
                "contradiction", "absent"):
        if len(pair[key]) != 1 or not len(units[key]):
            raise ValueError("role38 expects one answer and at least one unit")
        values = units[key]
        avg = fsum(values) / len(values)
        high = float(max(values))
        x["pair_" + key] = float(pair[key][0])
        x["peak_" + key] = high
        x["lift_" + key] = high - avg
    # A high local risk with weak entailment *in the same clause* can be
    # more informative than independent maxima on two different clauses.
    x["joint"] = max(float(g * s) for g, s in zip(units["guard"], units["semantic"]))
    x["novel_claim"] = max(float(g * n) for g, n in zip(units["hybrid"], units["novelty"]))
    interval = [(0, len(answer) - 1)]
    if local:
        interval.extend((a, b - 1) for a, b in intervals(answer)[1])
        if len(interval) != len(units["guard"]) + 1:
            raise ValueError("unit alignment differs from levels38")
    if discourse or local:
        disc = discourse38.signals(answer, document, interval)
        x.update(disc[0])
    if slots or local:
        facts = slots38.signals(answer, document, interval)
        for key, value in facts[0].items():
            x[key] = 1.0 - exp(-value / 3.0) if key.endswith("_count") else value
    if local:
        # Pair scores for each clause *before* pooling. A novel detail in a
        # different clause should not turn a grounded number into a conflict.
        rows = []
        for i, (d, s) in enumerate(zip(disc[1:], facts[1:])):
            hybrid = float(units["hybrid"][i])
            semantic = float(units["semantic"][i])
            guard = float(units["guard"][i])
            novel = d["disc_asserted_mass"]
            force = max(d["disc_intensity"], d["disc_introduced_view"], d["disc_new_duty"])
            context = max(d["disc_carried"], d["disc_support"])
            rows.append(dict(assertion=novel * hybrid, precision=novel * semantic * guard,
                             fact=s["slot_risk"] * hybrid, conflict=s["slot_conflict"] * semantic,
                             anchored=context * s["slot_risk"] * hybrid,
                             extra=d["disc_introduced_example"] * hybrid,
                             assertion_force=novel * force, stress=force * hybrid,
                             shift=d["disc_contrast"] * hybrid, isolated=d["disc_ungrounded"] * guard,
                             copied=d["disc_support"] * (1.-s["slot_missing"]) * (1.-novel),
                             caution=hybrid * d["disc_nonassertion"],
                             early=novel * d["disc_after_refusal"],
                             missing=novel * d["disc_uninterrupted"]))
        for k in rows[0]:
            vals = [r[k] for r in rows]
            x["local_max_" + k] = max(vals)
            x["local_avg_" + k] = fsum(vals) / len(vals)
    return x


def readout(x, parameters):
    """Apply the frozen head to precomputed features."""
    if parameters["kind"] == "hybrid":
        return (x["pair_hybrid"] + x["peak_hybrid"]) * .5
    if parameters["kind"] == "agreement":
        base = (x["pair_hybrid"] + x["peak_hybrid"]) * .5
        if not x["slot_count"] or max(x["slot_support"], x["slot_risk"]) < parameters.get("relevance", 0.):
            return base
        # Neither linguistic view may move the score alone.
        d = readout(x, parameters["discourse"]) - parameters["pivot"]
        s = readout(x, parameters["slots"]) - parameters["pivot"]
        delta = sorted((0., d, s))[1]
        cap = parameters.get("cap", 1.)
        change = min(cap, max(-cap, parameters["gain"] * delta))
        return min(1., max(0., base + change))
    if parameters["kind"] != "logistic":
        raise ValueError("unknown role38 head")
    z = parameters["bias"] + fsum(x[key] * w for key, w in parameters["weights"].items())
    return 1.0 / (1.0 + exp(-max(-40.0, min(z, 40.0))))


def risk(answer, document, channels, parameters):
    """Return a scalar in [0,1]. Use >= parameters['threshold'] to activate."""
    keys = parameters.get("weights", {})
    vote = parameters["kind"] == "agreement"
    x = features(answer, document, channels,
                 discourse=vote or any(k.startswith("disc_") for k in keys),
                 slots=vote or any(k.startswith("slot_") for k in keys),
                 local=any(k.startswith("local_") for k in keys))
    return readout(x, parameters)
