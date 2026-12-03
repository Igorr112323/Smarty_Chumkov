"""Shared provenance and protected-access policy for CI entry points (stdlib only)."""
import datetime
import hashlib
import json
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def sha256(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def source_manifest():
    paths = sorted(path for path in (ROOT / "spanver").rglob("*") if path.is_file() and path.suffix in {".py", ".json", ".zlib"})
    paths += sorted((ROOT / "tools").glob("*.py"))
    paths += [ROOT / "docs/protocol.md"]
    return {path.relative_to(ROOT).as_posix(): sha256(path) for path in paths}


def provenance():
    server = os.environ.get("GITHUB_SERVER_URL", "https://github.com")
    repository = os.environ.get("GITHUB_REPOSITORY")
    run_id = os.environ.get("GITHUB_RUN_ID")
    return {
        "created_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "run_url": f"{server}/{repository}/actions/runs/{run_id}" if repository and run_id else None,
        "run_id": run_id,
        "run_attempt": os.environ.get("GITHUB_RUN_ATTEMPT"),
        "actor": os.environ.get("GITHUB_ACTOR"),
        "event": os.environ.get("GITHUB_EVENT_NAME"),
        "sha": os.environ.get("SPANVER_SOURCE_SHA") or os.environ.get("GITHUB_SHA"),
        "runner_sha": os.environ.get("GITHUB_SHA"),
        "ref": os.environ.get("GITHUB_REF"),
    }


def require_acceptance(reason):
    """Reject even an environment-only local opt-in; log BEFORE opening protected data."""
    if not reason or not reason.strip():
        raise SystemExit("protected data: непустая причина acceptance обязательна")
    allowed = (
        os.environ.get("SPANVER_ACCEPTANCE") == "1"
        and os.environ.get("GITHUB_ACTIONS") == "true"
        and os.environ.get("GITHUB_EVENT_NAME") in {"workflow_dispatch", "schedule"}
        and os.environ.get("GITHUB_RUN_ID")
        and os.environ.get("GITHUB_SHA")
    )
    if not allowed:
        raise SystemExit("protected data: разрешён только nightly/manual acceptance workflow, не локальный запуск")


def log_access(path, datasets, reason, operation):
    require_acceptance(reason)
    record = {
        **provenance(),
        "operation": operation,
        "reason": reason,
        "source_sha256": source_manifest(),
        "datasets": [{"path": str(dataset), "sha256": sha256(dataset)} for dataset in datasets],
    }
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("a", encoding="utf-8", newline="\n") as handle:
        handle.write(json.dumps(record, ensure_ascii=False, sort_keys=True) + "\n")
    logged = json.loads(os.environ.get("SPANVER_LOGGED_DATASETS", "[]"))
    os.environ["SPANVER_LOGGED_DATASETS"] = json.dumps(sorted(set(logged) | {str(Path(dataset).resolve()) for dataset in datasets}))
    return record


def write_json(path, data):
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")
