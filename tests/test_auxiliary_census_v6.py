import json
from pathlib import Path

import pytest

from tools.auxiliary_census_v6 import (
    census_source, document_pair, lfs_pointer, overlap, records,
)
from tools.data_quality import document_keys
from tools.span_coordinates import INCLUSIVE


def test_records_supports_json_array_and_jsonl_with_json_suffix(tmp_path):
    p = tmp_path / "toy.json"
    p.write_text(json.dumps([{"x": 1}, {"x": 2}]))
    assert list(records(p)) == [{"x": 1}, {"x": 2}]
    p.write_text('{"x":1}\n{"x":2}\n')
    assert list(records(p)) == [{"x": 1}, {"x": 2}]


def test_pointer_is_not_a_zero_row_dataset(tmp_path):
    p = tmp_path / "toy.parquet"
    p.write_text("version https://git-lfs.github.com/spec/v1\noid sha256:" + "a" * 64 + "\nsize 123456\n")
    assert lfs_pointer(p)["target_bytes"] == 123456
    assert lfs_pointer(p)["available_content"] is False


def test_protected_metadata_sources_not_opened_even_for_sha(tmp_path, monkeypatch):
    p = tmp_path / "gold1200.jsonl"
    p.write_text("not readable corpus")
    original = Path.open
    def fail_protected(self, *args, **kwargs):
        if self == p:
            raise AssertionError("protected opened")
        return original(self, *args, **kwargs)
    monkeypatch.setattr(Path, "open", fail_protected)
    result, mapping = census_source({"path": p.name, "coordinate_convention": INCLUSIVE,
                                     "admission": "protected_metadata_only_no_open"}, {}, {}, root=tmp_path)
    assert result["record_count"] is None and result["sha256"] is None
    assert not result["protected_file_opened"] and mapping == []


def test_overlap_includes_normalized_components_ids_and_donors():
    protected = {"pair_id": "old", "document_text": "## doc-7\nПервая Строка\n\nТекст", "doc_ids": []}
    role_keys = {"historical_held": document_keys(protected)}
    p = {"pair_id": "new", "document_text": "первая  строка текст", "doc_ids": []}
    hits, matches = overlap(p, role_keys, {"historical_held": {"opaque-id"}})
    assert hits["historical_held"]
    assert matches["historical_held"]["key_kinds"] == ["norm"]
    p = {"pair_id": "opaque-id", "document_text": "совсем другой", "doc_ids": []}
    assert overlap(p, role_keys, {"historical_held": {"opaque-id"}})[1]["historical_held"]["pair_id"]


def test_mfava_source_order_identity_is_preserved():
    p, d, a = document_pair({"references": "документ", "generated_text": "ответ"}, 12, "Dataset/mFAVA_ru/test.json")
    assert p["pair_id"] == "mfava000012" and p["doc_ids"] == ["mfava-doc-12"]
    assert (d, a) == ("references", "generated_text")


def test_unavailable_document_does_not_claim_scan(tmp_path):
    p = tmp_path / "toy.jsonl"
    p.write_text('{"unknown":"x"}\n')
    result, _ = census_source({"path": p.name, "coordinate_convention": INCLUSIVE,
                               "admission": "audit"}, {}, {}, root=tmp_path)
    assert result["counts"]["unmapped_document"] == 1
    assert result["overlap"] == {}


def test_symlink_source_rejected_before_read(tmp_path):
    target = tmp_path / "target.json"
    target.write_text("[]")
    alias = tmp_path / "alias.json"
    alias.symlink_to(target)
    with pytest.raises(ValueError, match="non-symlink"):
        list(records(alias))
