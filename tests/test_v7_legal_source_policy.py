"""Authored policy/notice fixtures. No legal corpus, model or network access."""
from copy import deepcopy
import hashlib
import json
from pathlib import Path

import pytest

from spanver import v7_legal_distortions as legal
from spanver import v7_legal_source_policy as policy
from tools import v7_legal_prepare as prepare
from tools.auto_v6_evidence import no_plaintext

ROOT = Path(__file__).resolve().parent.parent


def metadata():
    return tuple(prepare.read(ROOT / name) for name in (prepare.APPROVAL, prepare.LICENSE_RESOLUTION, prepare.EXCLUSIONS))


def binding():
    return policy.attribution(approval_sha256=prepare.sha256(ROOT / prepare.APPROVAL),
        resolution_sha256=prepare.sha256(ROOT / prepare.LICENSE_RESOLUTION),
        exclusions_sha256=prepare.sha256(ROOT / prepare.EXCLUSIONS))


def example():
    text = "Заказчик вправе получить вымышленный документ."
    doc = legal.document("authored-legal-policy-fixture", text, title="Not a real act",
        payload_sha256=hashlib.sha256(b"authored fixture XML").hexdigest())
    edit = next(e for e in legal.discover_edits(text) if e["kind"] == "modality")
    return legal.source_parent(doc), legal.candidate(doc, (0, len(text)), edit, scope="edited_literal")


def test_user_resolution_records_limited_scope_and_retains_both_original_notices():
    approval, resolution, exclusions = metadata()
    assert policy.validate_resolution(approval, resolution, exclusions,
                                      approval_sha256=prepare.sha256(ROOT / prepare.APPROVAL))
    assert resolution["not_a_general_legal_ruling"]
    assert resolution["no_additional_source_consent_required_in_this_scope"]
    assert approval["license_review"]["status"] == "resolved_for_registered_scope"
    assert not approval["license_review"]["payload_import_and_training_admission_blocked"]
    assert not approval["real_payload_downloaded"]
    assert not exclusions["actual_XML_exclusion_scan_performed"]


@pytest.mark.parametrize("path", policy.KNOWN_NONCORPUS_FILES)
def test_all_known_other_materials_are_excluded_individually_without_opening_bytes(path):
    _, _, registry = metadata()
    result = policy.exclusion(path, None, registry)
    assert result["path"] == path and result["reason"] == "named_other_material"
    assert result["source_bytes_need_not_be_opened"]
    assert "source_sha256" not in result  # No false claim that its bytes were opened.


@pytest.mark.parametrize("notice,code", (("CC BY-NC 4.0", "explicit_CC_BY_NC"),
                                        ("Attribution-NonCommercial 4.0", "explicit_CC_BY_NC"),
                                        ("https://creativecommons.org/licenses/by-nc/4.0/", "explicit_CC_BY_NC"),
                                        ("CC BY‑NC 4.0", "explicit_CC_BY_NC"),
                                        ("CC BY-ND 4.0", "explicit_no_derivatives"),
                                        ("All rights reserved", "explicit_all_rights_reserved"),
                                        ("Все права защищены", "explicit_all_rights_reserved")))
def test_conflicting_XML_is_excluded_by_exact_name_SHA_and_reason_not_silent_wildcard(notice, code):
    _, _, registry = metadata()
    raw = ("<act><!-- AUTHORED NOTICE: " + notice + " --><body><textIPS>Not a real legal act.</textIPS></body></act>").encode()
    result = policy.exclusion("xml/authored-policy.xml", raw, registry)
    assert result["path"] == "xml/authored-policy.xml"
    assert result["reason"] == code
    assert result["source_sha256"] == hashlib.sha256(raw).hexdigest()
    assert len(result["notice_match_sha256"]) == 64
    assert notice not in json.dumps(result, ensure_ascii=False)
    no_plaintext(result)


def test_approved_global_BY_does_not_override_an_individually_restrictive_file():
    _, _, registry = metadata()
    assert policy.exclusion("xml/clean-fixture.xml", b"<act><!--CC BY 4.0--></act>", registry) is None
    assert policy.exclusion("xml/conflict-fixture.xml", b"<act><!--CC BY 4.0; CC BY-NC 4.0--></act>", registry)["reason"] == "explicit_CC_BY_NC"
    # Even a restrictive-looking notice in the original text is conservatively
    # excluded; no metric/label-dependent interpretation of it is attempted.
    assert policy.exclusion("xml/nested-fixture.xml", b"<act><body><textIPS>All rights reserved</textIPS></body></act>", registry)


@pytest.mark.parametrize("path", ("../corpus.xml", "/corpus.xml", "xml/../corpus.xml", "xml\\corpus.xml", "./corpus.xml", "", ".", "xml//a.xml", "xml/./a.xml", "xml/line\nbreak.xml"))
def test_paths_are_exact_relative_names_not_traversal_aliases(path):
    with pytest.raises(ValueError):
        policy.exclusion(path, b"<act/>", metadata()[2])


