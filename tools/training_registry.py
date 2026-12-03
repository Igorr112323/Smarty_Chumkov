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
