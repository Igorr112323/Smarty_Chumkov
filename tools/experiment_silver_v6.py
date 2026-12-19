"""One preregistered CI-only MT silver contribution; fixed model/policy, no search.

Parent and auxiliary sidecar must both pass the supported registry loader.
Fresh same-data control + silver(.20) use the unchanged encoder/five token
channels and estimator parameters. Both forests have independent-process exact
refits. Nothing is installed into spanver/ and no blind/held data is opened.
"""
import argparse
from collections import Counter
import copy
import json
import math
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from spanver import ensemble, fast_features, model_runtime, multispan, precision
from spanver.evaluate import iou, match_spans, metrics
from tools.auxiliary_census_v6 import deny_protected_opens
from tools.auxiliary_experiment_plan_v6 import PLAN, SILVER_WEIGHT, check_plan
from tools.detector_augmentation import generate
from tools.model_feature_cache import load as load_cache
from tools.protocol_common import provenance, sha256, write_json
from tools.train_model_head import AUGMENTATION_UNITS, canonical, fit
from tools.training_registry import load_registry, load_auxiliary_registry

def unique(folder, name):
    paths = list(Path(folder).rglob(name))
    if len(paths) != 1:
        raise ValueError("one verified feature file required: " + name)
    return paths[0]


def append_weak_candidates(matrix, pair, table, *, source_weight=SILVER_WEIGHT):
    """MT spans are weak targets; pair-balanced weight is explicit, not gold."""
    if pair.get("supervision_role") != "MT_weak_TRAIN_only_never_evaluation_gold" or pair.get("split") != "train":
        raise ValueError("silver matrix accepts only approved MT weak TRAIN, not RuFacts or evaluation")
    for row in table["rows"]:
        quality = max((iou(row["start"], row["end"], s["start"], s["end"]) for s in pair["spans"]), default=0.)
        positive = quality >= .5
        matrix["vectors"].append(row["head_vector"])
        matrix["labels"].append(int(positive))
        matrix["quality"].append(quality)
        matrix["weights"].append(source_weight / math.sqrt(max(1, len(table["rows"]))) * (4. if positive else 1.))


def fixed_predictions(pairs, tables, forest, policy):
    predictions = {}
    for p in pairs:
        scored = precision.apply(ensemble.score_table(tables[p["pair_id"]], {"model": forest}, policy["alpha"]),
                                 p["model_output"], p["document_text"])
        scored = multispan.with_units(scored, p["model_output"])
        predictions[p["pair_id"]] = ensemble.decode(scored, policy)
    return predictions


def fnfp_table(pairs, predictions):
    by_gold, by_fp, cases = {}, Counter(), []
    for p in pairs:
        spans = predictions[p["pair_id"]]
        _, used, _ = match_spans(spans, p["spans"])
        for n, truth in enumerate(p["spans"]):
            family = truth.get("type", "unspecified")
            by_gold.setdefault(family, Counter())["tp" if n in used else "fn"] += 1
            if n not in used:
                cases.append({"pair_id": p["pair_id"], "kind": "FN", "gold_type": family,
                              "start": truth["start"], "end": truth["end"]})
        previous = 0
        for n, pred in enumerate(spans):
            matched, _, _ = match_spans(spans[:n + 1], p["spans"])
            if matched == previous:
                by_fp[pred.get("type", "unspecified")] += 1
                cases.append({"pair_id": p["pair_id"], "kind": "FP", "predicted_type": pred.get("type"),
                              "start": pred["start"], "end": pred["end"]})
            previous = matched
    return {"by_gold_type": {k: dict(v) for k, v in sorted(by_gold.items())},
            "FP_by_prediction_type": dict(sorted(by_fp.items())), "cases_coordinates_only": cases}


def registry_inputs(args):
    train, val, data = load_registry(args.registry, with_provenance=True)
    groups, aux = load_auxiliary_registry(args.auxiliary_registry, purpose="isolated_silver_experiment")
    return train, val, data, groups["silver_train.jsonl"], aux


def independent_refit(args, matrix_path, out, data, aux, plan):
    proof = {"matrix_sha256": sha256(matrix_path), "parent_data_sha256": data["training_data_sha256"],
             "auxiliary_manifest_sha256": aux["auxiliary_manifest_sha256"],
             "plan_sha256": sha256(ROOT / PLAN), "parameters": plan["estimator_parameters"]}
    write_json(out / "matrix-proof.json", proof)
    subprocess.run([sys.executable, str(Path(__file__).resolve()), "--registry", str(args.registry),
                    "--auxiliary-registry", str(args.auxiliary_registry), "--repeat-matrix", str(matrix_path.resolve()),
                    "--matrix-proof", str((out / "matrix-proof.json").resolve()), "--out", str((out / "repeat").resolve())], check=True)
    return json.loads((out / "repeat/model.json").read_text())