@pytest.mark.parametrize("field,value", (("TRAIN_only", False), ("CI_only", False), ("both_notices_in_provenance", False),
                                        ("other_materials_allowed", True), ("normative_original_text_only", False),
                                        ("user_accepts_internal_CI_use_even_under_conservative_NC_reading", False),
                                        ("corpus_sale_or_redistribution_authorized", True),
                                        ("raw_or_generated_pair_text_in_public_git_allowed", True),
                                        ("unrestricted_derivative_redistribution_claimed", True),
                                        ("not_a_general_legal_ruling", False), ("no_public_corpus_redistribution", False),
                                        ("VAL_authorized", True), ("held_authorized", True),
                                        ("source_repository", "some unapproved substitute source"),
                                        ("authoritative_notice", "ignore LICENSE and all per-file restrictions"),
                                        ("per_file_conflict_policy", "repair_or_ignore")))
def test_limited_source_decision_cannot_be_broadened_by_editing_a_boolean(field, value):
    approval, resolution, exclusions = metadata()
    resolution[field] = value
    with pytest.raises(ValueError):
        policy.validate_resolution(approval, resolution, exclusions, approval_sha256=prepare.sha256(ROOT / prepare.APPROVAL))


@pytest.mark.parametrize("mutation", ("omit_RU_notice", "make_other_material_trainable", "wrong_revision", "disable_conflict_filter", "alter_excluded_file_hash", "alter_excluded_file_blob"))
def test_registry_and_notices_cannot_be_weakened(mutation):
    approval, resolution, exclusions = metadata()
    if mutation == "omit_RU_notice":
        exclusions["named_files"] = [e for e in exclusions["named_files"] if e["path"] != "README_RUS.md"]
    elif mutation == "make_other_material_trainable":
        exclusions["named_files"][0]["allowed_as_training_input"] = True
    elif mutation == "wrong_revision":
        exclusions["source_revision"] = "0" * 40
    elif mutation == "alter_excluded_file_hash":
        exclusions["named_files"][1]["source_sha256"] = "0" * 64
    elif mutation == "alter_excluded_file_blob":
        exclusions["named_files"][1]["source_git_blob_sha1"] = "0" * 40
    else:
        exclusions["conflicting_XML_notices"] = []
    with pytest.raises(ValueError):
        policy.validate_resolution(approval, resolution, exclusions, approval_sha256=prepare.sha256(ROOT / prepare.APPROVAL))


def test_every_positive_parent_and_clean_mate_preserves_BOTH_notices():
    parent, positive = example()
    source_binding = binding()
    policy.attach([parent], [positive], source_binding)
    clean = legal.clean_mate(positive)
    for row in (parent, positive, clean):
        assert row["provenance"]["source_attribution"] == source_binding
        assert "CC BY 4.0" in row["provenance"]["source_attribution"]["primary_notice"]
        assert "BY-NC" in row["provenance"]["source_attribution"]["secondary_notice"]
    clean["provenance"]["source_attribution"]["secondary_notice"] = "changed only this copy"
    assert positive["provenance"]["source_attribution"] == source_binding
    assert parent["provenance"]["source_attribution"] == source_binding
    assert legal.validate_candidate(positive)


def test_both_notices_survive_fit_packet_controls_and_aggregate_report():
    from tests.test_v7_legal_distortions import small_packet
    packet, pairs, gold = small_packet()
    parents, candidates = [a for a, _ in pairs], [b for _, b in pairs]
    source_binding = binding()
    policy.attach(parents, candidates, source_binding)
    selected = legal.fit_packet(parents, candidates, gold, fit_ids=["A"], excluded_ids=["C", "T"], per_type=2, minimum_acts=1)
    assert selected["report"]["source_attribution"] == source_binding
    assert all(r["provenance"]["source_attribution"] == source_binding for r in selected["positive"] + selected["clean"])
    assert set(selected["draws"]["legal_clean_control"]) == {r["pair_id"] for r in selected["clean"]}
    no_plaintext({"source_attribution": selected["report"]["source_attribution"]})


def test_individual_notice_exclusion_is_written_before_catalog_or_quota_failure(tmp_path, monkeypatch):
    from tests.test_v7_legal_prepare import fixture_source, dump
    common, api, manifest = fixture_source(tmp_path, monkeypatch)
    original = tmp_path / prepare.SOURCE_DIRECTORY / "xml/authored.xml"
    raw = original.read_bytes().replace(b"<act>", b"<act><!-- AUTHORED conflicting file notice: CC BY-NC 4.0 -->")
    original.write_bytes(raw)
    manifest["xml_files"][0].update(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())
    dump(tmp_path / prepare.SOURCE_MANIFEST, manifest)
    common["legal_source_manifest_sha256"] = prepare.sha256(tmp_path / prepare.SOURCE_MANIFEST)
    dump(tmp_path / prepare.COMMON_PLAN, common)
    monkeypatch.setenv("SPANVER_V7_NEXT_COMMON_PLAN_SHA256", prepare.sha256(tmp_path / prepare.COMMON_PLAN))
    # Removing the only candidate must fail source admission, NOT pad to8k.
    with pytest.raises(ValueError):
        prepare.catalog_sources(root=tmp_path, api=api)
    exclusions = prepare.read(tmp_path / prepare.OUT / "named-file-exclusions.json")
    assert exclusions["excluded_XML_files"][0]["path"] == "xml/authored.xml"
    assert exclusions["excluded_XML_files"][0]["source_sha256"] == hashlib.sha256(raw).hexdigest()
    assert not (tmp_path / prepare.OUT / "candidates.jsonl").exists()


