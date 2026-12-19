"""Shared pre-inference/refit preregistration check; no corpus or model opens."""
import json
from pathlib import Path

from tools.protocol_common import ROOT, sha256

PLAN = "data/auxiliary_experiment_v6_plan.json"
SILVER_WEIGHT = .20


def check_plan(*, root=ROOT):
    root = Path(root)
    receipt = root / "data/auxiliary_experiment_v6_receipt.json"
    if receipt.exists() or receipt.is_symlink():
        raise ValueError(
            "this frozen V6 probe/silver cell already completed in CI47504236560; "
            "recover its reports, do not repeat or tune it. "
            "A different study requires a new preregistration"
        )
    plan = json.loads((root / PLAN).read_text())
    if (plan.get("schema") != "v6-parallel-auxiliary-experiment-plan-v1"
            or plan.get("silver_weight") != SILVER_WEIGHT
            or plan.get("threshold_or_alpha_search") is not False
            or plan.get("probe_once_only") is not True
            or any(plan.get(k) is not False for k in (
                "final_campaign_training_authorized", "held_access_authorized", "default_promotion_authorized"))):
        raise ValueError("experiment preregistration differs from research-only fixed-weight no-search implementation")
    for name, digest in plan["files_sha256"].items():
        if sha256(root / name) != digest:
            raise ValueError("frozen experiment source changed: " + name)
    return plan
