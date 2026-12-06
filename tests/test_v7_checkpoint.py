"""Only authored random state is serialized; no pretrained/task checkpoint IO."""
import hashlib
import json
import os
from pathlib import Path
import pickle
import subprocess
import sys
import pytest

from spanver.v7_inputs import canonical
from tools import v7_checkpoint as m
from v7_authored_training import advance, assert_tree_equal, deterministic_runtime, make_engine

pytestmark = pytest.mark.usefixtures("deterministic_runtime")


def test_committed_checkpoint_safe_roundtrip_and_immutable_destination(tmp_path):
    import torch
    e = make_engine(); advance(e, 3)
    path = tmp_path / "step-3"; receipt = m.save_checkpoint(e, path)
    assert receipt["manifest_sha256"] == hashlib.sha256((path / "manifest.json").read_bytes()).hexdigest()
    assert torch.serialization.get_unsafe_globals_in_checkpoint(path / "state.pt") == []
    fresh = make_engine(seed=999); manifest = m.load_checkpoint(fresh, path, expected_manifest_sha256=receipt["manifest_sha256"])
    assert manifest["next_batch"] == 3
    assert_tree_equal(e.snapshot(), fresh.snapshot())
    with pytest.raises(ValueError, match="fresh immutable"): m.save_checkpoint(e, path)
    assert manifest == json.loads((path / "manifest.json").read_bytes())


def test_separate_interpreter_resume_exact_parameters_moments_scheduler_rng_cursor_counts_and_history(tmp_path):
    import torch
    e = make_engine(); journal = tmp_path / "first-process.jsonl"
    advance(e, 4, journal=lambda event: m.append_fit_event(journal, event))
    path = tmp_path / "phase-boundary"; receipt = m.save_checkpoint(e, path)
    expected_draws = advance(e); expected = e.snapshot()
    output = tmp_path / "second-process-state.pt"; child_journal = tmp_path / "second-process.jsonl"
    code = '''
import sys
from pathlib import Path
import torch
root=Path.cwd(); sys.path.insert(0,str(root/'tests'))
from v7_authored_training import make_engine, advance
from tools.v7_checkpoint import append_fit_event, load_checkpoint
assert 'unit_data_guard' in sys.modules, 'inherited authored IO guard must remain active'
torch.set_num_threads(int(sys.argv[5])); torch.set_num_interop_threads(int(sys.argv[6])); torch.use_deterministic_algorithms(True)
engine=make_engine(seed=998)
load_checkpoint(engine,sys.argv[1],expected_manifest_sha256=sys.argv[2])
draws=advance(engine,journal=lambda event: append_fit_event(sys.argv[4],event))
torch.save({'state':engine.snapshot(),'draws':draws},sys.argv[3])
'''
    subprocess.run([sys.executable, "-c", code, str(path), receipt["manifest_sha256"], str(output), str(child_journal),
                    str(torch.get_num_threads()), str(torch.get_num_interop_threads())], check=True, timeout=90,
                   cwd=Path(__file__).resolve().parent.parent)
    actual = torch.load(output, map_location="cpu", weights_only=True)
    assert actual["draws"] == expected_draws
    assert_tree_equal(expected, actual["state"])
    first = [json.loads(line) for line in journal.read_text().splitlines()]
    second = [json.loads(line) for line in child_journal.read_text().splitlines()]
    assert len(first) == len(second) == 8
    assert [r["next_batch"] for r in second if r["phase"] == "batch_intent"] == [4, 5, 6, 7]
    assert second[0]["parent_history_sha256"] == first[-1]["history_sha256"]
    assert second[-1]["history_sha256"] == expected["history_sha256"]


