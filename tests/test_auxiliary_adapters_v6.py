"""Source-like authored records only; no corpus metrics."""
import json
import pytest
from tools.auxiliary_adapters_v6 import (
    AdapterError, adapt, canonical, fact_list, mfava, parse_mfava_annotation,
    ragtruth_en, rufacts, rushallu_csv,
)
from tools.span_coordinates import CoordinateError, EXCLUSIVE, INCLUSIVE


@pytest.mark.parametrize("tag", ["entity", "relation", "invented", "contradictory", "unverifiable", "subjective"])
def test_mfava_all_six_primary_source_error_types_and_one_char(tag):
    r = parse_mfava_annotation(f"А <{tag}>Б</{tag}> В", "А Б В")
    assert len(r) == 1 and (r[0]["start"], r[0]["end"]) == (2, 2)
    assert r[0]["type"] == tag and r[0]["text"] == "Б"


def test_mfava_repeated_substring_uses_tag_position_not_first_occurrence():
    answer = "слово и слово"
    spans = parse_mfava_annotation("слово и <entity>слово</entity>", answer)
    assert spans[0]["start"] == 8 and spans[0]["end"] == len(answer) - 1


def test_mfava_whitespace_in_tag_is_preserved():
    assert parse_mfava_annotation("<entity> а </entity>", " а ")[0]["text"] == " а "


@pytest.mark.parametrize("markup,answer", [
    ("<entity>А</relation>", "А"), ("<entity>А", "А"),
    ("А</entity>", "А"), ("<bogus>А</bogus>", "А"),
    ("<entity></entity>", ""), ("<entity>а</entity> б", "а  б"),
    ("<entity>а\u00a0б</entity>", "а б"),
])
def test_mfava_no_silent_relocation_normalization_or_unbalanced_markup(markup, answer):
    with pytest.raises(AdapterError):
        parse_mfava_annotation(markup, answer)


def test_mfava_no_error_is_not_lost():
    assert parse_mfava_annotation("Чистый ответ", "Чистый ответ") == []


def rf():
    return {"idx": 4, "evidence": "Исходный факт", "claim": "Новый факт", "label": 1,
            "evidence_facts": {"0": {"range": [0, 8], "span": "Исходный"}},
            "claim_facts": {"0": {"range": [0, 5], "span": "Новый"}}}


def test_rufacts_fact_units_are_not_boundary_gold():
    r = rufacts(rf(), 0, "Dataset/RuFacts/toy.json")
    assert r["spans"] == []
    assert r["weak_pair_label"] == 1 and "NOT_boundary_gold" in r["supervision_role"]
    assert r["weak_fact_units"][0]["end"] == 4
    assert r["weak_evidence_fact_units"][0]["end"] == 7
    assert r["source_coordinate_convention"] == EXCLUSIVE


def test_rufacts_serialized_facts_use_same_strict_converter():
    r = rf()
    r["claim_facts"] = json.dumps(r["claim_facts"])
    assert rufacts(r, 0, "toy")["weak_fact_units"][0]["text"] == "Новый"


def test_rufacts_invalid_ranges_are_not_clipped():
    r = rf()
    r["claim_facts"]["0"]["range"][1] = 999
    with pytest.raises(AdapterError, match="coordinate"):
        rufacts(r, 0, "toy")


def test_rufacts_invalid_fact_strings_are_not_invented_empty_gold():
    with pytest.raises(AdapterError):
        fact_list("не JSON")


def test_ragtruth_missing_source_text_is_disclosed_not_certified():
    p = {"pair_id": "toy", "document_text": "Документ", "model_output": "Ответ",
         "spans": [{"start": 0, "end": 4, "type": "Evident Conflict"}]}
    r = canonical(p, 0, "toy", weak=True)
    assert r["spans"][0]["text"] == "Ответ"
    assert not r["spans"][0]["original_annotation_text_present"]
    assert r["spans"][0]["type"] == "contradiction" and "NOT human" in r["label_origin"]


def test_unverified_mt_pair_not_relabelled_clean():
    p = {"document_text": "Документ", "model_output": "Ответ", "spans": [{"verified": False}]}
    with pytest.raises(AdapterError, match="entire pair"):
        canonical(p, 0, "toy", weak=True)


def test_english_ragtruth_source_join_and_exclusive_text_end():
    r = ragtruth_en({"id": "1", "source_id": "2", "response": "X",
                     "labels": [{"start": 0, "end": 1, "text": "X", "label_type": "Evident Conflict"}]},
                    0, {"2": {"source_info": "Context"}})
    assert r["spans"][0]["end"] == 0
    assert "English" in r["supervision_role"]
    with pytest.raises(AdapterError):
        ragtruth_en({"id": "1", "source_id": "missing"}, 0, {})


def test_original_en_explicit_end_exclusive_key():
    p = {"document_text": "D", "model_output": "AB",
         "spans": [{"start": 0, "end_exclusive": 2, "text": "AB"}]}
    assert canonical(p, 0, "toy", source_convention=EXCLUSIVE)["spans"][0]["end"] == 1


def test_csv_ambiguous_human_substring_requires_arbitration_not_find_first():
    p = {"joined_reference": "Документ", "model_output": "А А",
         "answer": json.dumps([{"span": "А", "type": "entity"}])}
    with pytest.raises(AdapterError, match="ambiguous"):
        rushallu_csv(p, 0, "sberquad-rag.csv")


def test_ruscifact_explicit_fields_mapped_after_census():
    p = adapt({"ru_abstract": "Реферат", "ruscifact": "Утверждение", "label": 1}, 0,
              {"path": "Dataset/5_ruscifact/toy.parquet", "coordinate_convention": "none_pair_classification"})
    assert p["document_text"] == "Реферат" and p["model_output"] == "Утверждение"
    assert p["spans"] == [] and p["supervision_role"] == "NO_hallucination_boundary_labels"
