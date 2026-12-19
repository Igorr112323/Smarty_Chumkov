"""Metadata-only, pre-execution manual-controller amendment validation.

Neither initial registration is rewritten. Only the source inventory/entry
controller changes after GitHub refused to register new skipped workflows.
No recipe, models, deny flags, corpus access or favorable numerical repeat.
"""
from pathlib import Path
from tools.protocol_common import sha256
from tools.v7_prepare_synthetic import read

AMENDMENT = "data/v7_manual_dispatch_bootstrap_amendment.json"
INITIALS = {
    "pilot002": ("data/v7_engineering_pilot_002_initial_plan.json", "15c0432f15ec8ba7ae275c9075fa2cb65007244990020f04a90fd665b8765120"),
    "windows": ("data/v7_window_mechanics_initial_plan.json", "632da6a1bb1f9fe185d163d464549640133346f72654932b795a87a88a10fdff"),
}
CONTROLLER = ".github/workflows/v7-pilot-log-diagnostic.yml"


def validate(current, slot, *, root):
    root = Path(root)
    if slot not in INITIALS:
        raise ValueError("fixed pre-execution amendment slot required")
    initial_path, expected = INITIALS[slot]
    if sha256(root / initial_path) != expected:
        raise ValueError("original unexecuted initial registration must stay immutable")
    initial = read(root / initial_path)
    if {k: v for k, v in current.items() if k != "files_sha256"} != {k: v for k, v in initial.items() if k != "files_sha256"}:
        raise ValueError("controller amendment cannot change recipe/models/authority or other initial fields")
    amendment = read(root / AMENDMENT)
    if (amendment.get("schema") != "v7-preexecution-manual-controller-amendment-v1"
            or amendment.get("initial_registration_head") != "de058698a53963d2a24bcd380b230ac5f533ae65"
            or amendment.get("controller_workflow") != CONTROLLER
            or amendment.get("scientific_recipe_or_models_changed") is not False
            or amendment.get("task_or_pretrained_work_in_these_registrations_before_amendment") is not False
            or amendment.get("failed_dispatch_created_a_run") is not False
            or amendment.get("favorable_numerical_retry_authorized") is not False):
        raise ValueError("explicit pre-execution controller-only amendment required")
    observed = amendment.get("scope_receipt", {})
    if (observed.get("path") != "data/v7_manual_bootstrap_scope_receipt.json"
            or sha256(root / observed["path"]) != observed.get("sha256")):
        raise ValueError("source-bound zero-run bootstrap observation required")
    receipt = read(root / observed["path"])
    if (receipt.get("source_head_sha") != amendment["initial_registration_head"]
            or receipt.get("complete_exact_head_actions_run_query") != {"total_count": 0, "workflow_runs": []}
            or receipt.get("run_created_by_failed_dispatch") is not False):
        raise ValueError("new registrations must have no execution before controller amendment")
    spec = amendment.get("initial_plans", {}).get(slot, {})
    before, after = initial["files_sha256"], current["files_sha256"]
    changed = {k for k in set(before) | set(after) if before.get(k) != after.get(k)}
    if spec.get("sha256") != expected or changed != set(spec.get("changed_source_inventory", [])):
        raise ValueError("source inventory delta must equal the disclosed pre-execution amendment")
    return amendment