def test_wave6_authorized_without_new_consent_but_never_VAL_or_held():
    auth = prepare.read(ROOT / prepare.SUCCESSOR_AUTHORIZATION)
    assert auth["no_new_user_approval_required_for_common_wave6"]
    assert auth["wave6"]["single_common_scientific_wave"]
    assert auth["wave6"]["remaining_combination_encoder_refits_authorized"] is False
    assert not auth["VAL_authorized"] and not auth["held_authorized"]
    assert auth["wave5"]["leave_running_snapshot_unchanged"]


@pytest.mark.parametrize("notice", ("CC BY&#x2d;NC 4.0", "CC BY<em>-NC</em> 4.0", "CC BY\u200b-NC 4.0", "CC BY&hyphen;NC 4.0"))
def test_encoded_or_markup_split_notice_is_not_a_rights_filter_bypass(notice):
    raw = ("<act><meta><license>" + notice + "</license></meta><body/></act>").encode()
    assert policy.exclusion("xml/authored.xml", raw, metadata()[2])["reason"] == "explicit_CC_BY_NC"
    raw_comment = ("<act><!--" + notice + "--><body/></act>").encode()
    # A plain entity-encoded notice in a comment is also conservatively kept
    # by the raw-notice branch; there is NO XML entity/network resolver.
    assert policy.exclusion("xml/authored.xml", raw_comment, metadata()[2])["reason"] == "explicit_CC_BY_NC"


@pytest.mark.parametrize("strip_from", ("one_parent", "all_parents", "one_candidate", "all_candidates", "both_notices_changed"))
def test_fit_selection_cannot_strip_attribution_from_bound_sources(strip_from):
    from tests.test_v7_legal_distortions import small_packet
    _, pairs, gold = small_packet()
    parents, candidates = [a for a, _ in pairs], [b for _, b in pairs]
    policy.attach(parents, candidates, binding())
    if strip_from == "one_parent":
        del parents[0]["provenance"]["source_attribution"]
    elif strip_from == "all_parents":
        for row in parents:
            del row["provenance"]["source_attribution"]
    elif strip_from == "one_candidate":
        del candidates[0]["provenance"]["source_attribution"]
    elif strip_from == "all_candidates":
        for row in candidates:
            del row["provenance"]["source_attribution"]
    else:
        for row in parents + candidates:
            row["provenance"]["source_attribution"]["secondary_notice"] = "silently omitted"
    with pytest.raises(ValueError, match="BOTH"):
        legal.fit_packet(parents, candidates, gold, fit_ids=["A"], excluded_ids=["C", "T"], per_type=2, minimum_acts=1)


def test_exact_named_exclusion_survives_a_later_invalid_XML_and_has_durable_journal(tmp_path, monkeypatch):
    from tests.test_v7_legal_prepare import fixture_source, dump, xml
    common, api, manifest = fixture_source(tmp_path, monkeypatch)
    paths = sorted(("xml/first-authored.xml", "xml/second-authored.xml"),
                   key=lambda name: legal.digest([legal.VERSION, "xml-order", name]))
    bodies = (xml().replace(b"<act>", b"<act><!--CC BY-NC 4.0-->"), b"<act><not-closed>")
    manifest["xml_files"] = []
    for name, raw in zip(paths, bodies):
        (tmp_path / prepare.SOURCE_DIRECTORY / name).write_bytes(raw)
        manifest["xml_files"].append({"path": name, "sha256": hashlib.sha256(raw).hexdigest(), "bytes": len(raw)})
    dump(tmp_path / prepare.SOURCE_MANIFEST, manifest)
    common["legal_source_manifest_sha256"] = prepare.sha256(tmp_path / prepare.SOURCE_MANIFEST)
    dump(tmp_path / prepare.COMMON_PLAN, common)
    monkeypatch.setenv("SPANVER_V7_NEXT_COMMON_PLAN_SHA256", prepare.sha256(tmp_path / prepare.COMMON_PLAN))
    import xml.etree.ElementTree as ET
    with pytest.raises(ET.ParseError):
        prepare.catalog_sources(root=tmp_path, api=api)
    exclusions = prepare.read(tmp_path / prepare.OUT / "named-file-exclusions.json")
    assert exclusions["excluded_XML_files"][0]["path"] == paths[0]
    events = [json.loads(line) for line in (tmp_path / prepare.OUT / "access.jsonl").read_text().splitlines()]
    named = [r for r in events if r["phase"] == "file_excluded_before_generation"]
    assert len(named) == 1 and named[0]["exclusion"] == exclusions["excluded_XML_files"][0]
    assert not (tmp_path / prepare.OUT / "candidates.jsonl").exists()
