"""Read public Check annotations for exactly one commit; no held text/artifact redirects."""
import argparse
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

REPOSITORY = "Igorr112323/Smarty_Chumkov"
COMPONENT_WORKFLOWS = {"clean-training", "model-head", "source-mixture-calibration", "model-delivery-verification"}
WORKFLOWS = {"ci", "semantic", "metrics", "benchmarks", "package", "windows-exe", "acceptance-control", "clean-encoder-training"} | COMPONENT_WORKFLOWS
ARTIFACT_PREFIXES = ("ci-py", "semantic-acceptance-", "development-metrics", "benchmarks", "python-package", "windows-exe", "acceptance-evidence-")


def gh_json(*args):
    return json.loads(subprocess.check_output(["gh", *args], text=True))


def collect(sha, out):
    if len(sha) != 40 or any(char not in "0123456789abcdef" for char in sha):
        raise ValueError("full lowercase commit SHA required")
    runs = gh_json("api", f"repos/{REPOSITORY}/actions/runs?head_sha={sha}&per_page=100")["workflow_runs"]
    selected = {}
    for run in sorted(runs, key=lambda value: value["id"], reverse=True):
        if run["head_sha"] != sha or run["name"] not in WORKFLOWS or run["status"] != "completed":
            continue
        # Data-freeze and normal metrics are separate evidence families. A
        # dispatcher can run head training, share calibration and model delivery
        # at the SAME SHA under the SAME workflow name/event. Keeping only its
        # latest run would silently discard the other components' evidence.
        # Retain those runs; render orders them by numeric run ID so a newer
        # report supersedes an older report of the same kind, not other kinds.
        component_run = run["id"] if run["name"] in COMPONENT_WORKFLOWS and run["event"] == "workflow_dispatch" else None
        key = (run["name"], run["event"], component_run)
        selected.setdefault(key, run)
    for run in selected.values():
        from tools.fetch_ci_evidence import fetch
        fetch(run["id"], out)
    print(f"Collected {len(selected)} completed evidence runs for {sha}")


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--sha", required=True)
    parser.add_argument("--out", default="out/ci-evidence")
    args = parser.parse_args(argv)
    collect(args.sha, args.out)


if __name__ == "__main__":
    main()
