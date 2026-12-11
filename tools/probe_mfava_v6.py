"""Frozen CI model–human diagnostic, never human–human agreement or held inference."""
import argparse
import json
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from spanver import model_runtime
from spanver.evaluate import metrics
from tools.auxiliary_census_v6 import deny_protected_opens
from tools.auxiliary_experiment_plan_v6 import check_plan
from tools.protocol_common import provenance, sha256, write_json
from tools.training_registry import load_auxiliary_registry


COHORTS = {"mfava_probe.jsonl": "outside_all_gold1200_model_vs_original_human",
           "mfava_paired_human.jsonl": "historically_trained_same_inputs_model_vs_original_human",
           "mfava_paired_our_gold.jsonl": "historically_trained_same_inputs_model_vs_our_approved_C1_gold"}


def comparable_metrics(pairs, predictions, *, source_human):
    if not pairs:
        return {"measured": False, "n_pairs": 0, "raw": None,
                "reason": "no eligible QC/isolation-passed examples; not a measured F1 of zero"}
    raw = metrics(pairs, lambda p: predictions[p["pair_id"]])
    if source_human:
        # Boundary/pair/token counts are exactly the frozen evaluator's output.
        # The six source error types are not the product's seven-type ontology.
        raw["type_accuracy"] = None
        raw["type_correct"] = None
        raw["type_metric_note"] = "not comparable: original MFAVA-six ontology retained, no fitted crosswalk"
    return {"measured": True, "n_pairs": len(pairs), "raw": raw}


def run(args):
    if (os.environ.get("GITHUB_ACTIONS") != "true" or os.environ.get("GITHUB_EVENT_NAME") != "workflow_dispatch"
            or os.environ.get("GITHUB_RUN_ATTEMPT") != "1" or os.environ.get("SPANVER_ACCEPTANCE")):
        raise ValueError("mFAVA corpus inference requires first-attempt manual CI, no held/acceptance context")
    deny_protected_opens()
    plan = check_plan()
    groups, data = load_auxiliary_registry(args.auxiliary_registry, purpose="frozen_mfava_diagnostic")
    lock = data["probe_lock"]
    for name, key in (("spanver/model_head.json", "head_sha256"),
                      ("spanver/evaluate.py", "evaluator_sha256"),
                      ("spanver/protocol_candidates.py", "candidate_universe_sha256"),
                      ("tools/auxiliary_adapters_v6.py", "adapter_sha256")):
        if sha256(ROOT / name) != lock[key]:
            raise ValueError("frozen probe input/model/protocol changed before inference: " + name)
    union = {}
    for pairs in groups.values():
        for p in pairs:
            if p["pair_id"] in union and any(p[k] != union[p["pair_id"]][k] for k in ("document_text", "model_output")):
                raise ValueError("paired human/our-gold diagnostic inputs differ")
            union[p["pair_id"]] = p
    if [p["pair_id"] for p in groups["mfava_probe.jsonl"]] != lock["outside_all_gold1200_pair_ids"]:
        raise ValueError("pre-inference outside-gold probe membership changed")
    paired_ids = lock["paired_historical_training_pair_ids"]
    if any([p["pair_id"] for p in groups[name]] != paired_ids
           for name in ("mfava_paired_human.jsonl", "mfava_paired_our_gold.jsonl")):
        raise ValueError("pre-inference paired human/our-gold membership changed")
    predictor = model_runtime.ensemble_predictor(args.weights, ROOT / "spanver/model_head.json")
    if predictor.head["policy"] != plan["policy"] or predictor.head["model_parameters"] != plan["estimator_parameters"]:
        raise ValueError("frozen probe model/policy differs from preregistration before inference")
    predictions = {}
    for p in union.values():
        predictions[p["pair_id"]] = predictor(p["model_output"], p["document_text"])["spans"]
    report = {"schema": "mfava-human-probe-v6-v1", "provenance": provenance(), "data": data,
              "scope": "unchanged ensemble versus original Russian human boundaries; exposure-qualified diagnostic, NOT independent gold review",
              "cohorts": {label: comparable_metrics(groups[name], predictions, source_human=name != "mfava_paired_our_gold.jsonl")
                          for name, label in COHORTS.items()},
              "probe_frozen_before_inference": True, "head_sha256": sha256(ROOT / "spanver/model_head.json"),
              "encoder_sha256": predictor.head["weights_sha256"], "policy": predictor.head["policy"],
              "independent_probe_pairs": lock["independent_probe_pairs"],
              "independence_limitation": lock["independence_limitation"],
              "original_human_vs_our_gold_scope": "paired historical TRAIN inputs only; outside-all-gold cohort has no existing approved our-gold labels, so no fabricated same-cohort reference",
              "gold_review_AB_agreement": None, "gold_review_completed": False, "gold_changes": None,
              "training_performed": False, "probe_results_used_for_tuning": False,
              "protected_files_opened": [], "protected_overlap_inference": False,
              "runtime_promoted": False, "all_pass": bool(groups["mfava_probe.jsonl"])}
    out = ROOT / args.out
    write_json(out / "mfava-human-probe.json", report)
    write_json(out / "mfava-predictions-coordinates.json", predictions)
    return 0 if report["all_pass"] else 2


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--auxiliary-registry", required=True)
    p.add_argument("--weights", default="models/rubert-tiny2")
    p.add_argument("--out", default="out/v6-auxiliary-experiment")
    return run(p.parse_args(argv))


if __name__ == "__main__":
    raise SystemExit(main())
