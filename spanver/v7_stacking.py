# SPDX-License-Identifier: MIT
# Original V7 stacking logic; LICENSE-V7. No corpus/model/network IO.
"""A-inner-OOF lexical + DL logistic stacking, never pooled outer scores.

Both bases and lexical IDF exclude C, T and their own inner prediction fold.
The frozen synthetic initializer excluded ALL gold. Fit the two-feature meta
head on A only; apply it to independently refitted-A C/T emissions. Decoder
policy is calibrated separately on C by the caller. Fixed regularization,
no tuning against T or combined outer labels. No runtime promotion.
"""
import math

from spanver.v7_inputs import digest, nested_graph
from spanver.v7_token_labels import answer_labels

FEATURES = ("lexical_logit", "DL_logit")
EPSILON = 1e-6
PARAMETERS = {"C": 1., "solver": "lbfgs", "max_iter": 1000, "random_state": 20261203,
              "fit_intercept": True, "class_weight": None, "tol": 1e-8}


def validate_exclusions(gold, chain, records, refit):
    """Fail closed on incomplete/duplicate/naively pooled base ledgers.

    This validates the declared graph; the caller must bind it to actual fit
    journals/artifact hashes. A graph alone is NOT proof that fitting executed.
    """
    if (type(chain.get("outer_fold")) is not int or chain["outer_fold"] not in range(5)
            or chain != nested_graph(gold)["chains"][chain["outer_fold"]]):
        raise ValueError("unchanged whole-source outer A/C/T and3inner DAG required")
    if len(records) != 3:
        raise ValueError("all3 A-only inner base fits required; no outer-score pooling")
    seen, membership = set(), {}
    for record in records:
        inner = record["inner_fold"]
        if type(inner) is not int or inner not in range(3) or inner in seen:
            raise ValueError("unique complete inner fits required")
        seen.add(inner); node = chain["inner_OOF"][inner]
        if (record["node"] != node or record["shared_pretrain_gold_labels_used"] is not False
                or any(record["fit_gold_ids"][base] != node["fit_gold_ids"] for base in ("encoder", "lexical", "idf"))):
            raise ValueError("both bases/IDF must exclude outer C/T and own inner targets")
        predictions = record["scores"]
        if set(predictions) != {"encoder", "lexical"} or any(set(p) != set(node["predict_ids"]) for p in predictions.values()):
            raise ValueError("every and only own inner target needs two excluded base emissions")
        for pid in node["predict_ids"]:
            if pid in membership: raise ValueError("A meta row predicted more than once")
            membership[pid] = inner
    if set(membership) != set(chain["A_fit_ids"]):
        raise ValueError("complete A-inner-OOF only meta population required")
    if (refit["fit_gold_ids"] != {base: chain["A_fit_ids"] for base in ("encoder", "lexical", "idf")}
            or refit["shared_pretrain_gold_labels_used"] is not False
            or set(refit["scores"]) != {"encoder", "lexical"}
            or any(set(p) != set(chain["C_calibration_ids"] + chain["outer_target_ids"]) for p in refit["scores"].values())):
        raise ValueError("refit-A only C/T emissions required; C cannot be added to training")
    return {"A_meta_pairs": len(membership), "inner_nodes": 3,
            "outer_T_or_C_in_base_or_meta_fit": False, "base_and_IDF_exclusions_identical": True,
            "A_inner_assignment_sha256": digest(membership), "graph_sha256": digest(chain),
            "ledger_check_is_not_standalone_proof_of_execution": True}


def features(encoder, lexical):
    import numpy as np
    if encoder["offsets"] != lexical["offsets"]:
        raise ValueError("base scores must use identical original answer-token geometry")
    first, second = encoder["probabilities"], lexical["probabilities"]
    if len(first) != len(second) or len(first) != len(encoder["offsets"]) or not first:
        raise ValueError("nonempty complete matched token features required")
    values = np.asarray([second, first], dtype=float).T
    if not np.isfinite(values).all() or (values < 0).any() or (values > 1).any():
        raise ValueError("finite probabilities in[0,1] required")
    values = np.clip(values, EPSILON, 1. - EPSILON)
    return np.log(values) - np.log1p(-values)


