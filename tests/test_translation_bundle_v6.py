"""Regression for the historical empty-shard merge overwrite; no translators."""
import gzip
import json
from pathlib import Path

import pytest
from tools import translate_ragtruth_actions as mt


def row(key="1", ru="Перевод", kind="response"):
    return {"kind": kind, "key": key, "en_chars": 12, "ru": ru,
            "chunks": [{"start": 0, "end": 12, "ru": ru}], "engine": "authored-toy"}


@pytest.fixture
def bundle(tmp_path, monkeypatch):
    monkeypatch.setattr(mt, "ROOT", tmp_path)
    monkeypatch.setattr(mt, "SHARD_DIR", tmp_path / "shards")
    monkeypatch.setattr(mt, "BUNDLE_PATH", tmp_path / "translations.jsonl.gz")
    mt.SHARD_DIR.mkdir()
    with gzip.open(mt.BUNDLE_PATH, "wt", encoding="utf-8") as handle:
        handle.write(json.dumps(row(), ensure_ascii=False) + "\n")
    return mt.BUNDLE_PATH


def shard(records, name="shard_000.jsonl"):
    p = mt.SHARD_DIR / name
    p.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in records))
    return p


def test_empty_shards_never_overwrite_nonempty_bundle(bundle):
    before = bundle.read_bytes()
    shard([])
    result = mt.bundle_shards()
    assert bundle.read_bytes() == before
    assert result["rows"] == result["rows_before"] == 1
    assert result["rows_added"] == 0 and result["byte_preserving_noop"]


def test_no_shards_is_also_byte_preserving(bundle):
    before = bundle.read_bytes()
    assert mt.bundle_shards()["byte_preserving_noop"]
    assert bundle.read_bytes() == before


def test_partial_shards_extend_not_replace_previous_rows(bundle):
    shard([row("2", "Другой перевод")])
    r = mt.bundle_shards()
    assert r["rows"] == 2 and r["rows_before"] == r["rows_added"] == 1
    with gzip.open(bundle, "rt", encoding="utf-8") as handle:
        saved = [json.loads(line) for line in handle]
    assert saved == [row(), row("2", "Другой перевод")]
    before = bundle.read_bytes()
    assert mt.bundle_shards()["byte_preserving_noop"]
    assert bundle.read_bytes() == before


def test_duplicate_only_shards_leave_gzip_bytes_unchanged(bundle):
    shard([row()])
    before = bundle.read_bytes()
    assert mt.bundle_shards()["byte_preserving_noop"]
    assert bundle.read_bytes() == before


@pytest.mark.parametrize("bad", [row(ru=""), row(ru="  "), row(kind="unknown"),
                                {**row(), "key": None}, {**row(), "en_chars": 0},
                                {**row(), "en_chars": True}])
def test_incomplete_rows_fail_without_truncating_bundle(bundle, bad):
    before = bundle.read_bytes()
    shard([row("new"), bad])
    with pytest.raises(ValueError):
        mt.bundle_shards()
    assert bundle.read_bytes() == before


def test_conflicting_translation_requires_explicit_separate_repair(bundle):
    before = bundle.read_bytes()
    shard([row(ru="Несовместимый перевод")])
    with pytest.raises(ValueError, match="conflicting"):
        mt.bundle_shards()
    assert bundle.read_bytes() == before


def test_malformed_tail_does_not_touch_bundle(bundle):
    before = bundle.read_bytes()
    p = shard([row("new")])
    with p.open("a") as handle:
        handle.write('{"kind":')
    with pytest.raises(ValueError):
        mt.bundle_shards()
    assert bundle.read_bytes() == before


def test_replace_failure_is_atomic_and_temporary_is_removed(bundle, monkeypatch):
    before = bundle.read_bytes()
    shard([row("new")])
    def failure(*args):
        raise OSError("authored disk failure")
    monkeypatch.setattr(mt.os, "replace", failure)
    with pytest.raises(OSError):
        mt.bundle_shards()
    assert bundle.read_bytes() == before
    assert not list(bundle.parent.glob(".translations-*.tmp"))


def test_fresh_empty_input_cannot_create_empty_bundle(bundle):
    bundle.unlink()
    shard([])
    with pytest.raises(ValueError, match="empty bundle"):
        mt.bundle_shards()
    assert not bundle.exists()
