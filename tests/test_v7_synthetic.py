"""Small authored fact worlds only; never repository corpora or large generation."""
import copy
import json
import pytest
from spanver import v7_synthetic as s


def test_append_cursor_handles_repetition_unicode_emoji_and_combining_marks():
    out = s.AppendText()
    out.add("📎 Ёлка e\u0301 Ёлка ")
    start = len(out.text)
    out.add("Ёлка", kind="entity", claim_id="second-occurrence")
    assert out.spans == [{"start": start, "end": start + 3, "text": "Ёлка", "type": "entity", "claim_id": "second-occurrence"}]
    assert out.text[start:start + 4] == "Ёлка"
    assert start != len(out.text[:start].encode("utf-8"))


@pytest.mark.parametrize("bad", ["", " ", "\n"])
def test_empty_or_whitespace_label_is_not_an_omitted_fact_span(bad):
    with pytest.raises(ValueError):
        s.AppendText().add(bad, kind="omission")


@pytest.mark.parametrize("seed,index", [(True, 0), (0, False), (-1, 0), (0, -1), (0, 1000001)])
def test_unregistered_world_identity_fails(seed, index):
    with pytest.raises(ValueError):
        s.make_world(seed, index)


@pytest.mark.parametrize("index", [0, 1, 8, 48, 97, 289])
def test_every_authored_world_has_six_same_answer_opposite_context_contrasts(index):
    rows = s.world_pairs(17, index)
    qc = s.validate_collection(rows, expected_worlds=1)
    assert qc["pairs"] == 12 and qc["contrasts"] == 6
    assert qc["dimensions"]["variant"] == {"supported_counterfactual": 6, "unsupported": 6}
    assert qc["structural_and_constructed_truth_QC_pass"]
    assert qc["universal_semantic_zero_noise_proven"] is False
    for arm in s.ARMS:
        wrong, right = [r for r in rows if r["provenance"]["arm"] == arm]
        assert wrong["model_output"] == right["model_output"]
        assert wrong["document_text"] != right["document_text"]
        assert wrong["spans"] and right["spans"] == []
        assert wrong["source_group"] == right["source_group"]
        for span in wrong["spans"]:
            assert span["text"] == wrong["model_output"][span["start"]:span["end"] + 1]


def test_new_generator_is_byte_deterministic_without_global_rng_or_timestamp():
    one = s.canonical(s.world_pairs(8, 11))
    import random
    random.seed(999)
    random.random()
    assert s.canonical(s.world_pairs(8, 11)) == one
    assert b"created_utc" not in one
    assert s.canonical(s.world_pairs(9, 11)) != one


def test_distractor_value_is_not_evidence_for_wrong_subject():
    world = s.make_world(23, 0)
    other_owner = world["records"][world["distractor"]]["owner"]
    assert s.support_status(world["records"], world["distractor"], "owner", other_owner) == "supported"
    assert s.support_status(world["records"], world["focus"], "owner", other_owner) == "contradicted"
    assert s.support_status(world["records"], world["focus"], "extra", "сертификат X") == "unmentioned"
    with pytest.raises(ValueError):
        s.surface("permission", None)


def test_negation_omission_labels_surviving_false_predicate_not_empty_position():
    row = next(r for r in s.world_pairs(31, 2) if r["provenance"]["arm"] == "omission" and not r["clean"])
    p = row["provenance"]
    assert p["omission_operation"] == "delete_negation_and_label_surviving_false_value"
    assert row["spans"][0]["text"] == "разрешено"
    assert row["spans"][0]["type"] == "omission"
    assert row["spans"][0]["end"] >= row["spans"][0]["start"]
    assert "не разрешено" in row["document_text"]


def test_plain_coverage_omissions_do_not_invent_positive_labels_in_supported_twin():
    # All possibilities are authored tiny worlds; no selection by model quality.
    index = next(i for i in range(20) if s.make_world(1, i)["difficulty"] == "minimal")
    row = next(r for r in s.world_pairs(1, index) if r["provenance"]["arm"] == "entity" and r["clean"])
    assert row["provenance"]["coverage_omissions_not_hallucination_spans"]
    assert row["spans"] == [] and row["clean"] is True


def test_multi_error_really_changes_two_or_three_distinct_claims():
    for index in (0, 1):
        row = next(r for r in s.world_pairs(4, index) if r["provenance"]["arm"] == "multi_error" and not r["clean"])
        assert len(row["provenance"]["mutations"]) == len(row["spans"]) == 2 + index % 2
        assert len({r["claim_id"] for r in row["spans"]}) == len(row["spans"])


@pytest.mark.parametrize("tamper", [
    lambda r: r.update(model_output=r["model_output"] + " Дополнительный выдуманный факт."),
    lambda r: r.update(document_text=r["document_text"] + " Другой источник подтверждает ответ."),
    lambda r: r["spans"][0].update(start=-1),
    lambda r: r["spans"][0].update(end=r["spans"][0]["end"] + 1),
    lambda r: r["spans"][0].update(text="другой текст"),
    lambda r: r["spans"][0].update(type="invalid"),
    lambda r: r.update(spans=[], clean=True),
    lambda r: r["provenance"].update(semantic_labels_manually_verified=True),
    lambda r: r.update(source_group="some-other-world"),
    lambda r: r.update(split="val"),
    lambda r: r["provenance"]["answer_claims"][0].update(subject="another subject"),
    lambda r: r["provenance"].update(mutations={}),
])
def test_tampering_fails_without_coordinate_repair_or_silent_relabelling(tamper):
    row = copy.deepcopy(s.world_pairs(8, 0)[0])
    tamper(row)
    with pytest.raises((ValueError, KeyError)):
        s.validate_pair(row)


def test_collection_refuses_missing_counterfactual_duplicate_and_cross_split_world():
    rows = s.world_pairs(1, 0)
    with pytest.raises(ValueError):
        s.validate_collection(rows[:-1])
    with pytest.raises(ValueError):
        s.validate_collection(rows + [copy.deepcopy(rows[0])])
    rows[1]["split"] = "synthetic_dev"
    with pytest.raises(ValueError):
        s.validate_collection(rows)


def test_blind_packet_has_no_expected_labels_or_generator_provenance():
    rows = [r for index in range(8) for r in s.world_pairs(7, index)]
    packet, key = s.sample_packet(rows)
    assert len(packet) == len(key) == 96
    assert all(set(r) == {"review_id", "document_text", "model_output"} for r in packet)
    assert {r["review_id"] for r in packet} == {r["review_id"] for r in key}
    assert len({(r["domain"], r["arm"], r["variant"]) for r in key}) == 96
    assert s.sample_packet(list(reversed(rows))) == (packet, key)
    assert not any('"arm"' in json.dumps(r) or '"clean"' in json.dumps(r) for r in packet)
    with pytest.raises(ValueError):
        s.sample_packet(rows[:-2])


def test_model_input_explicitly_excludes_all_latent_answer_keys_and_supervision():
    row = s.world_pairs(4, 0)[0]
    model = s.model_input(row)
    assert set(model) == {"document_text", "model_output"}
    assert "spans" not in model and "provenance" not in model and "source_group" not in model


@pytest.mark.parametrize("role", ["val", "held", "test", "train_extra"])
def test_generator_cannot_create_contractual_evaluation_roles(role):
    with pytest.raises(ValueError):
        s.world_pairs(2, 0, split=role)
