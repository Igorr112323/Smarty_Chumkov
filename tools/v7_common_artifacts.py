# SPDX-License-Identifier: MIT
"""Native Actions artifact handoff for the future common wave; no key broker.

The user requested ordinary CI artifacts, not a workspace service/secret or an
external store. Artifact ZIP identity is checked by the caller against the
Actions API; this manifest additionally binds each file to run/head/plan/name.
Opening real scientific inputs stays CI-only. This is repository Actions read
access, NOT application encryption or confidential storage. Never commit these
packets or put their row-level contents in issue comments/step summaries.
No IO, network, key generation or model work occurs on import.
"""
import os
from pathlib import Path
import re
import shutil

from spanver.v7_inputs import digest, strict_json, valid_sha
from spanver.v7_legal_source_policy import safe_path
from tools.protocol_common import sha256, write_json

SCHEMA = "v7-common-native-actions-artifact-v1"
MANIFEST = "ci-handoff.json"
CHUNK = 4 * 1024 * 1024
MAX_FILES = 500000
MAX_BYTES = 48 * 1024**3
MAX_FILE_BYTES = 16 * 1024**3
CONTRACT = {"kind": "native_GitHub_Actions_artifacts", "schema": SCHEMA,
            "external_storage_required": False, "key_broker_required": False,
            "extra_secret_required": False, "scientific_inputs_opened_only_in_CI": True,
            "access_control": "repository_Actions_read_access_NOT_application_encryption",
            "raw_text_in_git_issue_comments_or_step_summaries": False}


def binding(run_id, head_sha, plan_sha256, name):
    if (not str(run_id).isdigit() or int(run_id) < 1 or not isinstance(head_sha, str)
            or not re.fullmatch(r"[0-9a-f]{40}", head_sha) or not valid_sha(plan_sha256)
            or not isinstance(name, str) or not re.fullmatch(r"[A-Za-z0-9-]{1,120}", name)):
        raise ValueError("exact run/source/plan/artifact name required")
    return {"run_id": str(run_id), "head_sha": head_sha, "plan_sha256": plan_sha256, "artifact": name}


def _context(context):
    expected = binding(**context)
    if (os.environ.get("GITHUB_ACTIONS") != "true" or os.environ.get("GITHUB_EVENT_NAME") != "workflow_dispatch"
            or os.environ.get("GITHUB_RUN_ATTEMPT") != "1"
            or os.environ.get("GITHUB_REPOSITORY") != "Igorr112323/Smarty_Chumkov"
            or os.environ.get("GITHUB_REF") != "refs/heads/arena/a09b0669-smarty-chumkov"
            or os.environ.get("GITHUB_RUN_ID") != expected["run_id"]
            or os.environ.get("GITHUB_SHA") != expected["head_sha"]
            or os.environ.get("SPANVER_SOURCE_SHA") != expected["head_sha"]):
        raise ValueError("same first-attempt manual common-wave CI required for scientific artifact IO")
    return expected


def regular(path):
    path = Path(path)
    if (path.is_symlink() or any(p.is_symlink() for p in path.parents)
            or not path.is_file() or path.stat().st_nlink != 1):
        raise ValueError("regular non-linked CI artifact file required")
    return path


def _files(directory, *, skip_manifest=False):
    directory = Path(directory)
    if (directory.is_symlink() or any(p.is_symlink() for p in directory.parents) or not directory.is_dir()):
        raise ValueError("regular CI artifact directory required")
    files = {}; total = 0
    for path in sorted(directory.rglob("*")):
        name = path.relative_to(directory).as_posix(); safe_path(name)
        if path.is_symlink(): raise ValueError("CI artifacts cannot contain links")
        if path.is_dir(): continue
        regular(path)
        if name == MANIFEST:
            if skip_manifest: continue
            raise ValueError("reserved CI handoff manifest already present")
        size = path.stat().st_size; total += size
        if size > MAX_FILE_BYTES or total > MAX_BYTES or len(files) >= MAX_FILES:
            raise ValueError("CI artifact file/byte budget exceeded")
        files[name] = {"bytes": size, "sha256": sha256(path)}
    if not files: raise ValueError("nonempty explicit scientific artifact required")
    return files


def _destination(source, destination):
    source, destination = Path(source), Path(destination)
    if (destination.exists() or destination.is_symlink() or any(p.is_symlink() for p in destination.parents)
            or source.resolve() == destination.resolve() or source.resolve() in destination.resolve().parents):
        raise ValueError("fresh non-linked CI artifact destination required")
    return source, destination


def stage_directory(source, destination, *, context):
    expected = _context(context)
    source, destination = _destination(source, destination)
    files = _files(source)
    shutil.copytree(source, destination)
    if _files(destination) != files: raise ValueError("CI artifact changed while staging")
    receipt = {"schema": SCHEMA, "binding": expected, "files": files,
               "content_sha256": digest(files), "transport": CONTRACT}
    write_json(destination / MANIFEST, receipt)
    return {"schema": SCHEMA, "binding": expected, "content_sha256": digest(files),
            "files": len(files), "bytes": sum(f["bytes"] for f in files.values()),
            "key_broker_used": False, "external_storage_used": False}


def open_directory(source, destination, *, context):
    expected = _context(context)
    source, destination = _destination(source, destination)
    receipt = strict_json(regular(source / MANIFEST).read_bytes())
    if (set(receipt) != {"schema", "binding", "files", "content_sha256", "transport"}
            or receipt["schema"] != SCHEMA or receipt["binding"] != expected or receipt["transport"] != CONTRACT
            or not isinstance(receipt["files"], dict) or not receipt["files"]
            or receipt["content_sha256"] != digest(receipt["files"])):
        raise ValueError("exact source-bound native CI handoff required")
    files = _files(source, skip_manifest=True)
    if files != receipt["files"]: raise ValueError("native CI handoff file bytes differ")
    destination.mkdir(parents=True, exist_ok=False)
    for name in files:
        path = destination / name; path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(regular(source / name), path); os.chmod(path, 0o600)
    if _files(destination) != files: raise ValueError("CI artifact changed while opening")
    return receipt
