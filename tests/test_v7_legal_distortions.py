"""Authored miniature legal-looking fixtures, NOT real laws or corpus samples."""
from copy import deepcopy
from collections import Counter
import math
import re

import pytest

from spanver import v7_legal_distortions as g
from spanver.v7_inputs import digest
from spanver.v7_span_style import length_statistics
from tools.data_quality import inspect_strict, text_hash

# Deliberately fictional source units, never fetched from a legal corpus.
UNITS = {
    "day_basis": "Орган вымышленного округа рассматривает специальное обращение заявителя в течение пяти рабочих дней после получения полного комплекта документов.",
    "bound_quantifier": "Участник вымышленной процедуры представляет в условную комиссию не менее пяти подписанных экземпляров документа для подтверждения принятого решения.",
    "relative_time": "Заявитель вымышленного округа представляет специальное уведомление до подписания итогового акта о принятии полного комплекта представленных им документов.",
    "modality": "Заказчик вправе запросить дополнительные сведения у заявителя вымышленного округа для проверки условий исполнения принятого в процедуре решения.",
    "exception_omission": "Участник вымышленного округа представляет в условную комиссию подписанные экземпляры специального документа для подтверждения принятого решения, за исключением особых случаев.",
    "deadline": "Орган вымышленного округа рассматривает специальное обращение заявителя в течение 15 дней после получения полного комплекта представленных им документов.",
    "article_reference": "Орган вымышленного округа рассматривает специальное обращение заявителя на основании статьи 15 условного положения после получения полного комплекта документов.",
    "amount": "Орган вымышленного округа устанавливает для специальной процедуры фиксированный сбор в размере 500 рублей после принятия условной комиссией итогового решения.",
}


def doc(text, ident="authored-source", family=None):
    return g.document(ident, text, title="Искусственная unit-fixture, не правовой акт",
                      payload_sha256=text_hash("authored packet " + ident), family_id=family)


def make(kind, index=0, *, scope="source_unit"):
    # Distinct contexts/clean mates even when several variants share a kind.
    text = f"Положение макета {index}: " + UNITS[kind]
    source = doc(text, f"authored-{kind}-{index}")
    edit = next(e for e in g.discover_edits(text) if e["kind"] == kind)
    return g.source_parent(source), g.candidate(source, (0, len(text)), edit, scope=scope)


def gold_row(ident, words=17, *, source_sha=None, source_id=None):
    spans, parts, cursor = [], [], 0
    for length in words if isinstance(words, list) else [words]:
        if parts:
            parts.append("\n\n")
            cursor += 2
        fragment = " ".join(f"фиктивное{i}" for i in range(length))
        spans.append({"start": cursor, "end": cursor + len(fragment) - 1, "text": fragment, "type": "contradiction"})
        parts.append(fragment)
        cursor += len(fragment)
    row = {"pair_id": ident, "split": "train", "doc_id": source_id or "doc-" + ident,
           "doc_ids": [source_id or "doc-" + ident], "document_text": "искусственный gold документ " + ident,
           "model_output": "".join(parts), "spans": spans, "clean": False}
    if source_sha:
        row["source_document_sha256"] = source_sha
    return row


def small_packet(per_type=2):
    pairs = [make(kind, i) for kind in g.KINDS for i in range(per_type)]
    # This authored reference contains both fixture length bins. An all17-word
    # target would be infeasible for >20-word units; test that rejection below.
    lengths = [len(r["spans"][0]["text"].split()) for _, r in pairs]
    gold = [gold_row("A", words=lengths), gold_row("C"), gold_row("T")]
    packet = g.fit_packet([p for p, _ in pairs], [r for _, r in pairs], gold,
                          fit_ids=["A"], excluded_ids=["C", "T"], per_type=per_type,
                          minimum_acts=1, max_tv=.05)
    return packet, pairs, gold


@pytest.mark.parametrize("kind", g.KINDS)
def test_all_registered_distortions_have_generator_known_exact_quote_geometry(kind):
    parent, row = make(kind)
    assert g.validate_candidate(row)
    p = row["provenance"]
    span = row["spans"][0]
    assert row["model_output"][span["start"]:span["end"] + 1] == span["text"]
    assert span["distortion_type"] == kind
    assert span["type"] == g.SPAN_TYPES[kind]
    assert p["exact_quotation_mismatch_known_by_construction"]
    assert not p["free_standing_legal_proposition_truth_proven"]
    assert not p["human_semantic_review_completed"]
    assert parent["source_only_NOT_a_training_example"]
    mate = g.clean_mate(row)
    assert mate["model_output"] == g.PREFIX + row["document_text"] + g.SUFFIX
    assert mate["clean"] and mate["spans"] == []
    assert inspect_strict([row, mate])["ok"]


