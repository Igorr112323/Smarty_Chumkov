"""Download only public evidence for exactly one commit; never download held text."""
import argparse
import json
import subprocess
from pathlib import Path

REPOSITORY = "Igorr112323/Smarty_Chumkov"
WORKFLOWS = {"ci", "semantic", "metrics", "benchmarks", "package", "windows-exe", "acceptance-control"}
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
        directory = Path(out) / str(run["id"])
        directory.mkdir(parents=True, exist_ok=True)
        artifacts = gh_json("api", f"repos/{REPOSITORY}/actions/runs/{run['id']}/artifacts?per_page=100")["artifacts"]
        for artifact in artifacts:
            if artifact["expired"] or not artifact["name"].startswith(ARTIFACT_PREFIXES):
                continue
            target = directory / artifact["name"]
            target.mkdir(parents=True, exist_ok=True)
            subprocess.run(["gh", "run", "download", str(run["id"]), "--repo", REPOSITORY, "--name", artifact["name"], "--dir", str(target)], check=True)
        evidence = {"head_sha": run["head_sha"], "run_url": run["html_url"], "run_id": run["id"], "run_attempt": run["run_attempt"], "workflow": run["name"], "event": run["event"], "conclusion": run["conclusion"]}
        (directory / "_run.json").write_text(json.dumps(evidence, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Collected {len(selected)} completed evidence runs for {sha}")


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--sha", required=True)
    parser.add_argument("--out", default="out/ci-evidence")
    args = parser.parse_args(argv)
    collect(args.sha, args.out)


if __name__ == "__main__":
    main()