def fit_meta(rows_A, inner_records):
    """ONLY A rows and excluded inner predictions; pair-normalized token NLL.

    Lexical remains an explicit input. Learned logit coefficients are NOT
    convex blend percentages; neither weak DL nor its coefficient is forced
    to equal the lexical contribution. No T/C rows, labels or policy here.
    """
    import numpy as np
    from sklearn.exceptions import ConvergenceWarning
    from sklearn.linear_model import LogisticRegression
    import warnings
    scores = {base: {} for base in ("encoder", "lexical")}
    for record in inner_records:
        for base in scores:
            overlap = set(scores[base]) & set(record["scores"][base])
            if overlap: raise ValueError("duplicate A-inner base predictions")
            scores[base].update(record["scores"][base])
    if (not rows_A or len({r["pair_id"] for r in rows_A}) != len(rows_A)
            or any(set(s) != {r["pair_id"] for r in rows_A} for s in scores.values())):
        raise ValueError("fit_meta may receive exactly the complete A-inner rows, never C/T")
    vectors, labels, weights, offsets = [], [], [], [0]
    for row in rows_A:
        pid = row["pair_id"]; dl, lexical = scores["encoder"][pid], scores["lexical"][pid]
        x = features(dl, lexical); n = len(dl["offsets"])
        y = np.asarray(answer_labels(row["model_output"], dl["offsets"], [1] * n, [1] * n, row["spans"])["labels"])
        active = y != -100
        if not active.any(): raise ValueError("active A answer labels required")
        vectors.append(x[active]); labels.append(y[active]); weights.extend([1. / int(active.sum())] * int(active.sum()))
        offsets.append(offsets[-1] + int(active.sum()))
    x, y, w = np.concatenate(vectors), np.concatenate(labels), np.asarray(weights, dtype=float)
    if set(np.unique(y)) != {0, 1}: raise ValueError("both A-local token classes required for meta")
    with warnings.catch_warnings():
        warnings.simplefilter("error", ConvergenceWarning)
        model = LogisticRegression(**PARAMETERS).fit(x, y, sample_weight=w)
    exported = {"schema": "v7-A-inner-OOF-logit-meta-v1", "features": list(FEATURES), "epsilon": EPSILON,
        "parameters": PARAMETERS, "coefficients": model.coef_[0].tolist(), "intercept": float(model.intercept_[0]),
        "fit_A_pairs": len(rows_A), "fit_tokens": len(y), "token_positive": int(y.sum()),
        "pair_normalized_total_weight": float(w.sum()), "iterations": int(model.n_iter_[0]),
        "meta_fit_pair_order_sha256": digest([r["pair_id"] for r in rows_A]),
        "C_or_T_used_for_meta_fit": False, "coefficients_are_not_convex_blend_percentages": True,
        "lexical_is_explicit_input": True}
    reproduced = _probabilities(x, exported)
    if not np.isfinite(reproduced).all() or np.max(np.abs(reproduced - model.predict_proba(x)[:, 1])) > 1e-12:
        raise ValueError("portable meta probabilities differ from fitted estimator")
    return exported, {"vectors": x, "labels": y, "weights": w, "pair_offsets": np.asarray(offsets, dtype=np.int64)}


def _probabilities(x, meta):
    import numpy as np
    if (meta["schema"] != "v7-A-inner-OOF-logit-meta-v1" or meta["features"] != list(FEATURES)
            or meta["epsilon"] != EPSILON or len(meta["coefficients"]) != 2
            or any(not math.isfinite(v) for v in meta["coefficients"] + [meta["intercept"]])):
        raise ValueError("explicit finite two-base logistic head required")
    z = x @ np.asarray(meta["coefficients"]) + meta["intercept"]
    # Stable sigmoid; no overflow warning masked or clipped probability score.
    return np.exp(-np.logaddexp(0., -z))


def apply_meta(encoder, lexical, meta):
    if set(encoder) != set(lexical): raise ValueError("complete matched excluded C/T base scores required")
    return {pid: {"offsets": encoder[pid]["offsets"], "probabilities": _probabilities(features(encoder[pid], lexical[pid]), meta).tolist()}
            for pid in encoder}