@pytest.mark.parametrize("kind", ("deadline", "amount", "article_reference"))
def test_quantity_phrase_is_explicit_bounded_unit_not_arbitrary_word_padding(kind):
    _, row = make(kind, scope="quantity_phrase")
    assert g.validate_candidate(row)
    span = row["spans"][0]
    a, b = row["provenance"]["answer_edit_start"], row["provenance"]["answer_edit_end_exclusive"]
    assert span["start"] <= a < b <= span["end"] + 1
    assert len(span["text"].split()) >= 2


@pytest.mark.parametrize("kind", tuple(k for k in g.KINDS if k != "exception_omission"))
def test_minimal_spans_are_inserted_characters_only(kind):
    _, row = make(kind, scope="edited_literal")
    p, span = row["provenance"], row["spans"][0]
    assert span["text"] == p["edit"]["replacement"]
    assert span["start"] == p["answer_edit_start"]
    assert span["end"] + 1 == p["answer_edit_end_exclusive"]


def test_omission_has_deleted_source_range_but_labels_surviving_nonempty_quotation():
    _, row = make("exception_omission")
    p, span = row["provenance"], row["spans"][0]
    assert p["source_edit_start"] < p["source_edit_end_exclusive"]
    assert p["answer_edit_start"] == p["answer_edit_end_exclusive"]
    assert span["start"] < span["end"]
    assert "за исключением" not in row["model_output"]
    assert span["text"] == row["model_output"][len(g.PREFIX):-len(g.SUFFIX)]
    with pytest.raises(ValueError, match="surviving"):
        make("exception_omission", scope="edited_literal")


def test_conditional_qualification_omission_and_prefix_only_exception_guard():
    text = "Вымышленный орган принимает документы, если иное не установлено условным положением."
    edits = g.discover_edits(text)
    assert any(e["kind"] == "exception_omission" for e in edits)
    assert not any(e["kind"] == "exception_omission" for e in g.discover_edits("За исключением особых случаев."))
    assert not any(e["kind"] == "exception_omission" for e in g.discover_edits("Орган принимает документы, за исключением случаев, установленных условным положением."))


def test_nested_commas_and_amendment_instructions_are_not_guessed_or_semantically_repaired():
    text = 'Слова «вправе» заменить словами «обязан».'
    assert not g.source_units(text)
    assert not g.source_units("Заказчик вправе\nполучить документ")
    assert not g.source_units("Заказчик вправе " + "слово " * g.MAX_UNIT_CHARS + ".")


@pytest.mark.parametrize("text", ("Орган не допускается к процедуре.", "Заказчик не вправе менять условие.",
                                "Рабочий год определяет цикл процедуры.", "В документе имеется до сотни условных букв."))
def test_negative_or_non_day_non_temporal_contexts_do_not_get_blind_edits(text):
    assert not g.discover_edits(text)


def test_weaker_modality_is_only_known_false_in_explicit_verbatim_task_never_as_legal_entailment():
    text = "Заказчик обязан представить условный документ."
    source = doc(text)
    e = next(e for e in g.discover_edits(text) if e["kind"] == "modality")
    assert e["replacement"] == "вправе"
    row = g.candidate(source, (0, len(text)), e, scope="edited_literal")
    assert row["provenance"]["truth_scope"] == g.TRUTH_SCOPE
    row["model_output"] = row["model_output"].removeprefix(g.PREFIX).removesuffix(g.SUFFIX)
    with pytest.raises(ValueError, match="verbatim"):
        g.validate_candidate(row)


def test_unicode_repetition_and_coordinates_are_not_first_occurrence_find():
    text = "😀 Заказчик вправе получить документ, а оператор вправе запросить копию."
    source = doc(text)
    edits = [e for e in g.discover_edits(text) if e["kind"] == "modality"]
    assert len(edits) == 2
    row = g.candidate(source, (0, len(text)), edits[1], scope="edited_literal")
    assert row["spans"][0]["start"] > len(g.PREFIX + text[:edits[0]["start"]])
    assert "Заказчик вправе" in row["model_output"]
    assert "оператор обязан" in row["model_output"]
    assert g.validate_candidate(row)


