"""Original V7 commit-boundary persistence, no corpus/checkpoint auto-discovery.

Caller MUST authenticate the exact parent CI artifact AND manifest SHA before
load_checkpoint; a SHA from an adjacent untrusted file is not CI provenance.
This module neither downloads nor selects a checkpoint and grants no fit access.
One synchronous writer/engine only; no concurrent training/background saves.
"""
import hashlib
import os
from pathlib import Path
import stat

from spanver.v7_inputs import canonical, strict_json, valid_sha
from tools.auto_v6_evidence import regular

MAX_STATE_BYTES = 4_000_000_000


def _directory(path):
    path = Path(path).absolute()
    if any(p.is_symlink() for p in (path, *path.parents)):
        raise ValueError("checkpoint/journal directories must not use symlink aliases")
    return path


def _fsync_directory(path):
    fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY)
    try: os.fsync(fd)
    finally: os.close(fd)


def _write_bytes(path, raw):
    with Path(path).open("xb") as handle:
        handle.write(raw); handle.flush(); os.fsync(handle.fileno())


def _hash_handle(handle):
    sha = hashlib.sha256()
    for block in iter(lambda: handle.read(1024 * 1024), b""): sha.update(block)
    return sha.hexdigest()


def append_fit_event(path, event):
    """Durable intent/commit/failure evidence; no protected text in events."""
    path = _directory(path)
    if path.exists(): regular(path)
    raw = canonical(event) + b"\n"  # Reject nonfinite/unsupported values BEFORE opening.
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("ab") as handle:
        handle.write(raw); handle.flush(); os.fsync(handle.fileno())
    _fsync_directory(path.parent)


def save_checkpoint(engine, directory):
    """Immutable fresh directory, fsynced tensor file, atomic manifest LAST.

    Partial directories are retained on failure, never treated as committed or
    silently overwritten. Failure aborts the fit object. A complete manifest
    without a returned/authenticated receipt still gives no resume authority.
    """
    import torch
    path = _directory(directory)
    if path.exists(): raise ValueError("fresh immutable checkpoint destination required")
    try:
        state = engine.snapshot()
        path.mkdir(parents=True, exist_ok=False)
        tensor_path = path / "state.pt"
        with tensor_path.open("xb") as handle:
            torch.save(state, handle); handle.flush(); os.fsync(handle.fileno())
        size = tensor_path.stat().st_size
        if not 0 < size <= MAX_STATE_BYTES: raise ValueError("bounded complete checkpoint required")
        with tensor_path.open("rb") as handle: sha = _hash_handle(handle)
        manifest = {"schema": "v7-streaming-checkpoint-manifest-v1", "state_file": {"name": "state.pt", "bytes": size, "sha256": sha},
                    "signature_sha256": state["signature_sha256"], "next_batch": state["next_batch"],
                    "committed_counts": state["committed_counts"], "history_sha256": state["history_sha256"],
                    "checkpoint_boundary": "after_complete_effective_batch_optimizer_and_scheduler_commit"}
        raw = canonical(manifest)
        pending = path / ".manifest.pending"
        _write_bytes(pending, raw); _fsync_directory(path)
        os.replace(pending, path / "manifest.json"); _fsync_directory(path); _fsync_directory(path.parent)
        return {"manifest_sha256": hashlib.sha256(raw).hexdigest(), "manifest": manifest}
    except BaseException:
        engine.abort()
        raise


def _load_committed_state(directory, *, expected_manifest_sha256, expected_signature_sha256):
    """Private byte reader: BOTH hashes come from authenticated CI provenance.

    No mutation, runtime adaptation or fitting authorization. Strict callers
    still check their CURRENT signature before tensor deserialization.
    """
    import torch
    if not valid_sha(expected_signature_sha256):
        raise ValueError("externally authenticated checkpoint signature SHA required")
    if not valid_sha(expected_manifest_sha256): raise ValueError("externally authenticated exact checkpoint manifest SHA required")
    path = _directory(directory); manifest_path = regular(path / "manifest.json")
    if not 0 < manifest_path.stat().st_size <= 32768: raise ValueError("bounded checkpoint manifest required")
    raw = manifest_path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != expected_manifest_sha256: raise ValueError("checkpoint manifest SHA differs before deserialization")
    m = strict_json(raw)
    if (not isinstance(m, dict) or set(m) != {"schema", "state_file", "signature_sha256", "next_batch", "committed_counts", "history_sha256", "checkpoint_boundary"}
            or m["schema"] != "v7-streaming-checkpoint-manifest-v1"
            or m["checkpoint_boundary"] != "after_complete_effective_batch_optimizer_and_scheduler_commit"
            or m["signature_sha256"] != expected_signature_sha256 or type(m["next_batch"]) is not int
            or not isinstance(m["state_file"], dict) or set(m["state_file"]) != {"name", "bytes", "sha256"}
            or m["state_file"]["name"] != "state.pt" or not valid_sha(m["state_file"]["sha256"])
            or type(m["state_file"]["bytes"]) is not int or not 0 < m["state_file"]["bytes"] <= MAX_STATE_BYTES):
        raise ValueError("exact contained state-file/binding/commit manifest required")
    source = regular(path / "state.pt")
    # Hash and load the SAME opened inode; never follow a replaced final symlink.
    fd = os.open(source, os.O_RDONLY | os.O_NOFOLLOW)
    with os.fdopen(fd, "rb") as handle:
        info = os.fstat(handle.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or info.st_size != m["state_file"]["bytes"]:
            raise ValueError("regular exact-size non-hardlinked checkpoint required before tensor read")
        if _hash_handle(handle) != m["state_file"]["sha256"]:
            raise ValueError("checkpoint tensor SHA differs before deserialization")
        handle.seek(0)
        state = torch.load(handle, map_location="cpu", weights_only=True)
    if (not isinstance(state, dict) or any(state.get(k) != m[k] for k in
            ("signature_sha256", "next_batch", "committed_counts", "history_sha256"))):
        raise ValueError("checkpoint tensors/state differ from pinned committed manifest")
    return m, state


def load_checkpoint(engine, directory, *, expected_manifest_sha256):
    """Verify pinned bytes BEFORE deserialization, CPU weights_only=True ONLY."""
    try:
        manifest, state = _load_committed_state(directory,
            expected_manifest_sha256=expected_manifest_sha256,
            expected_signature_sha256=engine.signature_sha256)
        engine.restore(state)
        return manifest
    except BaseException:
        engine.abort()
        raise
