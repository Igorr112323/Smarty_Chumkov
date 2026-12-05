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
import subprocess
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tools.protocol_common import provenance

PUBLIC_FILES = {"v6-contract40-fixtures.json", "v6-contract40-inputs.json", "v6-contract40-selection.json", "v6-contract40-confirmation.json", "v6-contract40-historical.json", "v6-contract40-failure.json", "v6-oof-inputs.json", "v6-oof-selection.json", "v6-oof-confirmation.json", "v6-oof-failure.json", "v6-human-proposal.json", "v6-next-noise.json", "v6-next-prepare.json", "v6-next-experiment.json", "v6-next-failure.json", "v6-front-study.json", "v6-front-mining.json", "v6-front-freeze.json", "v6-front-failure.json", "v6-front-coordinates.json", "v6-front-registry-receipt.json", "v6-front-correction-log.json", "auxiliary-coordinate-signatures.json", "auxiliary-registry-receipt.json", "auxiliary-quarantine.json", "auxiliary-census.json", "auxiliary-mapping.json", "auxiliary-qc.json", "auxiliary-experiment.json", "mfava-human-probe.json", "translation-audit-v6.json", "v6-gold-review.json", "session-v5-control.json", "runtime-repair.json", "selective-recall.json", "selective-candidate.json", "paired-training.json", "paired-fit.json", "head-reassessment.json", "head-reassessment-summary.json", "fnfp-campaign.json", "augmentation-training.json", "compiled-runtime.json", "encoder-passport.json", "runtime-profile.json", "encoder-provision.json", "encoder-comparison.json", "multierror-diagnosis.json", "multierror-selection.json", "feature-equivalence.json", "contract-share-verification.json", "adapter-training.json", "adapter-evaluation.json", "adapter-candidate.json", "adapter-runner.json", "adapter-eval-runner.json", "decoder-selection.json", "decoder-candidate.json", "decoder-runner.json", "training-source-audit.json", "feature-semantics.json", "share-runner.json", "windows-release.json", "windows-passport.json", "model-delivery.json", "model-head-training.json", "model-head-candidate.json", "model-eval-report.json", "recall-analysis.json", "share-calibration.json", "manifest.json", "qc.json", "protected_fingerprints.json", "semantic.json", "train.json", "val.json", "held.json", "verification.json", "smoke.json", "exe.json", "bench.json", "ci-summary.json", "model-provenance.json", "access-audit.json", "training-verification.json", "encoder-training-verification.json", "runtime-component-verification.json", "package-inventory.json", "detector-diagnostic.json", "threshold-selection.json", "boundary-selection.json", "detector-training.json", "semantic-dev.json", "precision-selection.json", "span-calibration.json", "type-threshold-selection.json"}
CHUNK = 2800
MAX_BYTES = 4_000_000
TITLE = "117812-evidence"


def frames(path, source, *, compact=False, chunk=CHUNK):
    path = Path(path)
    if path.name not in PUBLIC_FILES:
        raise ValueError("only allowlisted public JSON reports can be published; never datasets")
    raw = path.read_bytes()
    if len(raw) > MAX_BYTES:
        raise ValueError("report too large")
    parsed = json.loads(raw)
    if compact and path.name != "protected_fingerprints.json":
        removed = {}
        for field in ("source_sha256", "builder_source_sha256"):
            if field in parsed and isinstance(parsed[field], dict):
                removed[field] = parsed.pop(field)
        if removed:
            parsed["original_report_sha256"] = hashlib.sha256(raw).hexdigest()
            parsed["source_manifests_sha256"] = hashlib.sha256(json.dumps(removed, sort_keys=True).encode()).hexdigest()
            parsed["evidence_note"] = "Compact Check copy; full SHA manifests are in the CI artifact."
            raw = (json.dumps(parsed, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    encoded = base64.b64encode(zlib.compress(raw, level=9)).decode("ascii")
    count = max(1, (len(encoded) + chunk - 1) // chunk)
    return [{"name": path.name, "sha256": hashlib.sha256(raw).hexdigest(), "bytes": len(raw), "part": index + 1, "parts": count, "encoding": "zlib-base64", "source": source, "data": encoded[index * chunk:(index + 1) * chunk]} for index in range(count)]


def publish_comment(issue, frame):
    repository = os.environ.get("GITHUB_REPOSITORY", "")
    if repository != "Igorr112323/Smarty_Chumkov":
        raise ValueError("evidence comments are scoped to the project repository")
    body = "<!--117812-evidence-->\n<details><summary>CI evidence: " + frame["name"] + f" · part {frame['part']}/{frame['parts']} · run {frame['source']['run_id']}</summary>\n\n" + frame["source"]["run_url"] + "\n\n```json\n" + json.dumps(frame, separators=(",", ":")) + "\n```\n</details>"
    payload = json.dumps({"body": body})
    subprocess.run(["gh", "api", "--method", "POST", f"repos/{repository}/issues/{issue}/comments", "--input", "-", "--silent"], input=payload, text=True, check=True)


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--directory", required=True)
    parser.add_argument("--source-run", help="metadata of the original Actions run when republishing its public artifact")
    parser.add_argument("--publish-issue", type=int, help="manual acceptance only: public full JSON beyond Check message limits")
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
        # Native Check messages truncate at 4 KiB; source SHA maps are large.
        # Full fingerprints are published only by explicit manual acceptance.
        if args.publish_issue:
            for frame in frames(path, source, chunk=48000):
                frame["emitter_run_id"] = os.environ["GITHUB_RUN_ID"]
                publish_comment(args.publish_issue, frame)
        compact_frames = frames(path, source, compact=True)
        if path.name == "protected_fingerprints.json" or len(compact_frames) > 5:
            print(f"Full public {path.name} is in CI artifacts" + (" and issue evidence comments" if args.publish_issue else ""), flush=True)
            continue
        for frame in compact_frames:
            message = json.dumps(frame, ensure_ascii=True, separators=(",", ":"))
            escaped = message.replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")
            if len(escaped) > 3900:
                raise ValueError("Check evidence frame exceeds message limit")
            print(f"::notice title={TITLE}::{escaped}", flush=True)


if __name__ == "__main__":
    main()