@pytest.mark.parametrize("n", (1, 2, 3, 4, 5, 10, 11, 12, 14, 15, 20, 21, 22, 25, 99, 100, 111, 121, 1000))
def test_numeric_substitution_preserves_agreement_class_without_noops(n):
    other = int(g._other_number(str(n)))
    assert other != n and other > 0
    assert g._number_class(other) == g._number_class(n)


def test_grouped_amount_spacing_preserved_and_arbitrary_identifier_not_changed():
    text = "Условный сбор составляет 10\u00a0000 рублей."
    e = next(e for e in g.discover_edits(text) if e["kind"] == "amount")
    assert "\u00a0" in e["replacement"]
    assert not any(e["kind"] == "amount" for e in g.discover_edits("Идентификатор AB1500 рублей указан ошибочно."))
    assert not any(e["kind"] == "deadline" for e in g.discover_edits("Справочная метка 15 дней размещена отдельно."))


@pytest.mark.parametrize("field", ("task_frame_may_be_removed", "human_semantic_review_completed", "free_standing_legal_proposition_truth_proven"))
def test_no_truth_or_human_review_claim_can_be_upgraded_by_changing_metadata(field):
    _, row = make("modality")
    row["provenance"][field] = True
    with pytest.raises(ValueError):
        g.validate_candidate(row)


@pytest.mark.parametrize("mutation", ("label_coordinate", "label_type", "edit_anchor", "source_hash", "body"))
def test_label_edit_or_text_tampering_fails_closed(mutation):
    _, row = make("amount")
    if mutation == "label_coordinate":
        row["spans"][0]["end"] -= 1
    elif mutation == "label_type":
        row["spans"][0]["distortion_type"] = "modality"
    elif mutation == "edit_anchor":
        row["provenance"]["answer_edit_start"] += 1
    elif mutation == "source_hash":
        row["provenance"]["source_unit_sha256"] = "0" * 64
    else:
        row["model_output"] += " Лишнее утверждение."
    with pytest.raises(ValueError):
        g.validate_candidate(row)


def test_catalog_is_deterministic_label_free_capped_and_deduplicates_clean_mates():
    text = "\n\n".join(f"Макет {i}: " + UNITS["amount"] for i in range(20))
    first = doc(text, "source-one")
    parents, pool, report = g.catalog([first])
    assert len(pool) == g.MAX_CANDIDATES_PER_ACT
    assert g.catalog([first]) == (parents, pool, report)
    assert not report["gold_used_for_catalog"] and report["annotation_scopes_frozen_before_gold"]
    duplicate = doc(text, "source-two")
    _, both, dup_report = g.catalog([duplicate, first])
    assert len({pair["model_output"] for pair in (g.clean_mate(r) for r in both)}) == len(both)
    assert dup_report["pre_gold_filter_counts"].get("normalized_source_unit_duplicate", 0) > 0
    with pytest.raises(ValueError, match="unique source"):
        g.catalog([first, first])


def test_type_and_own_A_histogram_balance_and_separate_schedule_controls():
    packet, _, _ = small_packet()
    report = packet["report"]
    assert report["positive_type_counts"] == {k: 2 for k in g.KINDS}
    assert report["distorted_pairs"] == report["paired_clean_pairs"] == 16
    assert report["annotation_vs_own_A"]["histogram_total_variation"] == 0
    assert report["actual_inserted_edit_lengths"]["bins"]["0"] == 2
    assert report["edit_histogram_is_NOT_annotation_histogram"]
    assert not report["human_semantic_review_completed"]
    assert not report["dataset_admitted_for_training"]
    assert set(map(len, packet["draws"].values())) == {32}
    assert set(packet["draws"]["gold_repeat_control"]) == {"A"}
    assert not report["controls"]["equal_token_or_window_counts_claimed"]
    assert inspect_strict(packet["positive"] + packet["clean"])["ok"]
    assert all("A" in r["source_pair_ids"] and "C" not in r["source_pair_ids"] and "T" not in r["source_pair_ids"]
               for r in packet["positive"] + packet["clean"])


def test_C_T_labels_never_fit_profile_and_input_order_is_irrelevant_for_selection():
    packet, pairs, gold = small_packet()
    gold[1]["spans"] = []
    gold[1]["clean"] = True
    gold[2]["model_output"] = "новый искусственный T ответ"
    gold[2]["spans"] = []
    gold[2]["clean"] = True
    other = g.fit_packet([p for p, _ in reversed(pairs)], [r for _, r in reversed(pairs)], gold,
                         fit_ids=["A"], excluded_ids=["C", "T"], per_type=2, minimum_acts=1)
    assert other["positive"] == packet["positive"]
    assert other["report"]["own_A_profile"] == packet["report"]["own_A_profile"]
    with pytest.raises(ValueError, match="unchanged own-A"):
        g.own_a_profile(gold, ["A", "C"], ["C", "T"])


