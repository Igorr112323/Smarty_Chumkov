"""Train and export an independent lexical model. Development split only.

    python -B -m tools.legacy_trial38
"""
from __future__ import annotations

import os
for var in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ[var] = "1"

import json
from collections import Counter
from pathlib import Path
import sys
import time
import zlib

import numpy as np

from spanver import legacy38 as lex
from tools.scoreboard38 import CounterRow, REPORT, ROOT, concise, data, ev, export, rates, report, sha, totals

DIR = ROOT / "legacy"
FEATURES = DIR / "features.npz"
MODEL = DIR / "lexical.json.zlib"


def materialize(rows):
    DIR.mkdir(parents=True, exist_ok=True)
    sources = ["spanver/" + module + ".py" for module in (
        "legacy38", "discourse38", "slots38", "fact38", "claim_inference", "module", "compact_claims",
        "support_windows", "protocol_candidates", "russian_stem", "evidence34")]
    key = sha(json.dumps([(r["model_output"], r["document_text"]) for r in rows],
                         ensure_ascii=False).encode() + b"".join(Path(p).read_bytes() for p in sources))
    if FEATURES.is_file():
        with np.load(FEATURES, allow_pickle=False) as buf:
            if str(buf["key"]) == key:
                return {k: buf[k] for k in buf.files}
    values = []
    for i, r in enumerate(rows):
        values.append(lex.encode(r["model_output"], r["document_text"]))
        if i % 100 == 0:
            print("encode", i, flush=True)
    mats = dict(key=np.array(key), X=np.stack([d[0] for d in values]),
                U=np.concatenate([d[1] for d in values]),
                B=np.asarray([t for d in values for t in d[2][1:]], dtype=np.int32),
                I=np.repeat(np.arange(len(rows)), [len(d[1]) for d in values]),
                F=np.asarray([d[2][0] for d in values], dtype=np.int32),
                K=np.asarray([k for d in values for k in d[3]], dtype=np.int32),
                J=np.repeat(np.arange(len(rows)), [len(d[3]) for d in values]))
    np.savez_compressed(FEATURES, **mats)
    return mats