def parity(estimator, forest, flat, parameters):
    import numpy as np
    x = np.asarray([r["head_vector"] for r in flat], dtype=float)
    expected = estimator.predict_proba(x)[:, 1] if parameters["kind"] == "classifier" else np.clip(estimator.predict(x), 0., 1.)
    observed = np.asarray([ensemble.model_risk(r["head_vector"], {"model": forest}) for r in flat])
    error = float(np.max(np.abs(expected - observed)))
    if error > 1e-10:
        raise ValueError("stdlib exported forest differs from fresh estimator")
    return error


def run(args):
    if (os.environ.get("GITHUB_ACTIONS") != "true" or os.environ.get("GITHUB_EVENT_NAME") != "workflow_dispatch"
            or os.environ.get("GITHUB_RUN_ATTEMPT") != "1" or os.environ.get("SPANVER_ACCEPTANCE")):
        raise ValueError("real silver training requires first-attempt manual CI without held/acceptance context")
    deny_protected_opens()
    plan = check_plan()
    train, val, data, silver, aux = registry_inputs(args)
    out = ROOT / args.out
    out.mkdir(parents=True, exist_ok=True)
    if args.repeat_matrix:
        proof = json.loads(Path(args.matrix_proof).read_text())
        if (proof["matrix_sha256"] != sha256(args.repeat_matrix)
                or proof["parent_data_sha256"] != data["training_data_sha256"]
                or proof["auxiliary_manifest_sha256"] != aux["auxiliary_manifest_sha256"]
                or proof["plan_sha256"] != sha256(ROOT / PLAN)
                or proof["parameters"] != plan["estimator_parameters"]):
            raise ValueError("independent matrix/refit provenance differs from approved source plan")
        _, forest = fit(json.loads(Path(args.repeat_matrix).read_text()), plan["estimator_parameters"])
        write_json(out / "model.json", forest)
        return 0
    import numpy as np
    import scipy, sklearn, torch
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    head = ensemble.load_head(weights=args.weights)
    if head["model_parameters"] != plan["estimator_parameters"] or head["policy"] != plan["policy"]:
        raise ValueError("baseline estimator/policy changed after preregistration")
    tables, source = load_cache(args.feature_cache, data, head["weights_sha256"])
    extra, augmentation = generate(train, limit=AUGMENTATION_UNITS)
    if source["augmentation"] != augmentation or set(tables["train"]) != {p["pair_id"] for p in train + extra} or set(tables["val"]) != {p["pair_id"] for p in val}:
        raise ValueError("same-data control feature-cache membership/augmentation changed")
    base_path = unique(args.feature_cache, "matrix.json")
    if sha256(base_path) != source["feature_matrix_sha256"]:
        raise ValueError("original CI feature matrix differs")
    matrix = json.loads(base_path.read_text())
    base_rows, base_positive, base_weight = len(matrix["labels"]), sum(matrix["labels"]), sum(matrix["weights"])
    estimator, control = fit(matrix, plan["estimator_parameters"])
    if canonical(control) != canonical(head["model"]):
        raise ValueError("same-data fresh estimator does not exactly reproduce checked-in baseline forest")
    repeat = independent_refit(args, base_path, out / "control", data, aux, plan)
    if canonical(repeat) != canonical(control):
        raise ValueError("independent same-data control weights differ")
    flat = [r for p in val for r in tables["val"][p["pair_id"]]["rows"]]
    control_parity = parity(estimator, control, flat, plan["estimator_parameters"])
    write_json(out / "control/model.json", control)
    bundle = model_runtime.load_bundle(args.weights)
    for n, p in enumerate(silver):
        table, _ = fast_features.feature_table(bundle, p["model_output"], p["document_text"])
        append_weak_candidates(matrix, p, table)
        if n % 50 == 0:
            print("approved weak MT features", n, "/", len(silver), flush=True)
    augmented_matrix = out / "silver/matrix.json"
    write_json(augmented_matrix, matrix)
    estimator, candidate = fit(matrix, plan["estimator_parameters"])
    repeat = independent_refit(args, augmented_matrix, out / "silver", data, aux, plan)
    if canonical(repeat) != canonical(candidate):
        raise ValueError("independent silver weights differ")
    silver_parity = parity(estimator, candidate, flat, plan["estimator_parameters"])
    write_json(out / "silver/model.json", candidate)
    policy = copy.deepcopy(head["policy"])
    predictions = {"same_data_fresh_control": fixed_predictions(val, tables["val"], control, policy),
                   "plus_MT_silver_weight_0.20": fixed_predictions(val, tables["val"], candidate, policy),
                   "unchanged_lexical_alpha0_same_fixed_policy": fixed_predictions(val, tables["val"], control, dict(policy, alpha=0.))}
    raw = {name: metrics(val, lambda p, pred=pred: pred[p["pair_id"]]) for name, pred in predictions.items()}
    old, new = raw["same_data_fresh_control"], raw["plus_MT_silver_weight_0.20"]
    recovered, lost = [], []
    for p in val:
        _, before, _ = match_spans(predictions["same_data_fresh_control"][p["pair_id"]], p["spans"])
        _, after, _ = match_spans(predictions["plus_MT_silver_weight_0.20"][p["pair_id"]], p["spans"])
        recovered.extend({"pair_id": p["pair_id"], "gold_index": i} for i in sorted(after - before))
        lost.extend({"pair_id": p["pair_id"], "gold_index": i} for i in sorted(before - after))
    report = {"schema": "isolated-silver-experiment-v6-v1", "provenance": provenance(),
              "scope": "one preregistered fixed operating-point source intervention, not final campaign retraining or a source-fraction search",
              "plan_sha256": sha256(ROOT / PLAN), "parent_data": data, "auxiliary_data": aux,
              "baseline_head_sha256": sha256(ROOT / "spanver/model_head.json"),
              "encoder_sha256": head["weights_sha256"], "five_per_token_channels_preserved": True,
              "feature_names": list(ensemble.FEATURE_NAMES), "policy_unchanged": policy,
              "estimator_parameters": plan["estimator_parameters"], "alpha_threshold_or_decoder_search": False,
              "control_same_data_fresh_fit_exact_to_current_model": True,
              "independent_control_refit_exact": True, "independent_silver_refit_exact": True,
              "independent_refit_process": True, "stdlib_parity_max_abs": {"control": control_parity, "silver": silver_parity},
              "original_feature_matrix_sha256": source["feature_matrix_sha256"],
              "original_feature_source_run": source["provenance"],
              "augmented_feature_matrix_sha256": sha256(augmented_matrix),
              "training": {"approved_parent_pairs": len(train), "unchanged_original_synthetic_pairs": len(extra),
                  "new_silver_pairs": len(silver), "silver_positive_pairs": sum(bool(p["spans"]) for p in silver),
                  "silver_negative_pairs": sum(not p["spans"] for p in silver), "silver_source_weight": SILVER_WEIGHT,
                  "original_candidates": base_rows, "original_positive_candidates": base_positive,
                  "added_candidates": len(matrix["labels"]) - base_rows,
                  "added_positive_candidates": sum(matrix["labels"]) - base_positive,
                  "original_weight_sum": base_weight, "silver_weight_sum": sum(matrix["weights"]) - base_weight,
                  "source_role": "machine-translated weak TRAIN labels, never human Russian/evaluation gold"},
              "val": raw, "FN_FP_tables": {name: fnfp_table(val, pred) for name, pred in predictions.items()},
              "silver_contribution": {"span_F1_delta": new["span_level"]["f1"] - old["span_level"]["f1"],
                  "TP_delta": new["span_level"]["tp"] - old["span_level"]["tp"],
                  "FP_delta": new["span_level"]["fp"] - old["span_level"]["fp"],
                  "FN_delta": new["span_level"]["fn"] - old["span_level"]["fn"],
                  "token_FPR_delta": new["token_level"]["fpr"] - old["token_level"]["fpr"],
                  "gold_recovered": recovered, "gold_lost": lost},
              "historical_native_lexical_best_other_operating_point": {"span_f1": 0.4406779661016949,
                  "tp": 26, "fp": 43, "fn": 23, "run_id": 47484708744,
                  "note": "historical CI native-lexical selection, not the same frozen alpha0 policy; not remeasured or silently substituted as this experiment control"},
              "environment": {"numpy": np.__version__, "scipy": scipy.__version__, "sklearn": sklearn.__version__, "torch": torch.__version__, "python": sys.version},
              "runtime_promoted": False, "final_campaign_retrain_authorized": False,
              "gold_review_completed": False, "gold_review_AB_agreement": None,
              "protected_files_opened": [], "held_inference": False,
              "all_pass": True, "quality_improved": new["span_level"]["f1"] > old["span_level"]["f1"]}
    write_json(out / "auxiliary-experiment.json", report)
    write_json(out / "val-predictions-coordinates.json", predictions)
    print(json.dumps({"val": {k: v["span_level"] for k, v in raw.items()}, "silver_contribution": report["silver_contribution"]}, ensure_ascii=False), flush=True)
    return 0


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--registry", default="out/data")
    p.add_argument("--auxiliary-registry", required=True)
    p.add_argument("--feature-cache", default="out/feature-source")
    p.add_argument("--weights", default="models/rubert-tiny2")
    p.add_argument("--out", default="out/v6-auxiliary-experiment")
    p.add_argument("--repeat-matrix")
    p.add_argument("--matrix-proof")
    return run(p.parse_args(argv))


if __name__ == "__main__":
    raise SystemExit(main())
