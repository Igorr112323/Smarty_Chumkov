"""Read public Check annotations for exactly one commit; no held text/artifact redirects."""
import argparse
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

REPOSITORY = "Igorr112323/Smarty_Chumkov"
WORKFLOWS = {"ci", "semantic", "metrics", "benchmarks", "package", "windows-exe", "acceptance-control", "clean-training", "clean-encoder-training"}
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
        # Data-freeze and normal metrics are separate evidence families.
        key = (run["name"], run["event"])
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