def test_known_excluded_source_ancestor_is_removed_before_any_length_or_type_selection():
    _, pairs, gold = small_packet()
    gold[2]["source_document_sha256"] = pairs[0][1]["source_document_sha256"]
    with pytest.raises(ValueError, match="infeasible"):
        g.fit_packet([p for p, _ in pairs], [r for _, r in pairs], gold,
                     fit_ids=["A"], excluded_ids=["C", "T"], per_type=2, minimum_acts=1)


def test_empty_or_unknown_transitive_ancestors_and_C_in_fit_fail_closed():
    _, pairs, gold = small_packet()
    pool = [r for _, r in pairs]
    pool[0] = deepcopy(pool[0])
    pool[0]["source_pair_ids"].append("unknown-original-act")
    with pytest.raises(ValueError, match="ancestor absent"):
        g.fit_packet([p for p, _ in pairs], pool, gold, fit_ids=["A"], excluded_ids=["C", "T"], per_type=2, minimum_acts=1)
    with pytest.raises(ValueError, match="nonempty"):
        g.own_a_profile(gold, [], ["C", "T"])


def test_no_histogram_padding_relabelling_or_hidden_TV_waiver_when_infeasible():
    _, pairs, gold = small_packet()
    short = gold_row("A", words=1)
    with pytest.raises(ValueError, match="infeasible"):
        g.fit_packet([p for p, _ in pairs], [r for _, r in pairs], [short, *gold[1:]],
                     fit_ids=["A"], excluded_ids=["C", "T"], per_type=2, minimum_acts=1)
    # Every original candidate and its preassigned label stays unchanged.
    assert all(r["provenance"]["annotation_scope"] == "source_unit" for _, r in pairs)


def test_integral_flow_reassigns_earlier_type_instead_of_failing_greedily():
    names = [name for name, _, _ in g.BINS]
    quotas = {name: 0 for name in names}
    quotas.update({"1": 1, "11-20": 7})
    capacities = {(kind, "11-20"): 1 for kind in g.KINDS}
    capacities[g.KINDS[0], "1"] = 1
    chosen = g._balanced_cell_counts(capacities, quotas, 1)
    assert chosen[g.KINDS[0], "1"] == 1
    assert sum(chosen.values()) == 8
    assert all(sum(chosen[k, name] for name in names) == 1 for k in g.KINDS)


def test_largest_remainder_quota_count_and_quantization_TV():
    stats = length_statistics([1, 2, 3, 8, 18, 28, 48, 100, 200])
    quotas = g.integer_quotas(stats, 8000)
    assert sum(quotas.values()) == 8000 and set(quotas) == {b[0] for b in g.BINS}
    assert sum(abs(quotas[k] / 8000 - stats["bins"][k] / 9) for k in quotas) / 2 < .001
    with pytest.raises(ValueError):
        g.integer_quotas(length_statistics([0, 1]), 8)


@pytest.mark.parametrize("kw", ({"per_type": 0}, {"max_tv": math.nan}, {"minimum_acts": 0}, {"minimum_acts": 1000}))
def test_invalid_or_unmet_registered_constraints_cannot_be_waived(kw):
    _, pairs, gold = small_packet()
    params = {"per_type": 2, "minimum_acts": 1, **kw}
    with pytest.raises(ValueError):
        g.fit_packet([p for p, _ in pairs], [r for _, r in pairs], gold,
                     fit_ids=["A"], excluded_ids=["C", "T"], **params)


def test_review_is_blind_balanced_and_does_not_claim_human_review():
    packet, _, _ = small_packet()
    blind, key = g.review_packet(packet, contrasts_per_type=2)
    assert len(blind) == len(key) == 32
    assert Counter((r["distortion_type"], r["clean"]) for r in key) == Counter({(k, state): 2 for k in g.KINDS for state in (False, True)})
    assert all(set(r) == {"review_id", "document_text", "model_output"} for r in blind)
    with pytest.raises(ValueError, match="exact balanced review quota"):
        g.review_packet(packet, contrasts_per_type=3)
    assert not packet["report"]["human_semantic_review_completed"]


