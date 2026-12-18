"""Shared provenance and protected-access policy for CI entry points (stdlib only)."""
import datetime
import hashlib
import json
import os
import uuid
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
    """Validate context only; a valid context still needs a durable access intent."""
    if not isinstance(reason, str) or not reason.strip():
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


def _append_access_record(target, record):
    """A failed write/flush/fsync must stop the operation, never permit a read."""
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("a", encoding="utf-8", newline="\n") as handle:
        handle.write(json.dumps(record, ensure_ascii=False, sort_keys=True, allow_nan=False) + "\n")
        handle.flush()
        os.fsync(handle.fileno())


def log_access(path, datasets, reason, operation, *, expected_sha256=None):
    """Journal intent BEFORE any dataset open, including the SHA-256 pass.

    ``authorized`` means hashes were recorded, not that evaluation completed.
    Both phases share an access_id. On any failure no new reader permission is
    granted; an intent without a terminal record remains an auditable attempt.
    This is an accidental-access guard, not an OS sandbox/security boundary.
    """
    require_acceptance(reason)
    if not isinstance(operation, str) or not operation.strip():
        raise ValueError("protected access operation is required")
    paths = tuple(dict.fromkeys(str(Path(dataset).resolve()) for dataset in datasets))
    target = Path(path).resolve()
    if not paths or str(target) in paths:
        raise ValueError("access journal must be separate from nonempty dataset paths")
    if expected_sha256 is not None and (
            not isinstance(expected_sha256, dict) or set(expected_sha256) != set(paths)
            or any(not isinstance(value, str) or len(value) != 64 or any(char not in "0123456789abcdef" for char in value)
                   for value in expected_sha256.values())):
        raise ValueError("expected protected SHA-256 must pin every exact dataset path")
    logged = json.loads(os.environ.get("SPANVER_LOGGED_DATASETS", "[]"))
    if not isinstance(logged, list) or any(not isinstance(item, str) for item in logged):
        raise ValueError("invalid protected-access authorization state")
    # A failed re-authorization must not retain a previous permission for the
    # same path, possibly now pointing to different bytes.
    retained = set(logged) - set(paths)
    os.environ["SPANVER_LOGGED_DATASETS"] = json.dumps(sorted(retained))
    common = {
        **provenance(),
        "schema": "protected-access-v2",
        "access_id": uuid.uuid4().hex,
        "operation": operation,
        "reason": reason,
    }
    if expected_sha256 is not None:
        common["expected_datasets_sha256"] = dict(expected_sha256)
    intent = {**common, "phase": "intent", "datasets": [{"path": name} for name in paths]}
    _append_access_record(target, intent)
    hashed = []
    try:
        sources = source_manifest()
        for name in paths:
            digest = sha256(name)
            if expected_sha256 is not None and digest != expected_sha256[name]:
                raise ValueError("protected dataset SHA-256 differs from the approved immutable freeze")
            hashed.append({"path": name, "sha256": digest})
        record = {**common, "phase": "authorized", "source_sha256": sources, "datasets": hashed}
        _append_access_record(target, record)
    except BaseException as error:
        # Do not copy an exception message that might contain protected text.
        _append_access_record(target, {**intent, "phase": "failed", "error_type": type(error).__name__})
        raise
    os.environ["SPANVER_LOGGED_DATASETS"] = json.dumps(sorted(retained | set(paths)))
    return record


def write_json(path, data):
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8", newline="\n")
