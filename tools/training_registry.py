"""Supported training-data loader: SHA-pinned train/val only, never protected text."""
import json
from pathlib import Path

from tools.protocol_common import ROOT, sha256


def _regular_file(path):
    # Reject an alias before hashing it: a held file renamed through a symlink
    # must not be opened merely to discover that its SHA is wrong.
    if path.is_symlink() or not path.is_file():
        raise ValueError(f"registry requires a regular non-symlink file: {path.name}")
    return path


def _object(path):
    value = json.loads(_regular_file(path).read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"invalid registry metadata: {path.name}")
    return value


def load_registry(directory=None, *, root=ROOT, with_provenance=False):
    """Return (train, val), optionally followed by verified public data provenance.

    The committed approval pins the freeze manifest; the freeze and local
    manifest must both pin the exact train/val bytes. An arbitrary --registry
    path is not permission to train on arbitrary JSONL or legacy combined data.
    """
    root = Path(root).resolve()
    directory = Path(directory) if directory is not None else root / "out/data"
    lock = root / "data/frozen_manifest.json"
    approval_path = root / "data/freeze_evidence.json"
    if not lock.is_file() or not approval_path.is_file() or not (directory / "manifest.json").is_file():
        raise ValueError("clean registry missing: run python tools/freeze_data.py --fingerprints data/protected_fingerprints.json --out out/data")
    if directory.is_symlink():
        raise ValueError("registry directory must not be a symlink")
    approval = _object(approval_path)
    frozen_sha = sha256(_regular_file(lock))
    pins = approval.get("files_sha256")
    run_url = approval.get("run_url", "")
    prefix = "https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/"
    if (approval.get("conclusion") != "success" or approval.get("event") not in {"workflow_dispatch", "schedule"}
            or not isinstance(run_url, str) or not run_url.startswith(prefix) or not run_url[len(prefix):].isdigit()
            or not isinstance(pins, dict) or pins.get("frozen_manifest.json") != frozen_sha):
        raise ValueError("training registry freeze is not pinned by successful CI approval")
    frozen = _object(lock)
    manifest = _object(directory / "manifest.json")
    if (frozen.get("all_pass") is not True or manifest.get("all_pass") is not True
            or not frozen.get("version") or frozen["version"] != manifest.get("version")):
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
        if not rows or any(row.get("split") != role for row in rows):
            raise ValueError(f"unexpected role in frozen {name}")
        groups[role], data_shas[name] = rows, digest
    result = (groups["train"], groups["val"])
    if with_provenance:
        metadata = {
            "data_version": frozen["version"],
            "training_data_sha256": data_shas,
            "approved_data_manifest_sha256": frozen_sha,
            "registry_manifest_sha256": sha256(directory / "manifest.json"),
            "data_freeze_run_url": approval.get("run_url"),
            "training_split": "train",
            "selection_split": "val",
            "protected_data_used_for_selection": False,
        }
        return (*result, metadata)
    return result
