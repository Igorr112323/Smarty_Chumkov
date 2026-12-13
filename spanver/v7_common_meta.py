# SPDX-License-Identifier: MIT
"""Single-view common-wave heads, same240-iteration own-A algorithm as TV0/e6.

Unlike mutating an old variant's name/views, these heads explicitly identify
the legal/repeat/clean source. No corpus/model IO. Original candidate geometry,
pair-normalized4:1 candidate class weights and fixed stronger GBM parameters
are unchanged. Only actual excluded A-inner emissions may enter the matrix.
"""
from spanver import v7_candidate_stacking as native
from spanver.v7_inputs import digest
from spanver.v7_common_schedule import LANES as LEGAL_LANES
LANES = (*LEGAL_LANES, "self_training")

PARAMETERS = {"max_iter": 240, "max_leaf_nodes": 15, "min_samples_leaf": 10,
              "l2_regularization": 0.5, "learning_rate": 0.05, "early_stopping": False, "random_state": 20261203}
FEATURES = tuple(native.BASE_FEATURES + native.DL_FEATURES)
SCHEMA = "v7-common-single-view-A-inner-OOF-v1"


def design(rows, records):
    import numpy as np
    from spanver.evaluate import iou
    from spanver.v7_system_fusion import indexed_records
    index = indexed_records(records)
    if (not rows or len({r["pair_id"] for r in rows}) != len(rows) or any(r.get("split") != "train" for r in rows)
            or set(index) != {r["pair_id"] for r in rows}):
        raise ValueError("every and only excluded own-A inner emission required")
    xs, ys, ws, coordinates, offsets = [], [], [], [], [0]
    for row in rows:
        record = index[row["pair_id"]]
        lexical = record["native_lexical"][row["pair_id"]]
        x = native.candidate_features(row, record["scores"]["encoder"][row["pair_id"]], lexical, include_DL=True)
        y = np.asarray([int(max((iou(a, b, s["start"], s["end"]) for s in row["spans"]), default=0.) >= .5)
                        for a, b in lexical["coordinates"]], dtype=np.int32)
        weights = np.where(y == 1, 4., 1.); weights /= weights.sum()
        xs.append(x); ys.append(y); ws.append(weights); coordinates.extend(lexical["coordinates"])
        offsets.append(offsets[-1] + len(y))
    return {"vectors": np.concatenate(xs), "labels": np.concatenate(ys), "weights": np.concatenate(ws),
            "coordinates": np.asarray(coordinates, dtype=np.int32), "pair_offsets": np.asarray(offsets, dtype=np.int64)}


def fit(rows, records, lane):
    import numpy as np
    from sklearn.ensemble import HistGradientBoostingClassifier
    from spanver.exact_forests import compile_forest
    from tools.train_detector_ranker import export
    if lane not in LANES: raise ValueError("explicit common legal/control source required")
    matrix = design(rows, records)
    x, y, weights = (matrix[k] for k in ("vectors", "labels", "weights"))
    if set(np.unique(y)) != {0, 1}: raise ValueError("both A-local candidate classes required")
    fitted = HistGradientBoostingClassifier(**PARAMETERS).fit(x, y, sample_weight=weights)
    forest = export(fitted); forest["n_features"] = x.shape[1]; predict = compile_forest(forest)
    if np.max(np.abs(fitted.predict_proba(x)[:, 1] - np.asarray([predict(v) for v in x]))) > 1e-10:
        raise ValueError("common fitted/exported meta forest parity failed")
    head = {"schema": SCHEMA, "lane": lane, "features": list(FEATURES), "parameters": dict(PARAMETERS), "forest": forest,
            "iterations_completed": int(fitted.n_iter_), "fit_A_pairs": len(rows), "fit_candidates": len(y),
            "positive_candidates": int(y.sum()), "meta_fit_pair_order_sha256": digest([r["pair_id"] for r in rows]),
            "meta_fitted_on_A_inner_OOF_only": True, "C_or_T_used_for_fit": False,
            "lexical_IDF_reused_without_refit": True}
    return head, matrix


def apply(rows, encoder, lexical, head):
    from spanver.exact_forests import compile_forest
    if (head.get("schema") != SCHEMA or head.get("lane") not in LANES or head.get("features") != list(FEATURES)
            or head.get("parameters") != PARAMETERS or head.get("iterations_completed") != PARAMETERS["max_iter"]
            or head.get("C_or_T_used_for_fit") is not False or head.get("meta_fitted_on_A_inner_OOF_only") is not True
            or set(encoder) != set(lexical) or set(encoder) != {r["pair_id"] for r in rows}):
        raise ValueError("fixed complete aligned excluded C/T head/emissions required")
    predict = compile_forest(head["forest"])
    return {r["pair_id"]: {"coordinates": lexical[r["pair_id"]]["coordinates"], "probabilities": [predict(v) for v in
            native.candidate_features(r, encoder[r["pair_id"]], lexical[r["pair_id"]], include_DL=True)]} for r in rows}
