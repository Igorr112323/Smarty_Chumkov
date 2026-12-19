# SPDX-License-Identifier: MIT
"""Read ONLY two pinned failed CI tracebacks; never retry/infer/fit/corpus IO.

Raw traces remain native CI artifacts. Public output contains only exact
repository raise-constants and repository stack coordinates, never arbitrary
exception messages, source-data snippets, credentials or raw traceback text.
"""
import ast
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
import zipfile

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tools.auto_v6_evidence import gh, no_plaintext, regular
from tools.protocol_common import provenance, sha256, write_json, _append_access_record

PLAN = "data/v7_wave6_readonly_trace_plan.json"
OUT = ROOT / "out/v7-wave6-readonly-trace"
REPO = "Igorr112323/Smarty_Chumkov"
SOURCES = ("tools/v7_wave6_common.py", "tools/v7_wave6_self.py", "tools/v7_next_common_wave.py",
           "tools/v7_common_artifacts.py", "tools/v7_legal_transport.py", "tools/v7_legal_prepare.py",
           "tools/v7_learning.py", "tools/v7_wave5.py", "tools/v7_engineering_pilot.py",
           "spanver/v7_self_training.py", "spanver/v7_windows.py", "spanver/v7_token_labels.py",
           "spanver/v7_inputs.py", "spanver/v7_legal_source_policy.py")


def safe_trace(raw, *, source_root=ROOT):
    if type(raw) is not bytes or not 0 < len(raw) <= 262144:
        raise ValueError("bounded exact original traceback bytes required")
    text = raw.decode("utf-8"); messages = set()
    for name in SOURCES:
        for node in ast.walk(ast.parse((Path(source_root) / name).read_text())):
            if isinstance(node, ast.Raise) and isinstance(node.exc, ast.Call):
                messages.update(arg.value for arg in node.exc.args if isinstance(arg, ast.Constant) and isinstance(arg.value, str))
    kind, _, message = text.rstrip().splitlines()[-1].partition(": ")
    frames = []
    for path, line, function in re.findall(r'^\s+File "([^"\n]+)", line (\d+), in ([A-Za-z_][A-Za-z_0-9]*|<module>)\s*$', text, re.M):
        for name in SOURCES:
            if path == name or path.endswith("/Smarty_Chumkov/" + name):
                frames.append({"repository_path": name, "line": int(line), "function": function})
                break
    return {"traceback_sha256": hashlib.sha256(raw).hexdigest(),
            "exception_type": kind if re.fullmatch(r"[A-Za-z_][A-Za-z_0-9]*", kind) else "unknown",
            "known_constant_error_message": message if message in messages else None,
            "repository_frames": frames, "unknown_error_message_published": False,
            "raw_traceback_published": False}


def read_members(archive):
    """Only the context/trace members, no journal/corpus deserialization."""
    result = {}; total = 0; seen = set()
    with zipfile.ZipFile(archive) as packet:
        for info in packet.infolist():
            parts = info.filename.split("/")
            mode = info.external_attr >> 16
            if (info.filename in seen or info.filename.startswith("/") or ".." in parts or "\\" in info.filename
                    or info.flag_bits & 1 or stat.S_IFMT(mode) not in (0, stat.S_IFREG, stat.S_IFDIR)
                    or info.file_size > 1048576 or len(seen) >= 32):
                raise ValueError("bounded unique regular diagnostic archive members required")
            seen.add(info.filename); total += info.file_size
            if total > 4 * 1048576: raise ValueError("diagnostic extraction budget exceeded")
            if info.is_dir(): continue
            if info.filename in ("traceback.txt", "local-failure/traceback.txt", "context.json", "local-failure/context.json"):
                key = parts[-1]
                if key in result: raise ValueError("unambiguous exact failed context/trace required")
                result[key] = packet.read(info)
    if set(result) != {"traceback.txt", "context.json"}:
        raise ValueError("both saved original failed context and traceback are required")
    return result


