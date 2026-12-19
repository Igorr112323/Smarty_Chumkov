"""Authored bytes only: native Actions handoff needs no keys or external store."""
from copy import deepcopy
import ast
import json
from pathlib import Path
import shutil

import pytest

from tools import v7_common_artifacts as h

CONTEXT = {"run_id": "101", "head_sha": "a" * 40, "plan_sha256": "b" * 64, "name": "authored-unit-artifact"}


@pytest.fixture
def ci(monkeypatch):
    for k, v in {"GITHUB_ACTIONS": "true", "GITHUB_EVENT_NAME": "workflow_dispatch", "GITHUB_RUN_ATTEMPT": "1",
                 "GITHUB_REPOSITORY": "Igorr112323/Smarty_Chumkov", "GITHUB_REF": "refs/heads/arena/a09b0669-smarty-chumkov",
                 "GITHUB_RUN_ID": "101", "GITHUB_SHA": "a" * 40, "SPANVER_SOURCE_SHA": "a" * 40}.items():
        monkeypatch.setenv(k, v)


def stage(tmp_path):
    source = tmp_path / "authored-source"; (source / "nested").mkdir(parents=True)
    (source / "nested/unit.txt").write_bytes(b"AUTHORED-NOT-CORPUS")
    (source / "empty").write_bytes(b"")
    target = tmp_path / "native-upload"
    receipt = h.stage_directory(source, target, context=CONTEXT)
    return source, target, receipt


def test_native_manifest_roundtrip_no_key_service_or_extra_secret(tmp_path, ci):
    source, target, receipt = stage(tmp_path)
    restored = tmp_path / "restored"
    actual = h.open_directory(target, restored, context=CONTEXT)
    assert actual["files"] == h._files(source) == h._files(restored)
    assert (restored / "nested/unit.txt").read_bytes() == b"AUTHORED-NOT-CORPUS"
    assert receipt["key_broker_used"] is receipt["external_storage_used"] is False
    assert not h.CONTRACT["extra_secret_required"]
    assert "NOT_application_encryption" in h.CONTRACT["access_control"]
    assert not list(tmp_path.rglob("*.pem")) and not list(tmp_path.rglob("*.bin"))


@pytest.mark.parametrize("variable,value", [("GITHUB_ACTIONS", "false"), ("GITHUB_RUN_ID", "102"),
    ("GITHUB_SHA", "c" * 40), ("SPANVER_SOURCE_SHA", "c" * 40), ("GITHUB_RUN_ATTEMPT", "2"),
    ("GITHUB_REPOSITORY", "authored/other"), ("GITHUB_REF", "refs/heads/main"), ("GITHUB_EVENT_NAME", "push")])
def test_stage_fails_before_payload_io_outside_exact_CI(tmp_path, ci, monkeypatch, variable, value):
    monkeypatch.setenv(variable, value)
    monkeypatch.setattr(h, "_files", lambda *_a, **_k: pytest.fail("payload opened before CI check"))
    with pytest.raises(ValueError, match="common-wave CI"):
        h.stage_directory(tmp_path / "missing", tmp_path / "upload", context=CONTEXT)


@pytest.mark.parametrize("mutation", ["changed", "removed", "extra", "manifest_context", "manifest_digest", "manifest_schema"])
def test_changed_or_substituted_native_artifact_is_rejected_before_copy(tmp_path, ci, mutation):
    _, target, _ = stage(tmp_path)
    if mutation == "changed": (target / "nested/unit.txt").write_bytes(b"changed")
    elif mutation == "removed": (target / "empty").unlink()
    elif mutation == "extra": (target / "extra").write_bytes(b"extra")
    else:
        path = target / h.MANIFEST; data = json.loads(path.read_text())
        if mutation == "manifest_context": data["binding"]["run_id"] = "102"
        elif mutation == "manifest_digest": data["content_sha256"] = "0" * 64
        else: data["schema"] = "other"
        path.write_text(json.dumps(data))
    with pytest.raises(ValueError): h.open_directory(target, tmp_path / "restored", context=CONTEXT)
    assert not (tmp_path / "restored").exists()


@pytest.mark.parametrize("kind", ["symlink", "hardlink", "parent_link", "reserved", "inside", "overwrite"])
def test_native_artifact_rejects_links_reserved_names_and_overwrites(tmp_path, ci, kind):
    source = tmp_path / "source"; source.mkdir(); (source / "unit").write_bytes(b"unit")
    target = tmp_path / "upload"
    if kind == "symlink": (source / "link").symlink_to(source / "unit")
    elif kind == "hardlink": (source / "link").hardlink_to(source / "unit")
    elif kind == "parent_link":
        (tmp_path / "alias").symlink_to(source, target_is_directory=True); source = tmp_path / "alias"
    elif kind == "reserved": (source / h.MANIFEST).write_bytes(b"reserved")
    elif kind == "inside": target = source / "bad"
    else: target.mkdir()
    with pytest.raises(ValueError): h.stage_directory(source, target, context=CONTEXT)


@pytest.mark.parametrize("limit,value", [("MAX_FILES", 1), ("MAX_FILE_BYTES", 1), ("MAX_BYTES", 1)])
def test_native_artifact_budgets_precede_copy(tmp_path, ci, monkeypatch, limit, value):
    source = tmp_path / "source"; source.mkdir()
    (source / "a").write_bytes(b"unit"); (source / "b").write_bytes(b"unit")
    monkeypatch.setattr(h, limit, value)
    with pytest.raises(ValueError, match="budget"): h.stage_directory(source, tmp_path / "target", context=CONTEXT)
    assert not (tmp_path / "target").exists()


def test_common_orchestrator_native_handoff_without_broker(tmp_path, ci, monkeypatch):
    from tools import v7_next_common_wave as c
    (tmp_path / "authored-plan.json").write_text("{}")
    monkeypatch.setattr(c, "ROOT", tmp_path); monkeypatch.setattr(c, "PLAN", "authored-plan.json")
    monkeypatch.setattr(c, "OUT", tmp_path / "out"); monkeypatch.setattr(c, "journal", lambda *_a, **_k: None)
    source = tmp_path / "source"; source.mkdir(); (source / "unit").write_bytes(b"AUTHORED")
    c.seal({}, source, "authored-unit-artifact")
    monkeypatch.setattr(c, "artifacts", lambda _run: {"authored-unit-artifact": {"id": 41}})
    def fetch(_actual, destination, **_k):
        shutil.copytree(tmp_path / "out/uploads/authored-unit-artifact", destination)
        return destination
    monkeypatch.setattr(c, "fetch", fetch)
    restored = c.current_artifact({}, "authored-unit-artifact", tmp_path / "restored")
    assert (restored / "unit").read_bytes() == b"AUTHORED"
    assert not (tmp_path / ".private").exists()
    root = Path(__file__).resolve().parent.parent
    for filename in ("tools/v7_next_common_wave.py", "tools/v7_common_science.py"):
        tree = ast.parse((root / filename).read_text())
        imported = [n.module or "" for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)]
        imported += [a.name for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names]
        assert not any(n.endswith(("v7_common_keys", "v7_common_private")) for n in imported)
    assert "seal(plan, sanitized, failure_name)" in (root / "tools/v7_next_common_wave.py").read_text()
