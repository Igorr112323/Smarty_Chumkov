import hashlib
import json
import pytest

from tools import auxiliary_qc_v6 as qc
from tools.data_quality import document_keys, pair_key
from tools.span_coordinates import INCLUSIVE


def toy(pid="a", doc="Документ", spans=None):
    return {"pair_id": pid, "document_text": doc, "model_output": "Ответ " + pid,
            "spans": [] if spans is None else spans, "split": "train", "source_path": "toy"}


def test_sha_ranked_silver_selection_is_label_metric_independent_and_unique_documents():
    values = [toy(str(i), "Документ " + str(i // 2), [{"start": 0, "end": 0, "text": "О"}]) for i in range(10)]
    left, rejected, counts = qc.choose_silver(values, positive_limit=3, negative_limit=2)
    right, _, _ = qc.choose_silver(list(reversed(values)), positive_limit=3, negative_limit=2)
    assert left == right and len(left) == 3
    assert counts == {"positive": 3}
    assert len({p["document_text"] for p in left}) == 3
    assert all(r["reason"] in {"fixed_preregistered_source_limit", "duplicate_selected_silver_document"} for r in rejected)


def test_zero_error_pairs_keep_fixed_separate_negative_budget():
    chosen, _, counts = qc.choose_silver([toy(str(i), str(i)) for i in range(4)], negative_limit=2)
    assert len(chosen) == 2 and counts == {"negative": 2}


def test_paired_our_gold_reference_requires_exact_same_input_not_just_id():
    p = toy()
    assert qc.paired_reference([p], [dict(p, document_text="Другой")]) == ([], [])
    left, right = qc.paired_reference([p], [dict(p)])
    assert len(left) == len(right) == 1 and right[0]["pair_id"] == p["pair_id"]


def test_protected_overlap_excluded_before_annotation_adapter(tmp_path, monkeypatch):
    p = tmp_path / "source.jsonl"
    row = toy()
    p.write_text(json.dumps(row, ensure_ascii=False) + "\n")
    monkeypatch.setattr(qc, "ROOT", tmp_path)
    def prohibited(*args, **kwargs):
        raise AssertionError("annotation adapter ran on protected overlap")
    monkeypatch.setattr(qc, "adapt", prohibited)
    spec = {"path": p.name, "coordinate_convention": INCLUSIVE, "annotation": "toy", "rights": "toy",
            "previous_use": "toy", "admission": "audit"}
    keys = {"historical_held": document_keys(row), "validation": set()}
    report, kept, excluded, _ = qc.source_scan(spec, hashlib.sha256(p.read_bytes()).hexdigest(), keys,
                                               {"historical_held": set(), "validation": set()}, {})
    assert not kept and len(excluded) == 1
    assert excluded[0]["annotation_adapter_called"] is False
    assert report["counts"]["protected_annotations_not_parsed"] == 1


def test_source_sha_change_after_census_fails_before_adaptation(tmp_path, monkeypatch):
    p = tmp_path / "source.jsonl"
    p.write_text("{}\n")
    monkeypatch.setattr(qc, "ROOT", tmp_path)
    spec = {"path": p.name, "coordinate_convention": INCLUSIVE, "annotation": "toy", "rights": "toy",
            "previous_use": "toy", "admission": "audit"}
    with pytest.raises(ValueError, match="source changed after census"):
        qc.source_scan(spec, "0" * 64, {}, {}, {})


def test_weak_units_are_only_qc_view_not_pair_gold():
    p = dict(toy(), weak_fact_units=[{"start": 0, "end": 0, "text": "О"}])
    assert qc.qc_view(p)["spans"] == p["weak_fact_units"]
    assert p["spans"] == []


def test_absence_of_exact_donor_hit_cannot_establish_independence():
    p = toy()
    evidence = qc.exposure_for(p, [], {"historical_held": set(), "validation": set()},
                                {"historical_held": set(), "validation": set()})
    assert evidence["historical_v19_candidate_donor_pool"]
    assert not evidence["independence_established"]