def guard(plan, *, api=gh):
    if (os.environ.get("GITHUB_ACTIONS") != "true" or os.environ.get("GITHUB_EVENT_NAME") != "push"
            or os.environ.get("GITHUB_RUN_ATTEMPT") != "1" or os.environ.get("GITHUB_REPOSITORY") != REPO
            or os.environ.get("GITHUB_REF") != "refs/heads/" + plan["source_branch"]
            or os.environ.get("SPANVER_SOURCE_SHA") != os.environ.get("GITHUB_SHA")
            or not re.fullmatch(r"[0-9a-f]{40}", os.environ.get("GITHUB_SHA", ""))):
        raise ValueError("first-attempt exact-branch read-only diagnostic CI required")
    current = api("actions/runs/" + os.environ["GITHUB_RUN_ID"])
    if (current["head_sha"] != os.environ["GITHUB_SHA"] or current["path"] != plan["workflow"]
            or current["display_title"] != plan["display_title"] or current["head_branch"] != plan["source_branch"]):
        raise ValueError("exact registered read-only trace workflow required")
    if sha256(ROOT / plan["parent_plan_path"]) != plan["parent_plan_sha256"]:
        raise ValueError("running parent registration may not change")
    parent = api("actions/runs/" + str(plan["parent_run_id"]))
    if (parent["head_sha"] != plan["parent_head_sha"] or parent["run_attempt"] != 1
            or parent["head_branch"] != plan["source_branch"]):
        raise ValueError("exact original scientific parent required, terminal status not required")
    for name, expected in json.loads((ROOT / plan["parent_plan_path"]).read_text())["files_sha256"].items():
        if sha256(ROOT / name) != expected: raise ValueError("parent scientific snapshot byte changed")


def inspect_target(plan, target, directory, *, api=gh):
    job = api("actions/jobs/" + str(target["job_id"]))
    if job["run_id"] != plan["parent_run_id"] or job["status"] != "completed" or job["conclusion"] != "failure":
        raise ValueError("only the exact already failed job may be inspected")
    spec = target["artifact"]; actual = api("actions/artifacts/" + str(spec["id"]))
    if actual.get("expired") is not False or any(actual.get(k) != spec[k] for k in ("id", "name", "digest", "size_in_bytes", "workflow_run")):
        raise ValueError("pinned failed artifact ID/source/size/digest required")
    directory = Path(directory); directory.mkdir(parents=True, exist_ok=False)
    archive = directory / "source.zip"
    _append_access_record(OUT / "access.jsonl", {"phase": "before_exact_existing_trace_download", "artifact_id": spec["id"],
        "provenance": provenance(), "corpus_or_model_IO": False, "VAL_or_held_opened": False})
    with archive.open("xb") as handle:
        subprocess.run(["gh", "api", f"repos/{REPO}/actions/artifacts/{spec['id']}/zip"], stdout=handle, check=True, timeout=180)
    if archive.stat().st_size != spec["size_in_bytes"] or "sha256:" + sha256(archive) != spec["digest"]:
        raise ValueError("exact failed ZIP digest required before member parse")
    members = read_members(archive); context = json.loads(members["context.json"])
    prov = context["provenance"]
    if (context["stage"] != target["stage"] or context["all_pass"] is not False
            or str(prov["run_id"]) != str(plan["parent_run_id"]) or prov["sha"] != plan["parent_head_sha"]
            or str(prov["run_attempt"]) != "1" or context["traceback_sha256"] != target["traceback_sha256"]
            or hashlib.sha256(members["traceback.txt"]).hexdigest() != target["traceback_sha256"]):
        raise ValueError("authenticated failure context and exact traceback hash required")
    (directory / "traceback.txt").write_bytes(members["traceback.txt"])
    (directory / "context.json").write_bytes(members["context.json"])
    archive.unlink()
    return {"failed_job_id": job["id"], "artifact_id": spec["id"], "stage": target["stage"],
            **safe_trace(members["traceback.txt"])}


def main():
    plan = json.loads(regular(ROOT / PLAN).read_text()); guard(plan)
    report = {"schema": "v7-wave6-readonly-failure-diagnosis-v1", "provenance": provenance(),
        "plan_sha256": sha256(ROOT / PLAN), "parent_run_id": plan["parent_run_id"],
        "parent_head_sha": plan["parent_head_sha"],
        "targets": {name: inspect_target(plan, target, OUT / name) for name, target in plan["targets"].items()},
        "scientific_optimizer_updates": 0, "model_inference_calls": 0, "corpora_opened": False,
        "retry_or_cancel_performed": False, "VAL_opened": False, "held_opened": False, "all_pass": True}
    no_plaintext(report); write_json(OUT / "report.json", report)
    from tools.stage1_evidence import publish
    publish(report)


if __name__ == "__main__": main()
