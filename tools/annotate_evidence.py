"""Expose small public CI JSON in Check annotations as well as binary artifacts.

This keeps evidence readable through api.github.com where artifact/log redirect
hosts are unavailable. Never accepts JSONL datasets or protected text.
"""
import argparse
import base64
import hashlib
import json
import os
import sys
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tools.protocol_common import provenance

PUBLIC_FILES = {"manifest.json", "qc.json", "protected_fingerprints.json", "semantic.json", "train.json", "val.json", "held.json", "verification.json", "smoke.json", "exe.json", "bench.json", "ci-summary.json", "model-provenance.json"}
CHUNK = 40000
MAX_BYTES = 4_000_000
TITLE = "117812-evidence"


def frames(path, source):
    path = Path(path)
    if path.name not in PUBLIC_FILES:
        raise ValueError("only allowlisted public JSON reports can be published; never datasets")
    raw = path.read_bytes()
    if len(raw) > MAX_BYTES:
        raise ValueError("report too large")
    json.loads(raw)
    encoded = base64.b64encode(zlib.compress(raw, level=9)).decode("ascii")
    count = max(1, (len(encoded) + CHUNK - 1) // CHUNK)
    return [{"name": path.name, "sha256": hashlib.sha256(raw).hexdigest(), "bytes": len(raw), "part": index + 1, "parts": count, "encoding": "zlib-base64", "source": source, "data": encoded[index * CHUNK:(index + 1) * CHUNK]} for index in range(count)]


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--directory", required=True)
    parser.add_argument("--source-run", help="metadata of the original Actions run when republishing its public artifact")
    args = parser.parse_args(argv)
    source = provenance()
    if args.source_run:
        run = json.loads(Path(args.source_run).read_text(encoding="utf-8"))
        source.update(run_id=str(run["id"]), run_url=run["html_url"], sha=run["head_sha"], run_attempt=run["run_attempt"], event=run["event"])
    if not source["run_id"] or not source["sha"]:
        raise SystemExit("annotations require actual Actions run identity")
    for path in sorted(Path(args.directory).rglob("*.json")):
        if path.name not in PUBLIC_FILES:
            continue
        for frame in frames(path, source):
            message = json.dumps(frame, ensure_ascii=True, separators=(",", ":"))
            escaped = message.replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")
            print(f"::notice title={TITLE}::{escaped}", flush=True)


if __name__ == "__main__":
    main()
