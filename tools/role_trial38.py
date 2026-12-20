"""Answer-level readout experiment on the development split only.

    python -B -m tools.role_trial38

Each outer fit, including feature screening and threshold calibration, is
repeated independently. Neither a document group nor its labels contribute
to the model used to score that group. All boxes are fixed before fitting.
"""
import os
for variable in ("OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "OMP_NUM_THREADS"):
    os.environ[variable] = "1"

from collections import Counter
from pathlib import Path
from types import SimpleNamespace

import numpy as np

from spanver.grounds38 import pick
from spanver.role38 import features, readout, risk
from tools.blend38 import get_groups
from tools.scoreboard38 import CounterRow, REPORT, concise, export, rates, report, sha, totals

VIEW = "top-224n"
GRID = np.round(np.arange(.16, .76, .02), 3)
PIVOTS = np.round(np.arange(.22, .59, .02), 3)
HEADS = ("channels", "discourse", "slots", "joint", "balanced", "stable", "anchored")
REVISIONS = ("local", "coverage", "local_stable")
L2 = (.005, .035)
CUTS = ("T", "C", "M")


def one(channels, owners, i):
    a, b = channels
    return ({k: v[i:i+1] for k, v in a.items()}, {k: v[owners == i] for k, v in b.items()})


class Cases:
    def __init__(self, group):
        self.rows, mat, self.channels, self.halves = group
        self.owners = mat["I"]
        self.base, rects = pick(mat, self.channels, "hybrid", "auto")
        self.boxes = [[tuple(map(int, r))] for r in rects]
        self.domain = np.array([r["domain"] for r in self.rows])
        self.y = np.array([float(bool(r["spans"])) for r in self.rows])
        self.signals = [features(*self.inputs(i), local=True) for i in range(len(self.rows))]
        self.names = sorted(self.signals[0])
        self.x = np.array([[row[k] for k in self.names] for row in self.signals])
        assert np.isfinite(self.x).all()
        counters = [CounterRow(r) for r in self.rows]
        self.coverage = np.array([c.reference.bit_count() / max(1, len(c.ends)//2) for c in counters])
        if self.halves is not None:
            self.empty = np.array([c.counts([]) for c in counters])
            self.change = np.array([c.counts(b) for c, b in zip(counters, self.boxes)]) - self.empty

    def inputs(self, i):
        row = self.rows[i]
        return row["model_output"], row["document_text"], one(self.channels, self.owners, i)

    def evaluate(self, mask, folds=None, domains=True):
        boxes = [b if use else [] for b, use in zip(self.boxes, mask, strict=True)]
        return report(self.rows, boxes, folds, domains=domains)

    def calibration_except(self, domain):
        ids = np.flatnonzero(self.domain != domain)
        halves = [np.flatnonzero(np.isin(ids, h)) for h in self.halves]
        assert sum(map(len, halves)) == len(ids) and all(len(h) for h in halves)
        return SimpleNamespace(names=self.names, signals=[self.signals[i] for i in ids],
                               halves=halves, base=self.base[ids], empty=self.empty[ids],
                               change=self.change[ids], domain=self.domain[ids])


def coefficients(x, y, weights, l2, prior):
    """L2-penalized logistic regression, unpenalized intercept. Newton steps."""
    weights = weights / weights.sum()
    x = np.column_stack([np.ones(len(y)), x])
    w = prior.copy()
    reg = np.full(len(w), l2)
    reg[0] = 0.
    for _ in range(40):
        p = 1. / (1. + np.exp(-np.clip(x @ w, -40., 40.)))
        g = x.T @ ((p - y) * weights) + reg * (w - prior)
        if np.max(np.abs(g)) < 1.e-10:
            break
        h = x.T @ ((p * (1. - p) * weights)[:, None] * x) + np.diag(reg)
        step = np.linalg.solve(h, g)
        w -= step / max(1., np.max(np.abs(x @ step)) / 2.)
    else:
        raise RuntimeError("unconverged logistic fit")
    return w


def stable_features(x, y, domain):
    """Prefer consistent within-source effects, using fitting rows only."""
    contrasts = []
    for name in sorted(set(domain)):
        group = domain == name
        if min(np.bincount(y[group].astype(int), minlength=2)) < 15:
            continue
        delta = x[group & (y == 1)].mean(0) - x[group & (y == 0)].mean(0)
        contrasts.append(delta / (.08 + x[group].std(0)))
    if not contrasts:
        return np.arange(x.shape[1])
    score = np.maximum(np.min(contrasts, axis=0), -np.max(contrasts, axis=0))
    return np.argsort(-score, kind="stable")[:20]


def fit(train, indices, head, l2):
    names = train.names
    x, y, domain = train.x[indices], train.y[indices], train.domain[indices]
    weights = np.ones(len(y))
    use = [i for i, name in enumerate(names) if head in REVISIONS or not name.startswith("local_")]
    if head in ("channels", "discourse", "slots"):
        prefixes = {"channels": ("disc_", "slot_"), "discourse": ("slot_",), "slots": ("disc_",)}
        use = [i for i in use if not names[i].startswith(prefixes[head])]
    if head in ("disc_only", "slot_only"):
        use = [i for i in use if names[i].startswith(head.split("_")[0] + "_")]
    if head in ("stable", "local_stable"):
        use = np.array(use)[stable_features(x[:, use], y, domain)]
    if head == "coverage":
        # This target does not depend on the proposed boundaries.
        y = .6 * y + .4 * train.coverage[indices]
    if head == "balanced":
        sizes = Counter(zip(domain, y))
        # Partial inverse frequency. Tiny domains cannot dominate the fit.
        weights = np.array([max(20., sizes[d, label]) ** -.65 for d, label in zip(domain, y)])
    keys = [names[i] for i in use]
    prior = np.zeros(len(keys) + 1)
    if head == "anchored":
        # Fixed logit slope around the reference 0.5 decision.
        prior[0] = -3.
        for key in ("pair_hybrid", "peak_hybrid"):
            prior[1 + keys.index(key)] = 3.
    w = coefficients(x[:, use], y, weights, l2, prior)
    return dict(kind="logistic", head=head, l2=l2, bias=float(w[0]),
                weights=dict(zip(keys, w[1:].tolist())))


def utility(counts):
    span, token, answer, tfp, afp, cfp = np.moveaxis(rates(counts), -1, 0)
    penalty = np.maximum(tfp - .30, 0) + np.maximum(afp - .30, 0) + np.maximum(cfp - .35, 0)
    return .56 * answer + .24 * token + .20 * span - .14 * tfp - .10 * afp - 1.5 * penalty


def calibrate(val, values, strict=False, vote=False, floor=0.):
    grid = PIVOTS if vote else GRID
    mask = (values >= .5 if vote else values[None, :] >= grid[:, None]).astype(int)
    curves = [mask[:, h] @ val.change[h] + val.empty[h].sum(0) for h in val.halves]
    cuts = []
    for h, c in zip(val.halves, curves):
        smooth = np.convolve(np.pad(utility(c), 2, "edge"), [.1, .2, .4, .2, .1], mode="valid")
        if strict or vote:
            reference = val.empty[h].sum(0) + (val.base[h] >= .5).astype(int) @ val.change[h]
            # Prefer thresholds meeting the same FP budget as the reference.
            excess = np.maximum(rates(c)[:, 3:5] - rates(reference)[3:5], 0.).sum(1)
            if strict:
                allowed = grid >= floor
                smooth[~allowed | (excess > excess[allowed].min())] = -np.inf
            else:
                smooth -= .5 * excess
        # When several pivots give the same result prefer one near the prior.
        if vote:
            smooth -= 1.e-6 * np.abs(grid - .35)
        cuts.append(int(np.argmax(smooth)))
    left, right = cuts
    center = (left + right) // 2
    combined = curves[0] + curves[1]
    both = combined[[left, right, center]]
    cross = curves[0][right] + curves[1][left]
    t, c, m = utility(both)
    score = .4 * min(t, c) + .4 * utility(cross) + .2 * m - .1 * abs(grid[left] - grid[right])
    if strict or vote:
        reference = val.empty.sum(0) + (val.base >= .5).astype(int) @ val.change
        score -= float(np.maximum(rates(both[2])[3:5] - rates(reference)[3:5], 0.).sum())
    return dict(cuts=grid[[left, right, center]].tolist(), objective=float(score),
                validation={**dict(zip(CUTS, map(totals, both))), "cross": totals(cross)})


def vote_trial(val, models, prevalence):
    logs, guarded = {}, {}
    for l2 in L2:
        base = models[f"agreement-{l2}-1.0"]
        for gain in (.75, 1.5, 3.):
            for relevance in (0., .35):
                key = f"votes-{l2}-{gain}-{relevance}"
                model = dict(base, gain=gain, threshold=.5, cap=.18, relevance=relevance)
                values = np.array([[readout(x, dict(model, pivot=p)) for x in val.signals] for p in PIVOTS])
                logs[key] = calibrate(val, values, vote=True)
                # The two heads must both beat the unconditional training
                # prevalence before either may promote a borderline answer.
                guarded[key] = calibrate(val, values, strict=True, vote=True, floor=prevalence)
                models[key] = dict(model, pivot=logs[key]["cuts"][2])
    winner = max(logs, key=lambda k: logs[k]["objective"])
    final = max(guarded, key=lambda k: guarded[k]["objective"])
    return logs, winner, guarded, final


def select(train, val, indices):
    assert train.names == val.names
    models = {"hybrid": dict(kind="hybrid")}
    for family in HEADS:
        for l2 in L2:
            models[f"{family}-{l2}"] = fit(train, indices, family, l2)
    original = list(models)[1:]
    for family in REVISIONS:
        for l2 in L2:
            models[f"{family}-{l2}"] = fit(train, indices, family, l2)
    for l2 in L2:
        d = fit(train, indices, "disc_only", l2)
        s = fit(train, indices, "slot_only", l2)
        for gain in (1., 2.):
            models[f"agreement-{l2}-{gain}"] = dict(kind="agreement", discourse=d, slots=s,
                                                    pivot=.35, gain=gain)
    logs, strict = {}, {}
    for name, model in models.items():
        values = np.array([readout(x, model) for x in val.signals])
        if name in original or name == "hybrid":
            logs[name] = calibrate(val, values)
        strict[name] = calibrate(val, values, strict=True)
        model["threshold"] = strict[name]["cuts"][2]
    winner = max(original, key=lambda k: logs[k]["objective"])
    conservative = max((k for k in models if k != "hybrid"), key=lambda k: strict[k]["objective"])
    votes, agreed, guarded, final = vote_trial(val, models, train.y[indices].mean())
    return models, logs, winner, strict, conservative, votes, agreed, guarded, final


def outer(train, val, folds, compare_all=True, exclude_source=False):
    """Nested selection uses val plus the training side of each outer split."""
    masks, decisions = {}, []
    for fold in sorted(set(folds)):
        idx = np.flatnonzero(folds == fold)
        held = val.calibration_except(fold) if exclude_source else val
        fit_ids = np.flatnonzero(folds != fold)
        models, logs, winner, strict, conservative, votes, agreed, guarded, final = select(train, held, fit_ids)
        decisions.append(dict(fold=str(fold), n=len(idx), chosen=winner, prevalence=float(train.y[fit_ids].mean()),
                              calibration=Counter(map(str, held.domain)),
                              thresholds={k: v["cuts"] for k, v in logs.items()},
                              objectives={k: v["objective"] for k, v in logs.items()},
                              strict=conservative, strict_thresholds={k: v["cuts"] for k,v in strict.items()},
                              strict_objectives={k: v["objective"] for k,v in strict.items()},
                              votes=agreed, pivots={k: v["cuts"] for k,v in votes.items()},
                              vote_objectives={k: v["objective"] for k,v in votes.items()},
                              guarded=final, guarded_pivots={k: v["cuts"] for k,v in guarded.items()},
                              guarded_objectives={k: v["objective"] for k,v in guarded.items()}))
        for prefix, table, selected in (("", logs, winner), ("strict-", strict, conservative),
                                        ("votes-", votes, agreed), ("guarded-", guarded, final)):
            names = list(table) if compare_all else []
            for label in names + ["nested"]:
                key = selected if label == "nested" else label
                model = models[key]
                for j in ([0, 1, 2] if label == "nested" else [2]):
                    tag = "" if prefix == "votes-" and label.startswith("votes-") else prefix
                    name = tag + label + "-" + CUTS[j]
                    mask = masks.setdefault(name, np.zeros(len(folds), bool))
                    threshold = table[key]["cuts"][j]
                    if table is votes or table is guarded:
                        model = dict(model, pivot=threshold)
                        threshold = .5
                    p = np.array([readout(train.signals[i], model) for i in idx])
                    mask[idx] = p >= threshold
    masks["reference"] = train.base >= .5
    checks = {}
    for label, mask in masks.items():
        checks[label] = train.evaluate(mask, folds, domains=compare_all and "nested" in label)
        if "nested" in label:
            rev = masks["reference"]
            y = train.y.astype(bool)
            checks[label]["answer_changes"] = dict(
                fp_removed=int((rev & ~mask & ~y).sum()), fp_added=int((~rev & mask & ~y).sum()),
                tp_recovered=int((~rev & mask & y).sum()), tp_lost=int((rev & ~mask & y).sum()))
        print(label, concise(checks[label]["total"]), flush=True)
    return dict(selection=decisions, results=checks)


def main():
    groups, folds = get_groups(VIEW, [], [], True, False)
    assert set(groups) == {"train", "val"} and sorted(Counter(folds).values()) == [110]*4 + [111]
    train, val = Cases(groups["train"]), Cases(groups["val"])
    assert len(train.rows) == 551 and list(map(len, val.halves)) == [75, 75]
    models, logs, original, strict, conservative, votes, agreed, guarded, winner = select(
        train, val, np.arange(len(train.rows)))
    model = dict(models[winner], pivot=guarded[winner]["cuts"][2])
    model_hash = export(REPORT / "role-params.json", model)
    for name, row in guarded.items():
        print(name, round(row["objective"], 4), row["cuts"], concise(row["validation"]["M"]), flush=True)
    print("selected", winner, model_hash, flush=True)
    # Check serving/model parity after serialization, independent of the fast path.
    import json
    stored = json.loads((REPORT / "role-params.json").read_bytes())
    check = np.array([risk(*val.inputs(i), stored) for i in range(len(val.rows))])
    assert np.array_equal(check, [readout(x, model) for x in val.signals])
    for i in np.flatnonzero((check >= .5) != (val.base >= .5)):
        direction = 1 if check[i] >= .5 else -1
        assert all(direction * (readout(val.signals[i], model[k]) - model["pivot"]) > 0
                   for k in ("discourse", "slots"))
    for label, pivot in zip(CUTS, guarded[winner]["cuts"]):
        values = np.array([readout(x, dict(model, pivot=pivot)) for x in val.signals])
        assert val.evaluate(values >= .5)["total"] == guarded[winner]["validation"][label]
    out = dict(
        development_only=True, view=VIEW, reference="hybrid/auto >= 0.50",
        training=551, calibration=[75, 75], folds=Counter(map(str, folds)),
        grid=GRID.tolist(), pivots=PIVOTS.tolist(), original_learned=original, strict_learned=conservative,
        vote_learned=agreed, selected_learned=winner, parameters_sha256=model_hash,
        prevalence=float(train.y.mean()),
        features_sha256={k: sha(data.x.astype("<f8").tobytes()) for k,data in (("train",train), ("val",val))},
        fold_assignment_sha256=sha(folds.astype("<i4").tobytes()),
        protocol="Same inclusive geometry hybrid/auto for every head. T,C are separate val halves. "
                 "M is their midpoint snapped down to the grid. Cross applies the other half's cut. "
                 "Five-fold and source transfer metrics refit and recalibrate in each training fold. "
                 "Nested selects among learned heads on val. Reference is fixed. No source at inference. "
                 "Stage 1 uses the original seven families. Stage 2 strict augments them with local "
                 "clause evidence, a soft coverage target, and two independent linguistic votes. "
                 "Strict restricts each half to the smallest possible token + answer FPR excess "
                 "over the fixed reference, then subtracts that pooled excess at midpoint from objective. "
                 "Stage 3 votes calibrates only the pivot for two disjoint feature sets: the hybrid cut "
                 "stays 0.50, the change is capped at 0.18. Votes subtracts 0.5 times the same positive "
                 "excess for each half and its full pooled amount at midpoint. Stage 4 guarded uses the "
                 "same two views with strict FP control and pivot at least the training prevalence. "
                 "Head and cut selection uses val only. Leave_source_out excludes each source from "
                 "head fitting only; transfer excludes it also from val. These are exploratory "
                 "iterations on the development set, not a blind evaluation.",
        formulas=dict(f1="2TP/(2TP+FP+FN)", fpr="FP/(FP+TN)",
                      span="1:1 match, IoU >= .5, TN undefined. FPR is computed on protocol candidates.",
                      utility=".56 AnswerF1 + .24 TokenF1 + .20 SpanF1 - .14 TokenFPR - .10 AnswerFPR "
                              "- 1.5 sum of positive excesses above .30/.30/.35 for token/answer/candidate",
                      objective=".4 min(U_T,U_C)+.4 U_cross+.2 U_M-.1 abs(cut_T-cut_C)"),
        reference_val=val.evaluate(val.base >= .5), trials=logs, strict_trials=strict, vote_trials=votes,
        guarded_trials=guarded,
        five_folds=outer(train, val, folds), leave_source_out=outer(train, val, train.domain, False),
        transfer=outer(train, val, train.domain, False, exclude_source=True),
        code={p: sha(Path(p).read_bytes()) for p in (
            "spanver/discourse38.py", "spanver/slots38.py", "spanver/role38.py", "spanver/grounds38.py",
            "spanver/support38.py", "spanver/levels38.py", "spanver/fact38.py", "tools/role_trial38.py",
            "tools/scoreboard38.py", "tools/blend38.py")},
    )
    export(REPORT / "role-study.json", out)


if __name__ == "__main__":
    main()
