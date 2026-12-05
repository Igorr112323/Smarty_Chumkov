"""Supported training-data loader: SHA-pinned train/val only, never protected text."""
import json
from pathlib import Path

from tools.protocol_common import ROOT, sha256

MISSING = "clean registry missing: run python tools/freeze_data.py --fingerprints data/protected_fingerprints.json --out out/data"
RUN_PREFIX = "https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/"


def _regular_file(path):
    # Reject aliases BEFORE hashing: even the SHA pass is a protected read.
    path = Path(path)
    if path.is_symlink() or any(parent.is_symlink() for parent in path.parents) or not path.is_file():
        raise ValueError(f"registry requires a regular non-symlink file and parents: {path.name}")
    if path.stat().st_nlink != 1:
        raise ValueError(f"registry requires a non-hardlinked file: {path.name}")
    return path


def _unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON metadata key")
        result[key] = value
    return result


def _invalid_constant(_value):
    raise ValueError("nonfinite JSON metadata value")


def _object(path):
    value = json.loads(_regular_file(path).read_text(encoding="utf-8"),
                       object_pairs_hook=_unique_object, parse_constant=_invalid_constant)
    if not isinstance(value, dict):
        raise ValueError(f"invalid registry metadata: {Path(path).name}")
    return value


def load_approved_freeze(*, root=ROOT):
    """Validate public approval/manifest without opening any training/held text."""
    root = Path(root).resolve()
    lock, approval_path = root / "data/frozen_manifest.json", root / "data/freeze_evidence.json"
    if not lock.is_file() or not approval_path.is_file():
        raise ValueError(MISSING)
    approval = _object(approval_path)
    frozen_sha = sha256(_regular_file(lock))
    pins, run_url = approval.get("files_sha256"), approval.get("run_url", "")
    if (approval.get("conclusion") != "success" or approval.get("event") not in {"workflow_dispatch", "schedule"}
            or not isinstance(run_url, str) or not run_url.startswith(RUN_PREFIX) or not run_url[len(RUN_PREFIX):].isdigit()
            or not isinstance(pins, dict) or pins.get("frozen_manifest.json") != frozen_sha):
        raise ValueError("training registry freeze is not pinned by successful CI approval")
    frozen = _object(lock)
    if frozen.get("all_pass") is not True or not isinstance(frozen.get("version"), str) or not frozen["version"]:
        raise ValueError("training registry is not an approved clean freeze")
    return frozen, {"data_version": frozen["version"], "approved_data_manifest_sha256": frozen_sha,
                    "data_freeze_run_url": run_url}


def load_registry(directory=None, *, root=ROOT, with_provenance=False):
    """Return (train, val), optionally followed by verified public data provenance.

    The committed approval pins the freeze manifest; the freeze and local
    manifest must both pin the exact train/val bytes. An arbitrary --registry
    path is not permission to train on arbitrary JSONL or legacy combined data.
    """
    root = Path(root).resolve()
    directory = Path(directory) if directory is not None else root / "out/data"
    if not (directory / "manifest.json").is_file():
        raise ValueError(MISSING)
    frozen, approval = load_approved_freeze(root=root)
    manifest = _object(directory / "manifest.json")
    if manifest.get("all_pass") is not True or frozen["version"] != manifest.get("version"):
        raise ValueError("training registry is not an approved clean freeze")
    groups, data_shas = {}, {}
    for role in ("train", "val"):
        name = f"{role}.jsonl"
        path = _regular_file(directory / name)
        digest = sha256(path)
        try:
            matches = digest == manifest["outputs"][name]["sha256"] == frozen["outputs"][name]["sha256"]
        except (KeyError, TypeError):
            matches = False
        if not matches:
            raise ValueError(f"training registry SHA mismatch: {name}")
        with path.open(encoding="utf-8") as handle:
            rows = [json.loads(line) for line in handle if line.strip()]
        if not rows or any(not isinstance(row, dict) or row.get("split") != role for row in rows):
            raise ValueError(f"unexpected role in frozen {name}")
        groups[role], data_shas[name] = rows, digest
    result = (groups["train"], groups["val"])
    if with_provenance:
        metadata = {**approval, "training_data_sha256": data_shas,
                    "registry_manifest_sha256": sha256(directory / "manifest.json"),
                    "training_split": "train", "selection_split": "val", "protected_data_used_for_selection": False}
        return (*result, metadata)
    return result


AUXILIARY_PURPOSES = {
    "isolated_silver_experiment": ("silver_train.jsonl",),
    "frozen_mfava_diagnostic": ("mfava_probe.jsonl", "mfava_paired_human.jsonl", "mfava_paired_our_gold.jsonl"),
}


