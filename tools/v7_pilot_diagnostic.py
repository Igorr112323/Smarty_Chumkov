"""Transport existing corpus-free pilot job diagnostics; NEVER rerun its work.

The source run and two job IDs are fixed. No artifact, corpus, pretrained
snapshot or model is downloaded/executed. A diagnostic transport success is
not a successful pilot or a throughput/quality measurement.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tools.protocol_common import provenance, write_json
from tools.stage1_evidence import publish

REPOSITORY = "Igorr112323/Smarty_Chumkov"
BRANCH = "arena/a09b0669-smarty-chumkov"
WORKFLOW = ".github/workflows/v7-pilot-log-diagnostic.yml"
SOURCE_RUN = 47680642922
SOURCE_HEAD = "ce69315ab987fa7cb7e35670c771b288037c40e1"
JOBS = {"small": 146181078156, "base": 146181078176}


def gh(path):
    return json.loads(subprocess.check_output(["gh", "api", f"repos/{REPOSITORY}/" + path]))


def diagnostic_segment(raw):
    text = raw.decode("utf-8", errors="strict")
    text = re.sub(r"\x1b\[[0-9;]*m", "", text)
    lines = text.splitlines()
    start = next((i for i, line in enumerate(lines) if "##[group]Run python tools/v7_engineering_pilot.py --stage pilot --slot " in line), None)
    if start is None:
        raise ValueError("original failed pilot step log boundary missing")
    end = next((i + 1 for i in range(start + 1, len(lines)) if "##[error]Process completed with exit code 1." in lines[i]), None)
    if end is None or end - start > 160:
        raise ValueError("complete bounded original failure segment required")
    segment = "\n".join(lines[start:end])
    if len(segment.encode("utf-8")) > 24000 or "Traceback (most recent call last):" not in segment:
        raise ValueError("bounded existing Python exception required; no general log publication")
    return segment


def collect(*, api=gh, logs=None, output="out/v7-pilot-diagnostic"):
    if (os.environ.get("GITHUB_ACTIONS") != "true" or os.environ.get("GITHUB_REPOSITORY") != REPOSITORY
            or os.environ.get("GITHUB_REF") != "refs/heads/" + BRANCH
            or os.environ.get("GITHUB_EVENT_NAME") != "push" or os.environ.get("GITHUB_RUN_ATTEMPT") != "1"
            or os.environ.get("SPANVER_SOURCE_SHA") != os.environ.get("GITHUB_SHA") or not os.environ.get("GITHUB_SHA")
            or os.environ.get("SPANVER_ACCEPTANCE")):
        raise ValueError("scoped first-attempt CI log-transport only")
    current = api("actions/runs/" + os.environ["GITHUB_RUN_ID"])
    source = api(f"actions/runs/{SOURCE_RUN}")
    if (current["path"] != WORKFLOW or current["head_sha"] != os.environ["GITHUB_SHA"]
            or source["path"] != ".github/workflows/v7-engineering-pilot.yml"
            or source["head_sha"] != SOURCE_HEAD or source["run_attempt"] != 1
            or source["event"] != "workflow_dispatch" or source["status"] != "completed"
            or source["conclusion"] != "failure"):
        raise ValueError("one fixed already-failed corpus-free pilot source required")
    folder = Path(output)
    if folder.is_symlink() or any(parent.is_symlink() for parent in folder.parents):
        raise ValueError("regular diagnostic destination required")
    folder.mkdir(parents=True, exist_ok=False)
    details = {}
    for slot, ident in JOBS.items():
        job = api(f"actions/jobs/{ident}")
        if (job["run_id"] != SOURCE_RUN or job["head_sha"] != SOURCE_HEAD or job["name"] != f"model ({slot})"
                or job["status"] != "completed" or job["conclusion"] != "failure"):
            raise ValueError("fixed failed pilot job identity differs")
        failed = [s for s in job["steps"] if s["conclusion"] == "failure"]
        if len(failed) != 1 or failed[0]["number"] != 6:
            raise ValueError("expected sole failed engineering step differs")
        raw = (logs(ident) if logs else subprocess.check_output(["gh", "api", f"repos/{REPOSITORY}/actions/jobs/{ident}/logs"]))
        (folder / (slot + "-source-job-log.txt")).write_bytes(raw)
        segment = diagnostic_segment(raw)
        details[slot] = {"source_job_id": ident, "source_job_conclusion": "failure",
                         "complete_job_log_sha256": hashlib.sha256(raw).hexdigest(), "complete_job_log_bytes": len(raw),
                         "original_failed_step_diagnostic": segment}
    report = {"schema": "v7-engineering-pilot-existing-log-diagnostic-v1", "provenance": provenance(),
              "source_run_id": SOURCE_RUN, "source_head_sha": SOURCE_HEAD, "details": details,
              "corpora_or_pretrained_models_opened": False, "tests_or_models_rerun": False,
              "task_or_speed_acceptance_claimed": False, "source_pilot_success": False,
              "all_pass": True, "PASS_means": "bounded existing-failure transport, not pilot success"}
    write_json(folder / "diagnostic.json", report)
    publish(report)
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    collect()
