"""The only supported training-data loader; never opens protected datasets."""
import json
from pathlib import Path

from tools.protocol_common import ROOT, sha256


def load_registry(directory=None, *, root=ROOT):
    directory = Path(directory) if directory is not None else root / "out/data"
    lock = root / "data/frozen_manifest.json"
    if not lock.is_file() or not (directory / "manifest.json").is_file():
        raise ValueError("clean registry missing: run python tools/freeze_data.py --fingerprints data/protected_fingerprints.json --out out/data")
    frozen = json.loads(lock.read_text(encoding="utf-8"))
    manifest = json.loads((directory / "manifest.json").read_text(encoding="utf-8"))
    if not frozen.get("all_pass") or not manifest.get("all_pass") or frozen["version"] != manifest["version"]:
        raise ValueError("training registry is not an approved clean freeze")
    groups = {}
    for role in ("train", "val"):
        name = f"{role}.jsonl"
        path = directory / name
        digest = sha256(path)
        if digest != manifest["outputs"][name]["sha256"] or digest != frozen["outputs"][name]["sha256"]:
            raise ValueError(f"training registry SHA mismatch: {name}")
        with path.open(encoding="utf-8") as handle:
            rows = [json.loads(line) for line in handle if line.strip()]
        if not rows or any(row.get("split") != role for row in rows):
            raise ValueError(f"unexpected role in frozen {name}")
        groups[role] = rows
    return groups["train"], groups["val"]