def load_auxiliary_registry(directory, *, purpose, root=ROOT):
    """Load only a separately CI-pinned research sidecar, never arbitrary extras.

    Does not change ``load_registry`` or the approved parent data. This cannot
    authorize final campaign training, RuFacts boundary targets or evaluation
    on MT gold. Admission is fixed by a committed CI receipt, not by a local
    manifest/path, and requires coordinate/duplicate QC plus zero opaque
    VAL/historical-held overlap for every output.
    """
    if purpose not in AUXILIARY_PURPOSES:
        raise ValueError("auxiliary registry purpose is research-only; final campaign retrain is not authorized")
    from tools.span_coordinates import INCLUSIVE, inspect_pairs
    root, directory = Path(root).resolve(), Path(directory)
    approval_path = root / "data/auxiliary_registry_v6_approval.json"
    if not approval_path.is_file():
        raise ValueError("auxiliary registry lacks a separate committed successful-CI approval")
    approved = _object(approval_path)
    run_url = approved.get("run_url", "")
    if (approved.get("schema") != "v6-auxiliary-research-approval-v1"
            or approved.get("conclusion") != "success" or approved.get("event") != "workflow_dispatch"
            or not isinstance(run_url, str) or not run_url.startswith(RUN_PREFIX)
            or not run_url[len(RUN_PREFIX):].isdigit()
            or str(approved.get("run_id")) != run_url[len(RUN_PREFIX):]
            or approved.get("final_campaign_training_authorized") is not False
            or purpose not in approved.get("approved_for", [])):
        raise ValueError("auxiliary registry successful-CI research approval required")
    frozen, parent = load_approved_freeze(root=root)
    path = _regular_file(directory / "auxiliary-manifest.json")
    if sha256(path) != approved.get("manifest_sha256"):
        raise ValueError("auxiliary manifest SHA differs from committed CI approval")
    manifest = _object(path)
    expected_parent_shas = {role: frozen["outputs"][role]["sha256"] for role in ("train.jsonl", "val.jsonl")}
    if (manifest.get("schema") != "v6-auxiliary-research-registry-v1"
            or manifest.get("version") != approved.get("version") or manifest.get("all_pass") is not True
            or manifest.get("parent_approved_manifest_sha256") != parent["approved_data_manifest_sha256"]
            or manifest.get("parent_training_data_sha256") != expected_parent_shas
            or manifest.get("coordinate_convention") != INCLUSIVE
            or manifest.get("purpose") != "authorized_parallel_A-E_research_only_not_final_campaign_retrain"
            or manifest.get("final_campaign_training_authorized") is not False
            or manifest.get("supervision_role") != "MT_weak_TRAIN_only_never_evaluation_gold"):
        raise ValueError("auxiliary manifest role/coordinates/parent or final-training scope invalid")
    for filename, field in (("auxiliary-qc.json", "qc_sha256"), ("auxiliary-quarantine.json", "quarantine_sha256")):
        report = _regular_file(directory.parent / filename)
        if sha256(report) != manifest.get(field) or sha256(report) != approved.get(field):
            raise ValueError("auxiliary QC/quarantine SHA differs from approved receipt")
    qc = _object(directory.parent / "auxiliary-qc.json")
    if qc.get("all_proposed_outputs_QC_isolated") is not True or qc.get("all_pass") is not True:
        raise ValueError("auxiliary output QC/isolation has not passed")
    lock_path = _regular_file(directory / "probe-lock.json")
    if sha256(lock_path) != manifest.get("probe_lock_sha256") or sha256(lock_path) != approved.get("probe_lock_sha256"):
        raise ValueError("auxiliary probe lock SHA differs from committed pre-inference membership")
    lock = _object(lock_path)
    if lock.get("created_before_any_probe_inference") is not True:
        raise ValueError("a frozen pre-inference auxiliary probe lock is required")
    groups, output_shas = {}, {}
    for name in AUXILIARY_PURPOSES[purpose]:
        path = _regular_file(directory / name)
        digest = sha256(path)
        entry = manifest.get("outputs", {}).get(name, {})
        if digest != entry.get("sha256") or digest != approved.get("outputs_sha256", {}).get(name):
            raise ValueError("auxiliary dataset SHA differs from committed CI approval: " + name)
        checks = qc.get("output_checks", {}).get(name, {})
        if (entry.get("coordinate_convention") != INCLUSIVE or checks.get("prohibited_overlap_pairs") != 0
                or checks.get("qc", {}).get("deduplicated_admission_ok") is not True):
            raise ValueError("auxiliary output needs explicit coordinates, QC and zero prohibited overlap")
        with path.open(encoding="utf-8") as handle:
            rows = [json.loads(line, object_pairs_hook=_unique_object, parse_constant=_invalid_constant)
                    for line in handle if line.strip()]
        if any(not isinstance(row, dict) or row.get("split") != "train" for row in rows):
            raise ValueError("auxiliary output role must be TRAIN/diagnostic only, never VAL or held")
        if len(rows) != entry.get("pairs") or path.stat().st_size != entry.get("bytes"):
            raise ValueError("auxiliary output counts/bytes differ from frozen manifest")
        if not inspect_pairs(rows, source_convention=INCLUSIVE)["deduplicated_admission_ok"]:
            raise ValueError("auxiliary rows failed independent coordinate/text/duplicate recheck")
        if purpose == "isolated_silver_experiment":
            if not rows or any(row.get("source_path") not in {
                    "Dataset/RAGTruth_ru/ragtruth_ru.jsonl", "Dataset/RAGTruth_ru/ragtruth_ru_negative.jsonl"}
                    or row.get("supervision_role") != "MT_weak_TRAIN_only_never_evaluation_gold"
                    or "weak_fact_units" in row for row in rows):
                raise ValueError("only approved MT TRAIN silver is allowed; RuFacts is not boundary gold")
        groups[name], output_shas[name] = rows, digest
    return groups, {**parent, "auxiliary_version": manifest["version"],
                    "auxiliary_manifest_sha256": sha256(directory / "auxiliary-manifest.json"),
                    "auxiliary_approval_sha256": sha256(approval_path), "auxiliary_data_sha256": output_shas,
                    "auxiliary_source_run_url": run_url, "purpose": purpose,
                    "final_campaign_training_authorized": False, "probe_lock": lock}
