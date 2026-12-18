"""All blocked targets are nonexistent sentinels; no real corpus is opened."""
import io
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from unit_data_guard import NO_SITE_PREFIX, ROOT, forbidden_path

SENTINELS = [
    ROOT / "Dataset/__unit_no_such_corpus__.json",
    ROOT / "artifacts/__unit_no_such_corpus__.jsonl",
    ROOT / "out/__unit_no_such_held__.jsonl",
]


@pytest.mark.parametrize("path", SENTINELS)
@pytest.mark.parametrize("reader", [lambda path: path.read_bytes(), lambda path: io.open(path, "rb"), lambda path: os.open(path, os.O_RDONLY)])
def test_unit_corpus_open_is_rejected_before_even_missing_file_open(path, reader):
    with pytest.raises(PermissionError, match="unit-data-guard"):
        reader(path)


def test_acceptance_environment_cannot_bypass_unit_guard(monkeypatch):
    monkeypatch.setenv("SPANVER_ACCEPTANCE", "1")
    monkeypatch.setenv("GITHUB_ACTIONS", "true")
    monkeypatch.setenv("GITHUB_EVENT_NAME", "workflow_dispatch")
    with pytest.raises(PermissionError, match="unit-data-guard"):
        SENTINELS[0].read_bytes()


@pytest.mark.parametrize("no_site", [False, True])
def test_python_child_inherits_guard_including_explicit_no_site_bootstrap(no_site):
    code = f"from pathlib import Path; Path({str(SENTINELS[0])!r}).read_bytes()"
    command = [sys.executable]
    if no_site:
        command.append("-S")
        code = NO_SITE_PREFIX + code
    result = subprocess.run([*command, "-c", code], capture_output=True, text=True, check=False)
    assert result.returncode != 0 and not result.stdout
    assert "PermissionError: unit-data-guard" in result.stderr
    assert "FileNotFoundError" not in result.stderr


def test_python_child_cannot_drop_guard_environment():
    environment = {key: value for key, value in os.environ.items() if key != "PYTHONPATH"}
    with pytest.raises(PermissionError, match="inherit"):
        subprocess.run([sys.executable, "-c", "print('no data access')"], env=environment, check=True)


@pytest.mark.parametrize("flag", ["-I", "-E", "-S", "-IS", "-Xdev"])
def test_python_child_cannot_disable_guard_or_use_unreviewed_options(flag):
    with pytest.raises(PermissionError, match="unit-data-guard"):
        subprocess.run([sys.executable, flag, "-c", "print('no data access')"], check=True)


def _symlink_or_skip(link, target):
    try:
        link.symlink_to(target)
    except OSError as error:
        if getattr(error, "winerror", None) == 1314:
            pytest.skip("Windows account cannot create symbolic links (1314)")
        raise


def test_symlink_to_repository_corpus_is_rejected_without_target_open(tmp_path):
    alias = tmp_path / "innocent-name.jsonl"
    _symlink_or_skip(alias, SENTINELS[1])
    with pytest.raises(PermissionError, match="unit-data-guard"):
        alias.read_bytes()


def test_path_classification_blocks_lexical_and_resolved_corpus_locations(tmp_path):
    corpus = tmp_path / "repo/artifacts"
    corpus.mkdir(parents=True)
    outside = tmp_path / "synthetic.jsonl"
    outside.write_text('{}\n', encoding="utf-8")
    alias = corpus / "alias.jsonl"
    _symlink_or_skip(alias, outside)
    assert forbidden_path(alias, root=tmp_path / "repo")
    assert not forbidden_path(outside, root=tmp_path / "repo")


def test_temporary_synthetic_fixtures_and_public_metadata_stay_readable(tmp_path):
    fixture = tmp_path / "held-synthetic.jsonl"
    fixture.write_text('{"fixture":true}\n', encoding="utf-8")
    assert json.loads(fixture.read_text(encoding="utf-8")) == {"fixture": True}
    metadata = json.loads((ROOT / "data/freeze_evidence.json").read_text(encoding="utf-8"))
    assert metadata["conclusion"] == "success"