def oof_arm(tp=15, fp=25, token_fp=30):
    folds = []
    for outer in range(5):
        positives = 45 if outer == 0 else 42
        folds.append({"outer": outer, "pairs": 111 if outer == 0 else 110,
                      "spanTP": tp, "spanFP": fp, "spanFN": positives - tp,
                      "tokenTP": 40, "tokenFN": 60, "tokenFP": token_fp, "tokenTN": 100 - token_fp})
    return {"primary_C_budget": .40, "policy_selected_on": "own-C", "completed_folds": list(range(5)),
            "outer_targets_sha256": digest("authored original outer identities"),
            "raw_evidence_manifest_sha256": digest(["authored fake evidence", tp, fp, token_fp]),
            "unrestricted_or_T_selected_fallback": False, "folds": folds}


def oof_arms():
    return {"legal": oof_arm(20, 20), **{name: oof_arm() for name in g.OOF_COMPARATORS}}


def test_positive_OOF_gain_is_necessary_not_admission_or_VAL_authority():
    result = g.compare_primary_oof(oof_arms())
    assert result["OOF_gain_necessary_condition_pass"]
    assert result["strictly_above_0_372"] and result["above_0_45"]
    assert not result["configuration_admitted"] and not result["VAL_authorized"] and not result["held_authorized"]


@pytest.mark.parametrize("token_fp,expected", ((40, True), (41, False)))
def test_actual_FPR_not_just_calibration_budget_controls_eligibility(token_fp, expected):
    arms = oof_arms()
    arms["legal"] = oof_arm(20, 20, token_fp)
    assert g.compare_primary_oof(arms)["OOF_gain_necessary_condition_pass"] is expected


def test_tie_or_losing_to_either_matched_control_rejects_legal_gain():
    arms = oof_arms()
    arms["legal_clean_control"] = deepcopy(arms["legal"])
    assert not g.compare_primary_oof(arms)["OOF_gain_necessary_condition_pass"]


@pytest.mark.parametrize("mutation", ("partial", "retuned_budget", "T_fallback", "different_targets", "different_denominator", "missing_control", "missing_matrix_digest", "wrong_gold_count"))
def test_partial_or_unpaired_OOF_never_admits_a_legal_arm(mutation):
    arms = oof_arms()
    if mutation == "partial":
        arms["legal"]["completed_folds"] = [0, 1, 2, 3]
    elif mutation == "retuned_budget":
        arms["legal"]["primary_C_budget"] = .38
    elif mutation == "T_fallback":
        arms["legal"]["unrestricted_or_T_selected_fallback"] = True
    elif mutation == "different_targets":
        arms["gold_repeat_control"]["outer_targets_sha256"] = "a" * 64
    elif mutation == "different_denominator":
        arms["legal_clean_control"]["folds"][0]["tokenTN"] += 1
    elif mutation == "missing_control":
        del arms["no_legal_frozen"]
    elif mutation == "missing_matrix_digest":
        del arms["legal"]["raw_evidence_manifest_sha256"]
    else:
        arms["legal"]["folds"][0]["spanFN"] -= 1
    with pytest.raises(ValueError):
        g.compare_primary_oof(arms)


def test_multiple_files_of_one_act_cannot_evade_family_cap_or_diversity():
    text = "\n\n".join(f"Макет {i}: " + UNITS["amount"] for i in range(12))
    documents = [doc(text + "\n\n" + UNITS["modality"], "first", "same-legal-act"),
                 doc(text + "\n\n" + UNITS["deadline"], "second", "same-legal-act")]
    _, candidates, report = g.catalog(documents)
    assert len(candidates) <= g.MAX_CANDIDATES_PER_ACT
    assert len({r["source_group"] for r in candidates}) == 1
    assert report["pre_gold_filter_counts"]["fixed_per_act_cap"] > 0


def test_control_actual_FPR_overshoot_does_not_prove_a_valid_paired_gain():
    arms = oof_arms()
    arms["gold_repeat_control"] = oof_arm(15, 25, 41)
    assert not g.compare_primary_oof(arms)["OOF_gain_necessary_condition_pass"]


@pytest.mark.parametrize("field,value", (("split", "val"), ("pair_id", "arbitrary-edit-not-bound"),
                                        ("source_document_sha256", "not-SHA256")))
def test_candidate_role_and_source_identity_cannot_be_silently_changed(field, value):
    _, row = make("amount")
    row[field] = value
    with pytest.raises(ValueError):
        g.validate_candidate(row)
