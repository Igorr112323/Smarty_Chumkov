"""Fresh lexical candidate training on the approved SHA-verified train/val registry.

Training-only dependencies: requirements-train-lexical.txt. No legacy model is
loaded, no held data is opened, and no bundled runtime weights are overwritten.
The candidate is NOT provenance for the still-legacy v26/encoder/calibration.
"""
import argparse
from collections import Counter
from contextlib import contextmanager
import itertools
import platform
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from spanver import ranker
from spanver.evaluate import PROTOCOL_VERSION, iou, metrics
from tools.evaluate_protocol import target_status
from tools.protocol_common import provenance, sha256, source_manifest, write_json
from tools.training_registry import load_registry

SEED = 0
MAX_TOKEN_FPR = 0.35
CONFIGURATIONS = tuple(itertools.product((0.40, 0.50, 0.60), (0.50, 0.60, 0.70), (1, 2))) + ((1.0, 1.0, 1),)
SCOPE = "Fresh two-stage lexical candidate only; not complete-runtime acceptance or a model delivery bundle."


def build_rows(pairs):
    from spanver.claims import candidate_spans
    from spanver.ranker import FeatureContext

    rows = []
    for pair in pairs:
        answer = pair.get("model_output") or ""
        document = pair.get("document_text") or ""
        gold = pair.get("spans") or []
        context = FeatureContext(answer, document)
        for start, end, fragment in candidate_spans(answer):
            x = context.vector(fragment, start, end)
            label = int(any(iou(start, end, item["start"], item["end"]) >= 0.5 for item in gold))
            rows.append((pair["pair_id"], x, label))
    return rows


def params_of(scaler, classifier):
    return {
        "w": [round(float(value), 8) for value in classifier.coef_[0]],
        "b": round(float(classifier.intercept_[0]), 8),
        "mu": [round(float(value), 8) for value in scaler.mean_],
        "sd": [round(float(value), 8) for value in scaler.scale_],
    }


def fit_models(pairs, rows):
    # Import only AFTER argument and registry validation. --help and policy
    # regression tests remain usable in the stdlib/clean environment.
    import numpy as np
    import scipy
    import sklearn
    from sklearn.linear_model import LogisticRegression
    from sklearn.preprocessing import StandardScaler

    X = np.asarray([row[1] for row in rows], dtype=float)
    y = np.asarray([row[2] for row in rows], dtype=int)
    if not len(rows) or set(y) != {0, 1} or not np.isfinite(X).all():
        raise ValueError("training needs finite features and both candidate classes")
    scale = StandardScaler().fit(X)
    classifier = LogisticRegression(
        C=1.0, max_iter=2000, class_weight={0: 1, 1: 4}, random_state=SEED, solver="lbfgs"
    ).fit(scale.transform(X), y)
    candidate_params = params_of(scale, classifier)
    # Use exported/rounded runtime probabilities, not a different sklearn path,
    # for the pair features. Include pairs even when they have no candidates.
    by_id = {pair["pair_id"]: {"features": [], "scores": [], "pair": pair} for pair in pairs}
    for pid, values, _label in rows:
        by_id[pid]["features"].append(values)
        by_id[pid]["scores"].append(ranker._logit(values, candidate_params, ranker.FEATURE_COUNT))
    Xp = np.asarray([
        ranker.pair_features(entry["features"], entry["scores"], entry["pair"].get("model_output") or "")
        for entry in by_id.values()
    ], dtype=float)
    yp = np.asarray([int(bool(pair.get("spans"))) for pair in pairs], dtype=int)
    if set(yp) != {0, 1} or not np.isfinite(Xp).all():
        raise ValueError("training needs finite features and both pair classes")
    pair_scale = StandardScaler().fit(Xp)
    pair_classifier = LogisticRegression(
        C=1.0, max_iter=2000, class_weight={0: 1, 1: 2}, random_state=SEED, solver="lbfgs"
    ).fit(pair_scale.transform(Xp), yp)
    return {"cand": candidate_params, "pair": params_of(pair_scale, pair_classifier)}, {
        "candidate_rows": len(rows),
        "positive_candidates": int(y.sum()),
        "pairs_without_candidates": sum(not entry["features"] for entry in by_id.values()),
        "versions": {
            "python": platform.python_version(),
            "numpy": np.__version__,
            "scipy": scipy.__version__,
            "scikit_learn": sklearn.__version__,
        },
        "models": {
            "candidate": "LogisticRegression(C=1, class_weight={0:1,1:4}, max_iter=2000, solver=lbfgs)",
            "pair_gate": "LogisticRegression(C=1, class_weight={0:1,1:2}, max_iter=2000, solver=lbfgs)",
        },
    }