def prepare(rows, mat):
    mat["S"] = np.zeros((len(rows), 16384), np.uint8)
    mat["S"][mat["J"], mat["K"]] = 1
    y = np.zeros((len(rows), 4))
    target = np.zeros((len(mat["I"]), 4))
    weight = np.zeros(len(target))
    mat["groups"] = []
    rank_x, rank_i, rank_y, rank_w, rank_groups = [], [], [], [], []
    def labels(l,h,g):
        q = max((ev.iou(l,h,*r) for r in g), default=0.)
        fraction = sum(max(0, min(h,b)-max(l,a)+1) for a,b in g) / (h-l+1)
        return (q >= .5, q, min(1., fraction), (l,h) in g)
    for i, row in enumerate(rows):
        ids = np.flatnonzero(mat["I"] == i)
        mat["groups"].append(ids)
        g = [(s["start"], s["end"]) for s in row["spans"]]
        counts = CounterRow(row)
        broad = any(ev.iou(*map(int, mat["F"][i]), *b) >= .5 for b in g)
        covered = counts.reference.bit_count() / max(1, len(counts.ends) // 2)
        y[i] = (bool(g), broad, bool(g) and not broad, covered)
        boxes = [tuple(map(int, b)) for b in [mat["F"][i], *mat["B"][ids]]]
        rank_x.append(lex.region_matrix(mat["X"][i], mat["U"][ids], boxes))
        rank_groups.append(np.arange(len(rank_i),len(rank_i)+len(boxes)))
        rank_i.extend([i]*len(boxes))
        rank_y.extend(labels(l,h,g) for l,h in boxes)
        # One whole-answer example per document. Subregions share weight
        # so lengthy lists do not drown out short, independently scored claims.
        rank_w.extend([1.] + [1./np.sqrt(max(1,len(ids)))]*len(ids))
        # A whole-answer label must not teach every large partial candidate
        # to fire. The local expert is trained on partial and clean cases.
        if broad:
            continue
        if len(ids):
            target[ids] = np.asarray(rank_y[-len(ids):])
            hits = max(1, int(target[ids, 0].sum()))
            weight[ids] = np.where(target[ids, 0] > 0, 2.25/hits, 1./np.sqrt(len(ids)))
    mat.update(y=y, target=target, weight=weight, rx=np.vstack(rank_x), ri=np.array(rank_i),
               ry=np.asarray(rank_y), rw=np.array(rank_w), rg=rank_groups)


def standardize(x, train):
    mu = x[train].mean(0)
    sd = np.maximum(.15, x[train].std(0))
    return np.clip((x-mu)/sd, -3., 3.), mu, sd


def linear(mat, train, dest):
    from sklearn.linear_model import LogisticRegression
    z, mu, sd = standardize(mat["X"].astype(float), train)
    # Exclude rare tokens, fit every corpus statistic within the training fold.
    keys = np.flatnonzero(mat["S"][train].sum(0) >= 5)
    design = np.column_stack([z, 2.5*mat["S"][:, keys]])
    x = np.vstack([design[train], design[train]])
    y = np.repeat([0, 1], len(train))
    result, heads = [], []
    for label in mat["y"][train].T:
        clf = LogisticRegression(C=.012, tol=1.e-7, max_iter=350, solver="lbfgs")
        clf.fit(x, y, sample_weight=np.r_[1.-label, label])
        result.append(clf.predict_proba(design[dest])[:, 1])
        w = clf.coef_[0]
        heads.append([float(clf.intercept_[0]), w[:len(mu)].tolist(),
                      {str(k): float(v) for k,v in zip(keys, 2.5*w[len(mu):], strict=True)}])
    return np.column_stack(result), dict(mean=mu.tolist(), sd=sd.tolist(), heads=heads)


def serialize(reg):
    """Preorder tree arrays. Leaf values retain full floating precision."""
    packed = []
    for tree in reg.estimators_:
        t = tree.tree_
        nodes = []
        for j, left in enumerate(t.children_left):
            if left == -1:
                nodes.append([-1] + t.value[j,:,0].tolist())
            else:
                assert left == j+1
                nodes.append([int(t.feature[j]), float(t.threshold[j]), int(t.children_right[j])])
        packed.append(nodes)
    return packed


def fit(mat, train, dest, save=False):
    from sklearn.ensemble import ExtraTreesRegressor, RandomForestRegressor
    assert not np.intersect1d(train, dest).size
    x = mat["X"]
    extra = ExtraTreesRegressor(n_estimators=128, max_depth=9, min_samples_leaf=4,
                                max_features=.30, n_jobs=1, random_state=38041)
    bags = RandomForestRegressor(n_estimators=64, max_depth=8, min_samples_leaf=5,
                                 max_features=.27, n_jobs=1, random_state=38042)
    extra.fit(x[train], mat["y"][train])
    bags.fit(x[train], mat["y"][train])
    style, coeff = linear(mat, train, dest)
    heads = np.stack([extra.predict(x[dest]), bags.predict(x[dest]), style], axis=1)
    mask = np.isin(mat["I"], train) & (mat["weight"] > 0)
    sub = ExtraTreesRegressor(n_estimators=112, max_depth=9, min_samples_leaf=5,
                              max_features=.30, n_jobs=1, random_state=38043)
    sub.fit(mat["U"][mask], mat["target"][mask], sample_weight=mat["weight"][mask])
    ids = np.isin(mat["I"], dest)
    local = np.zeros_like(mat["target"])
    local[ids] = sub.predict(mat["U"][ids])
    ranker = ExtraTreesRegressor(n_estimators=128, max_depth=10, min_samples_leaf=5,
                                 max_features=.30, n_jobs=1, random_state=38044)
    mask = np.isin(mat["ri"], train)
    ranker.fit(mat["rx"][mask],mat["ry"][mask],sample_weight=mat["rw"][mask])
    rank = np.zeros_like(mat["ry"])
    ids = np.isin(mat["ri"], dest)
    rank[ids] = ranker.predict(mat["rx"][ids])
    result = {}
    for i, a in zip(dest, heads, strict=True):
        group = mat["groups"][i]
        boxes = [tuple(map(int, b)) for b in [mat["F"][i], *mat["B"][group]]]
        result[int(i)] = (a, local[group], boxes, rank[mat["rg"][i]])
    model = None
    if save:
        model = dict(schema=lex.SCHEMA, extra=serialize(extra), bags=serialize(bags), linear=coeff,
                     local=serialize(sub), regions=serialize(ranker), dimensions=[x.shape[1], mat["U"].shape[1]])
    return result, model


def profile(matrix, n, end):
    predictions, model = fit(matrix, np.arange(n), np.arange(n,end), save=True)
    p = np.stack([row[0] for row in predictions.values()])
    q = np.array([row[1].max(0) if len(row[1]) else np.zeros(4) for row in predictions.values()])
    print("model bytes", len(zlib.compress(json.dumps(model, separators=(",",":")).encode())))
    for label in range(3):
        group = (matrix["y"][n:,0]==0) if not label else (matrix["y"][n:,label]==1)
        print("calibration group", label, int(group.sum()))
        print(np.round(p[group].mean(0), 3), np.round(q[group].mean(0), 3))
    for i, row in predictions.items():
        descriptor = matrix["X"][i], matrix["U"][matrix["groups"][i]], row[2], np.flatnonzero(matrix["S"][i])
        actual = lex.scores(descriptor, model)
        assert all(np.allclose(x, z, atol=1.e-10, rtol=0.) for x,z in zip(row[:2], actual[:2]))
    print("matrix/portable parity", len(predictions))


GRID = np.round(np.arange(.12, .681, .02), 3)
MIXES = {
    "trees": [.65,.35,0.], "style": [0.,0.,1.],
    "both": [.45,.25,.30], "language": [.25,.15,.60],
}
RISKS = {
    "legacy": [.60,.22,0.,.18,0.],
    "broad": [.36,.43,0.,.11,.10],
    "joint": [.58,.13,.07,.10,.12],
}
GEOMETRY = {
    "whole": (0.,0.,2.), "decisive": (.22,.85,.07), "independent": (0.,.60,.04),
    "partial": (.28,.70,.04), "sensitive": (.42,.55,.05),
}
RANKS = {"soft": [.58,.24,.18,0.], "precise": [.40,.22,.10,.28]}
OBJECTS = {"direct": [.63,.20,.07,.10], "boundary": [.34,.23,.13,.30]}
PRICES = {"none": (1.,0.,0.), "moderate": (.80,.08,.10), "specific": (.85,.17,.12),
          "claims": (.62,.20,.20), "conditional": (.45,.10,.18), "unanimous": (.70,.04,.05)}
RANK_RISK = {"pair": [.60,.22,.18,0.,0.], "region": [.36,.12,.07,.30,.15]}


def utility(c):
    s, t, a, u, v, w = np.moveaxis(rates(c), -1, 0)
    barrier = np.maximum(0,u-.32) + np.maximum(0,v-.35) + np.maximum(0,w-.35)
    return s + .20*t + .12*a - .10*u - 2.3*barrier


def optimize(curves, matched):
    def quality(raw, balanced):
        return .45*utility(raw) + .55*utility(balanced)
    indices = []
    for raw, balanced in zip(curves, matched):
        smoothed = np.convolve(np.pad(quality(raw, balanced), 2, "edge"),
                               [.08,.22,.40,.22,.08], mode="valid")
        indices.append(int(smoothed.argmax()))
    left, right = indices
    center = (left + right) // 2
    design = [left, right, center]
    aggregate = sum(curves)
    cross = curves[0][right] + curves[1][left]
    cross_weighted = matched[0][right] + matched[1][left]
    t,c,m = quality(aggregate[design], sum(matched)[design])
    score = .50*min(t,c) + .20*m + .30*quality(cross, cross_weighted) - .15*abs(GRID[left]-GRID[right])
    return dict(cuts=GRID[design].tolist(), objective=float(score),
                val={**dict(zip("TCM", map(totals, aggregate[design]))), "cross": totals(cross)})


def strata(rows):
    # Sources only affect validation weights, never the classifier.
    return [(row["domain"], bool(row["spans"])) for row in rows]


def calibrate(training, val, halves, forecasts):
    """Select a policy on val, independently of any outer estimates."""
    counters = [CounterRow(row) for row in val]
    empty = np.array([c.counts([]) for c in counters])
    full = np.array([c.counts([p[2][0]]) for c,p in zip(counters, forecasts)])
    base = np.stack([p[0] for p in forecasts])
    dist = Counter(strata(training))
    strata_val = strata(val)
    weights = np.zeros(len(val))
    for subset in halves:
        seen = Counter(strata_val[i] for i in subset)
        for i in subset:
            key = strata_val[i]
            relative = dist[key] / len(training) * len(subset)
            weights[i] = np.clip((relative+1.)/(seen[key]+1.), .45, 4.)
    logs = {}
    for rank, local_weights in RANKS.items():
        values = [p[1] @ np.asarray(local_weights) for p in forecasts]
        indices = [int(v.argmax()+1) if len(v) else 0 for v in values]
        local = np.array([v.max() if len(v) else 0. for v in values])
        region = np.array([c.counts([p[2][j]]) for c,p,j in zip(counters,forecasts,indices)])
        for blend, mixture in MIXES.items():
            pair = np.einsum("r,nrd->nd", mixture, base)
            for risk_name, vector in RISKS.items():
                risk = np.column_stack([pair,local]) @ vector
                mask = (risk[None,:] >= GRID[:,None]).astype(np.int32)
                for mode, (prior,ratio,offset) in GEOMETRY.items():
                    if mode == "whole" and rank != "soft":
                        continue
                    use = (local + prior * pair[:,2]) > (ratio * pair[:,1] + offset)
                    delta = np.where(use[:,None], region, full) - empty
                    curves, matched = [], []
                    for idx in halves:
                        curves.append(mask[:,idx] @ delta[idx] + empty[idx].sum(0))
                        w = weights[idx]
                        matched.append((mask[:,idx]*w) @ delta[idx] + w @ empty[idx])
                    record = optimize(curves, matched)
                    record["policy"] = dict(blend=mixture, local=local_weights, risk=vector,
                                            prior=prior, ratio=ratio, offset=offset)
                    logs["/".join([blend, risk_name, mode, rank])] = record
    winners = {}
    for family in ("trees", "style", "fusion", "local"):
        def eligible(k):
            mix, risk_name, geometry, rank = k.split("/")
            if family in ("trees","style"):
                return mix == family and geometry == "whole" and risk_name == "legacy"
            if family == "fusion":
                return geometry == "whole"
            return True
        winners[family] = max((k for k in logs if eligible(k)), key=lambda k: logs[k]["objective"])
    natural = [{b:c.counts([b]) for b in p[2]} for p,c in zip(forecasts,counters)]
    for obj, target in OBJECTS.items():
        for family in ("trees", "both", "language"):
            for strength, (mix, cost, prior) in PRICES.items():
                for risk_name, vector in RANK_RISK.items():
                    policy = dict(blend=MIXES[family], conditional=RANKS["soft"], region=target,
                                  mix=mix, cost=cost, prior=prior, risk=vector)
                    risk, boxes = zip(*(lex.region_choice(p,policy) for p in forecasts))
                    mask = (np.asarray(risk)[None,:] >= GRID[:,None]).astype(np.int32)
                    delta = np.array([d[b] for d,b in zip(natural,boxes)]) - empty
                    curves, matched = [], []
                    for idx in halves:
                        curves.append(mask[:,idx] @ delta[idx] + empty[idx].sum(0))
                        w = weights[idx]
                        matched.append((mask[:,idx]*w) @ delta[idx] + w @ empty[idx])
                    result = optimize(curves, matched)
                    result["policy"] = policy
                    logs["/".join(["rank", family, obj, strength, risk_name])] = result
    winners["rank"] = max((k for k in logs if k.startswith("rank/")), key=lambda k: logs[k]["objective"])
    winners["selected"] = max(logs, key=lambda k: logs[k]["objective"])
    return logs, winners


def portable_check(model, forecasts, val):
    """Reload the exported JSON and regenerate the entire validation split."""
    raw = json.dumps(model, allow_nan=False, sort_keys=True, separators=(",",":")).encode()
    MODEL.write_bytes(zlib.compress(raw, 9))
    digest = sha(MODEL.read_bytes())
    loaded = lex.load(MODEL, digest)
    correct = []
    for r, previous in zip(val, forecasts, strict=True):
        encoded = lex.encode(r["model_output"],r["document_text"])
        actual = lex.scores(encoded, loaded)
        assert previous[2] == actual[2]
        for x,y in zip(previous[:2], actual[:2]):
            assert np.allclose(x,y,atol=1.e-10,rtol=0.)
        if "regions" in loaded:
            assert np.allclose(previous[3], actual[3], atol=1.e-10, rtol=0.)
        value, box = lex.choose(actual, loaded["policy"])
        correct.append([box] if value >= loaded["threshold"] else [])
    return digest, report(val, correct)


def source_transfer(train, val, halves, mat):
    """A target source supplies neither fitting nor calibration labels."""
    from spanver.v7_inputs import document_keys
    masks = {key: [None]*len(train) for key in "TCM"}
    records = {}
    for name in sorted({r["domain"] for r in train}):
        excluded = [i for i,r in enumerate(train) if r["domain"] == name]
        keys = set().union(*(document_keys(train[i]) for i in excluded))
        fitted = [i for i,r in enumerate(train) if r["domain"] != name and not keys & document_keys(r)]
        use = np.array([i for i,r in enumerate(val) if r["domain"] != name and not keys & document_keys(r)])
        h = [np.flatnonzero(np.isin(use, side)) for side in halves]
        assert sum(map(len,h)) == len(use) and all(map(len,h))
        dest = len(train) + use
        predictions, _ = fit(mat, np.asarray(fitted), np.r_[dest,excluded])
        trials, selected = calibrate([train[i] for i in fitted], [val[i] for i in use],
                                    h, [predictions[i] for i in dest])
        key = selected["selected"]
        choice = trials[key]
        records[name] = dict(fit=len(fitted), calibration=list(map(len,h)), evaluate=len(excluded),
                             selected=key, **choice)
        for i in excluded:
            value, box = lex.choose(predictions[i], choice["policy"])
            for role, cut in zip("TCM", choice["cuts"]):
                masks[role][i] = [box] if value >= cut else []
        print("source", name, key, choice["cuts"], flush=True)
    results = {}
    for role, answers in masks.items():
        assert all(b is not None for b in answers)
        results[role] = report(train, answers)
        print("transfer", role, concise(results[role]["total"]), flush=True)
    return dict(selection=records, results=results)


def run(train, val, folds, halves, mat):
    import sklearn
    begin = time.monotonic()
    valid = np.arange(len(train), len(train)+len(val))
    pred, model = fit(mat, np.arange(len(train)), valid, save=True)
    forecasts = [pred[i] for i in valid]
    logs, winners = calibrate(train, val, halves, forecasts)
    for k,name in winners.items():
        rec = logs[name]
        print("selection", k, name, rec["cuts"], concise(rec["val"]["M"]), flush=True)
    selected = logs[winners["selected"]]
    model.update(policy=selected["policy"], threshold=selected["cuts"][2])
    if "region" not in selected["policy"]:
        # Do not ship the second experiment's unused forest.
        del model["regions"]
    digest, check = portable_check(model, forecasts, val)
    assert check["total"] == selected["val"]["M"]
    print("exported", digest, MODEL.stat().st_size, round(time.monotonic()-begin,1), flush=True)
    masks, choices = {}, []
    for fold in range(5):
        train_ids = np.flatnonzero(folds != fold)
        dest = np.flatnonzero(folds == fold)
        pred, _ = fit(mat, train_ids, np.r_[valid,dest])
        trials, heads = calibrate([train[i] for i in train_ids], val, halves, [pred[i] for i in valid])
        summary = {label: dict(name=key, **trials[key]) for label,key in heads.items()}
        choices.append(dict(fold=fold, fit=len(train_ids), evaluate=len(dest), selected=summary))
        for label, rec in summary.items():
            for j, role in enumerate("TCM"):
                answers = masks.setdefault(label+"-"+role, [None]*len(train))
                for i in dest:
                    value, box = lex.choose(pred[i], rec["policy"])
                    answers[i] = [box] if value >= rec["cuts"][j] else []
        print("fold", fold, heads["selected"], summary["selected"]["cuts"], round(time.monotonic()-begin,1), flush=True)
    results = {}
    for label, boxes in masks.items():
        assert all(b is not None for b in boxes)
        results[label] = report(train, boxes, folds)
        print(label, concise(results[label]["total"]), flush=True)
    study = dict(
        protocol="Development only. For each outer split, train on the other four folds and select "
                 "the policy only on the 150 validation examples. T/C are separate document-isolated "
                 "75-pair calibration halves. M uses the midpoint rounded down to the grid. "
                 "Cross applies the other half's threshold. Totals are unweighted raw counts. "
                 "Transfer repeats the experiment after excluding each scored source from both "
                 "fitting and validation. Its domain breakdown includes one very small source (n=2).",
        origin="Inspired by the v34/v36/v37 lexical support profiles, bagging, style regression and "
               "multi-task confidence estimates. Uses no archived predictions or archived parameters. "
               "Proper subregions come from the fixed clause and sentence inventory. No padding.",
        variants="Stage 1: trees and style score whole answers, fusion selects whole-answer policy, "
                 "local adds a partial-only conditional ranker. Stage 2: rank combines conditional "
                 "and joint region estimates with a cost for unsupported selection of clean tokens. "
                 "Selected chooses between both grids using the same validation objective.",
        objective="U = spanF1 + .20 tokenF1 + .12 answerF1 - .10 tokenFPR - 2.3 sum of positive "
                  "FPR excess above .32/.35/.35 (token,answer,candidate). Q=.45 U_raw+.55 U_weighted, "
                  "weights match source and positive/negative frequencies of the current training subset "
                  "with add-one smoothing and clipping to [.45,4]. Threshold smooths Q over five points. "
                  "Fitness=.50 min(Q_T,Q_C)+.20 Q_M+.30 Q_cross-.15 abs(cut_T-cut_C).",
        formula="F1=2TP/(2TP+FP+FN); FPR=FP/(FP+TN). Span TP uses 1:1 matches with character IoU>=.5. "
                "Free spans have undefined TN. Fragment FPR uses the fixed candidate universe.",
        matrix_key=str(mat["key"]), training=len(train), validation=len(val),
        numpy=np.__version__, sklearn=sklearn.__version__, grid=GRID.tolist(), winner=winners,
        profile=logs, selection=choices, oof=results, model_sha256=digest, exported_validation=check,
        model_size=MODEL.stat().st_size, transfer=source_transfer(train,val,halves,mat),
        code={p:sha(Path(p).read_bytes()) for p in ("spanver/legacy38.py", "tools/legacy_trial38.py",
                                                  "tools/scoreboard38.py")})
    export(REPORT/"legacy-study.json", study)


if __name__ == "__main__":
    train, val, folds, halves = data()
    pack = materialize(train + val)
    print({k:v.shape for k,v in pack.items()}, FEATURES.stat().st_size)
    if "--features" not in sys.argv:
        sys.path.append(str(Path("../lib36").resolve()))
        prepare(train+val, pack)
        if "--profile" in sys.argv:
            profile(pack, len(train), len(train)+len(val))
        else:
            run(train,val,folds,halves,pack)