@pytest.mark.parametrize("kind", ["wrong_manifest_sha", "wrong_state_sha", "wrong_size", "path_traversal", "absolute_path", "wrong_binding", "duplicate_key", "hardlink", "symlink"])
def test_corrupted_unpinned_or_aliased_checkpoint_fails_before_deserialization(tmp_path, monkeypatch, kind):
    import torch
    e = make_engine(); advance(e, 1); path = tmp_path / "one"; receipt = m.save_checkpoint(e, path)
    manifest = receipt["manifest"]; raw = (path / "manifest.json").read_bytes()
    expected = receipt["manifest_sha256"]
    if kind == "wrong_manifest_sha": expected = "b" * 64
    elif kind == "wrong_state_sha":
        tensor = path / "state.pt"; content = bytearray(tensor.read_bytes()); content[-1] ^= 1; tensor.write_bytes(content)
    elif kind == "wrong_size": manifest["state_file"]["bytes"] += 1
    elif kind == "path_traversal": manifest["state_file"]["name"] = "../sibling.pt"
    elif kind == "absolute_path": manifest["state_file"]["name"] = str(path / "state.pt")
    elif kind == "wrong_binding": manifest["signature_sha256"] = "b" * 64
    elif kind == "duplicate_key": raw = raw[:-1] + b',"next_batch":999}'
    elif kind == "hardlink": os.link(path / "state.pt", tmp_path / "alias.pt")
    else:
        (path / "state.pt").rename(path / "original.pt"); (path / "state.pt").symlink_to(path / "original.pt")
    if kind in {"wrong_size", "path_traversal", "absolute_path", "wrong_binding", "duplicate_key"}:
        raw = raw if kind == "duplicate_key" else canonical(manifest)
        (path / "manifest.json").write_bytes(raw); expected = hashlib.sha256(raw).hexdigest()
    calls = []
    def refuse(*args, **kwargs):
        calls.append(1); raise AssertionError("bad bytes/path/source must fail BEFORE torch.load")
    monkeypatch.setattr(torch, "load", refuse)
    fresh = make_engine()
    with pytest.raises(ValueError): m.load_checkpoint(fresh, path, expected_manifest_sha256=expected)
    assert not calls and fresh.failed and fresh.cursor == 0


def test_partial_failed_write_preserves_diagnostics_has_no_manifest_and_aborts_engine(tmp_path, monkeypatch):
    import torch
    e = make_engine(); advance(e, 1); path = tmp_path / "partial"
    def fail(_, handle):
        handle.write(b"AUTHORED PARTIAL WRITE"); raise OSError("authored interrupted save")
    monkeypatch.setattr(torch, "save", fail)
    with pytest.raises(OSError, match="interrupted save"): m.save_checkpoint(e, path)
    assert e.failed and (path / "state.pt").read_bytes() == b"AUTHORED PARTIAL WRITE"
    assert not (path / "manifest.json").exists()
    with pytest.raises(ValueError): e.snapshot()
    fresh = make_engine()
    with pytest.raises(FileNotFoundError): m.load_checkpoint(fresh, path, expected_manifest_sha256="a" * 64)
    assert fresh.failed


class UntrustedAuthoredObject:
    pass


def test_unsupported_pickle_global_never_falls_back_to_weights_only_false(tmp_path, monkeypatch):
    import torch
    e = make_engine(); advance(e, 1); path = tmp_path / "unsafe"; receipt = m.save_checkpoint(e, path)
    state = e.snapshot(); state["unsupported-authored-object"] = UntrustedAuthoredObject()
    torch.save(state, path / "state.pt")
    raw_state = (path / "state.pt").read_bytes()
    manifest = receipt["manifest"]; manifest["state_file"].update(bytes=len(raw_state), sha256=hashlib.sha256(raw_state).hexdigest())
    raw = canonical(manifest); (path / "manifest.json").write_bytes(raw)
    calls = []; actual_load = torch.load
    def tracked(*args, **kwargs):
        calls.append(kwargs)
        assert kwargs == {"map_location": "cpu", "weights_only": True}
        return actual_load(*args, **kwargs)
    monkeypatch.setattr(torch, "load", tracked)
    fresh = make_engine()
    with pytest.raises(pickle.UnpicklingError): m.load_checkpoint(fresh, path, expected_manifest_sha256=hashlib.sha256(raw).hexdigest())
    assert len(calls) == 1 and fresh.failed


def test_authored_journal_is_fsynced_jsonl_and_rejects_nonfinite_before_append(tmp_path):
    path = tmp_path / "ledger.jsonl"
    m.append_fit_event(path, {"phase": "batch_intent", "next_batch": 0})
    before = path.read_bytes()
    with pytest.raises(ValueError): m.append_fit_event(path, {"bad": float("nan")})
    assert path.read_bytes() == before
    assert json.loads(before)["phase"] == "batch_intent"