@contextmanager
def candidate_model(weights):
    """Run the real stdlib decoder against ONLY freshly fitted in-memory weights."""
    from spanver import boundaries
    previous, previous_v26, previous_decoder = ranker._WEIGHTS, ranker._V26, ranker._DECODER_CONFIG
    previous_boundaries = boundaries._CONFIG
    ranker._WEIGHTS, ranker._V26, ranker._DECODER_CONFIG, boundaries._CONFIG = weights, {}, {}, {}
    try:
        yield
    finally:
        ranker._WEIGHTS, ranker._V26, ranker._DECODER_CONFIG = previous, previous_v26, previous_decoder
        boundaries._CONFIG = previous_boundaries


def select_config(weights, val, max_token_fpr):
    grid, best = [], None
    with candidate_model(weights):
        for gate, threshold, max_spans in CONFIGURATIONS:
            def predictor(pair):
                return ranker.select_spans(
                    pair.get("model_output") or "", pair.get("document_text") or "",
                    gate=gate, threshold=threshold, max_spans=max_spans, nms_iou=0.10,
                )
            result = metrics(val, predictor)
            row = {
                "gate": gate, "threshold": threshold, "max_spans": max_spans,
                "span_f1": result["span_level"]["f1"],
                "token_f1": result["token_level"]["f1"],
                "pair_f1": result["pair_existence"]["f1"],
                "token_fpr": result["token_level"]["fpr"],
                "pair_fpr": result["pair_existence"]["fpr"],
            }
            grid.append(row)
            if row["token_fpr"] <= max_token_fpr:
                key = (row["span_f1"], row["token_f1"], row["pair_f1"], -row["token_fpr"], -row["pair_fpr"])
                if best is None or key > best[0]:
                    best = (key, row)
        if best is None:
            raise ValueError("no val configuration satisfies the explicit token-FPR constraint")
        chosen = best[1]
        weights["config"] = {key: chosen[key] for key in ("gate", "threshold", "max_spans")}
        weights["config"]["nms_iou"] = 0.10
        # A final pass through the default candidate runtime, not a surrogate.
        result = metrics(val, lambda pair: ranker.select_spans(pair.get("model_output") or "", pair.get("document_text") or ""))
    return result, grid


def main(argv=None, *, root=ROOT):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--registry", default=None, help="Approved frozen directory; default out/data. Arbitrary data do not pass SHA pins.")
    parser.add_argument("--weights", default="out/training/ranker_weights.json", help="Candidate output only, outside spanver/")
    parser.add_argument("--report", default="out/training/training.json")
    parser.add_argument("--max-token-fpr", type=float, default=MAX_TOKEN_FPR)
    parser.add_argument("--reason", default="", help="Recorded experiment purpose; never held-derived selection")
    args = parser.parse_args(argv)
    if not 0.0 <= args.max_token_fpr <= 1.0:
        parser.error("--max-token-fpr must be in [0, 1]")
    weights_path, report_path = Path(args.weights), Path(args.report)
    if weights_path.resolve() == report_path.resolve():
        parser.error("weights and report must be separate files")
    if any(path.resolve().is_relative_to((Path(root) / "spanver").resolve()) for path in (weights_path, report_path)):
        parser.error("candidate training must not overwrite bundled runtime; promote through a separately reviewed complete-provenance PR")
    report = {"scope": SCOPE, "provenance": provenance(), "reason": args.reason, "protocol_version": PROTOCOL_VERSION, "fit_complete": False}
    try:
        train, val, data = load_registry(args.registry, root=root, with_provenance=True)
        report.update(data)
        report["source_sha256"] = source_manifest()
        rows = build_rows(train)
        weights, details = fit_models(train, rows)
        val_result, grid = select_config(weights, val, args.max_token_fpr)
        write_json(weights_path, weights)
        report.update(details)
        report.update(
            fit_complete=True,
            seed=SEED,
            train_pairs=len(train),
            train_sources=dict(sorted(Counter(pair.get("source_dataset", "unknown") for pair in train).items())),
            val_pairs=len(val),
            config=weights["config"],
            selection={"split": "val", "constraint": "token_level.fpr <= max_token_fpr", "max_token_fpr": args.max_token_fpr,
                       "objective": "span F1, token F1, pair-existence F1, then lower token/pair FPR; first grid item breaks exact ties",
                       "abstain_baseline_in_grid": True},
            val=val_result,
            val_target_status=target_status(val_result),
            grid=grid,
            weights=weights_path.name,
            weights_sha256=sha256(weights_path),
            initialization="fresh fits; no legacy model/checkpoint loaded",
            question_mode="document_plus_answer",
            runtime_promoted=False,
        )
    except (OSError, ValueError, KeyError, ImportError) as error:
        report["error"] = type(error).__name__ + ": " + str(error)
    write_json(report_path, report)
    summary = {key: report[key] for key in ("scope", "fit_complete", "config", "val_target_status", "weights_sha256", "error") if key in report}
    import json
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0 if report["fit_complete"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
