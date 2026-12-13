"""Authored source/CI identity fixtures only. NO real legal text/network/model."""
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import shutil

import pytest

from spanver import v7_legal_distortions as legal
from tools import v7_legal_prepare as p

ROOT = Path(__file__).resolve().parent.parent
PREDECESSOR = 48683635483
PREDECESSOR_SHA = "989ae52a186e0f5e4ab06dcc39af4aafca999314"


def dump(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2) + "\n")


def xml(*, widely="1", body="Вымышленный орган рассматривает условную заявку в течение 15 дней.", stable=True):
    # Not a quotation from any real legal source.
    number = '<docNumberIPS val="FIXTURE-42" />' if stable else ""
    return (f'''<?xml version="1.0" encoding="utf-8"?>
<act><meta><identification>
<pravogovruNd val="MUTABLE-FIXTURE" />
<issuedByIPS val="Вымышленный орган unit-test" />
<docdateIPS val="01.02.2003" />{number}
<headingIPS>Искусственный пример, не правовой акт</headingIPS>
<is_widely_used val="{widely}" />
</identification></meta><body><textIPS>{body}</textIPS>
<taggedTextIPS>IGNORE_THIS_NOT_ORIGINAL_BODY</taggedTextIPS></body></act>''').encode()


def ci(monkeypatch):
    for k, v in {"GITHUB_ACTIONS": "true", "GITHUB_EVENT_NAME": "workflow_dispatch", "GITHUB_RUN_ATTEMPT": "1",
                 "GITHUB_REPOSITORY": p.REPOSITORY, "GITHUB_REF": "refs/heads/" + p.BRANCH,
                 "GITHUB_RUN_ID": "101", "GITHUB_SHA": "a" * 40, "SPANVER_SOURCE_SHA": "a" * 40,
                 "SPANVER_ACCEPTANCE": "1", "SPANVER_V7_NEXT_COMMON_STAGE": "legal-catalog"}.items():
        monkeypatch.setenv(k, v)


def closure_report():
    return {"schema": "v7-wave5-close-OOF-v1", "complete_wave5": True, "base_full5004_complete": True,
            "missing": [], "all_pass": True, "VAL_authorized": False, "VAL_opened": False, "held_opened": False,
            "provenance": {"run_id": str(PREDECESSOR), "sha": PREDECESSOR_SHA, "run_attempt": "1"},
            "summaries": [{"lane": lane, "complete_five_fold_OOF": True, "completed_folds": list(range(5)),
                           "OOF_pairs": 551, "OOF_spans": 213} for lane in sorted(p.REQUIRED_WAVE5_LANES)]}


def fixture_scope(tmp_path, monkeypatch):
    """A simulated future common plan, NEVER written into the repository."""
    ci(monkeypatch)
    for name in p.REQUIRED_PINS | {p.PLAN}:
        dest = tmp_path / name
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / name, dest)
    closure = "docs/authored-wave5-closure.json"
    dump(tmp_path / closure, closure_report())
    # Use the actual project scope METADATA, not a fake substitute license.
    # Everything called a source payload below remains authored XML fixtures.
    common = {"schema": "v7-next-common-wave-plan-v1", "registration": "v7-next-common-authored", "workflow": p.WORKFLOW,
              "execution_sealed": True,
              "files_sha256": {"data/protected_fingerprints.json": p.sha256(tmp_path / "data/protected_fingerprints.json")},
              "legal_amendment_sha256": p.sha256(tmp_path / p.PLAN), "legal_truth_scope": legal.TRUTH_SCOPE,
              "wave6_authorization_sha256": p.sha256(tmp_path / p.SUCCESSOR_AUTHORIZATION),
              "standalone_legal_run": False, "FULL5_required": True, "legal_controls": list(legal.OOF_COMPARATORS),
              "matched_schedule_binding_sha256": legal.digest("AUTHORED MATCHED SCHEDULE, NO REAL FIT"),
              "VAL_authorized": False, "held_authorized": False, "release_authorized": False,
              "legal_license_resolution_sha256": p.sha256(tmp_path / p.LICENSE_RESOLUTION),
              "wave5_closure": {"report_path": closure, "report_sha256": p.sha256(tmp_path / closure),
                                "run_id": PREDECESSOR, "head_sha": PREDECESSOR_SHA},
              "legal_source_manifest_sha256": "0" * 64}
    dump(tmp_path / p.COMMON_PLAN, common)
    monkeypatch.setenv("SPANVER_V7_NEXT_COMMON_PLAN_SHA256", p.sha256(tmp_path / p.COMMON_PLAN))
    def api(path):
        if path == "actions/runs/" + str(PREDECESSOR):
            return {"id": PREDECESSOR, "status": "completed", "head_branch": p.BRANCH, "head_sha": PREDECESSOR_SHA,
                    "run_attempt": 1, "event": "workflow_dispatch",
                    "conclusion": "failure"}  # AUTHORED fixture, NOT an observation of the actual run.
        if path == "actions/runs/101":
            return {"id": 101, "path": p.WORKFLOW, "head_sha": "a" * 40, "head_branch": p.BRANCH,
                    "run_attempt": 1, "event": "workflow_dispatch", "display_title": "V7 next common wave / v7-next-common-authored"}
        if path.startswith("actions/workflows/"):
            return {"total_count": 1, "workflow_runs": [{"id": 101, "head_branch": p.BRANCH,
                    "display_title": "V7 next common wave / v7-next-common-authored"}]}
        raise AssertionError("no other API/network path is allowed in this authored fixture: " + path)
    return common, api


def fixture_source(tmp_path, monkeypatch):
    common, api = fixture_scope(tmp_path, monkeypatch)
    raw = xml()
    source = tmp_path / p.SOURCE_DIRECTORY / "xml/authored.xml"
    source.parent.mkdir(parents=True, exist_ok=True)
    source.write_bytes(raw)
    approval = p.read(tmp_path / p.APPROVAL)
    manifest = {"schema": "v7-ruslawod-original-source-packet-v1", "source_repository": "irlcode/RusLawOD",
                "source_revision": approval["source_revision"], "source_approval_sha256": p.sha256(tmp_path / p.APPROVAL),
                "legal_license_resolution_sha256": common["legal_license_resolution_sha256"],
                "upstream_lite_volumes_sha256": {name: legal.digest(["AUTHORED VOLUME", name]) for name in approval["upstream_payload_manifest"]["lite_volume_md5"]},
                "xml_files": [{"path": "xml/authored.xml", "sha256": hashlib.sha256(raw).hexdigest(), "bytes": len(raw)}]}
    dump(tmp_path / p.SOURCE_MANIFEST, manifest)
    common["legal_source_manifest_sha256"] = p.sha256(tmp_path / p.SOURCE_MANIFEST)
    dump(tmp_path / p.COMMON_PLAN, common)
    monkeypatch.setenv("SPANVER_V7_NEXT_COMMON_PLAN_SHA256", p.sha256(tmp_path / p.COMMON_PLAN))
    return common, api, manifest


def test_no_local_flag_or_ci_looking_bool_grants_corpus_access(monkeypatch, tmp_path):
    monkeypatch.delenv("GITHUB_ACTIONS", raising=False)
    monkeypatch.setenv("SPANVER_ALLOW_LOCAL_LEGAL", "1")
    monkeypatch.setenv("SPANVER_ACCEPTANCE", "1")
    monkeypatch.setattr(p, "checked_plan", lambda **kw: (_ for _ in ()).throw(AssertionError("must fail before reading plan/payload")))
    with pytest.raises(ValueError, match="manual CI"):
        p.catalog_sources(root=tmp_path)
    assert not (tmp_path / p.OUT).exists()


@pytest.mark.parametrize("field,value", (("GITHUB_RUN_ATTEMPT", "2"), ("GITHUB_EVENT_NAME", "push"),
                                        ("GITHUB_REF", "refs/heads/main"), ("SPANVER_SOURCE_SHA", "wrong"),
                                        ("SPANVER_V7_NEXT_COMMON_STAGE", "legal-only"), ("SPANVER_ACCEPTANCE", "0")))
def test_ci_identity_scope_rejects_retries_wrong_branches_or_standalone_stages(monkeypatch, field, value):
    ci(monkeypatch)
    monkeypatch.setenv(field, value)
    with pytest.raises(ValueError):
        p.context()


def test_real_repository_amendment_and_approval_are_inert_and_source_pinned():
    plan = p.checked_plan()
    assert plan["parameters"]["distorted_pairs"] == 8000
    assert plan["parameters"]["paired_clean_pairs"] == 8000
    assert set(plan["files_sha256"]) == p.REQUIRED_PINS
    assert plan["truth_scope"] == legal.TRUTH_SCOPE
    approval = p.read(ROOT / p.APPROVAL)
    assert approval["user_selected_source"] == "irlcode/RusLawOD"
    assert not approval["license_review"]["payload_import_and_training_admission_blocked"]
    assert not approval["real_payload_downloaded"]
    assert not (ROOT / p.COMMON_PLAN).exists()
    assert (ROOT / p.LICENSE_RESOLUTION).is_file()
    assert p.read(ROOT / p.SUCCESSOR_AUTHORIZATION)["no_new_user_approval_required_for_common_wave6"]
    assert not (ROOT / p.WORKFLOW).exists()


def test_wave5_current_and_original_numerical_pins_are_not_modified_by_amendment():
    registration = p.read(ROOT / "data/v7_learning_wave5_close_plan.json")
    assert len(registration["files_sha256"]) == 146
    assert len(registration["frozen_verification_files_sha256"]) == 7
    for name, expected in {**registration["files_sha256"], **registration["frozen_verification_files_sha256"]}.items():
        assert p.sha256(ROOT / name) == expected, name


def test_user_source_selection_does_not_self_approve_missing_common_wave(monkeypatch):
    ci(monkeypatch)
    with pytest.raises(ValueError, match="common wave is NOT sealed"):
        p.approved_scope(api=lambda _: (_ for _ in ()).throw(AssertionError("no network before common scope")))


def test_unresolved_rights_blocks_future_plan_before_source_or_api(monkeypatch, tmp_path):
    _, _api = fixture_scope(tmp_path, monkeypatch)
    (tmp_path / p.LICENSE_RESOLUTION).unlink()
    with pytest.raises(ValueError):
        p.approved_scope(root=tmp_path, api=lambda _: (_ for _ in ()).throw(AssertionError("no API or payload admission before rights")))
    assert not (tmp_path / p.OUT).exists()


@pytest.mark.parametrize("mutation", ("partial", "base_incomplete", "missing_artifact", "missing_lane", "held", "VAL", "wrong_pairs", "wrong_spans", "only_green_DAG"))
def test_actual_wave5_collector_not_job_success_is_prerequisite(mutation):
    report = closure_report()
    if mutation == "partial":
        report["summaries"][0]["completed_folds"] = [0, 1, 2, 3]
    elif mutation == "base_incomplete":
        report["base_full5004_complete"] = False
    elif mutation == "missing_artifact":
        report["missing"] = ["base-outer4"]
    elif mutation == "missing_lane":
        report["summaries"].pop()
    elif mutation == "held":
        report["held_opened"] = True
    elif mutation == "VAL":
        report["VAL_authorized"] = True
    elif mutation == "wrong_pairs":
        report["summaries"][0]["OOF_pairs"] = 550
    elif mutation == "wrong_spans":
        report["summaries"][0]["OOF_spans"] = 212
    else:
        report = {"workflow_conclusion": "success", "all_pass": True}
    with pytest.raises(ValueError):
        p.check_wave5_closure(report)


def test_authored_future_scope_accepts_actual_collector_independently_of_DAG_success(monkeypatch, tmp_path):
    common, api = fixture_scope(tmp_path, monkeypatch)
    amendment, validated = p.approved_scope(root=tmp_path, api=api)
    assert validated == common
    assert not amendment["training_authorized"]


@pytest.mark.parametrize("mutation", ("wrong_amendment", "standalone", "legal_inference_oracle", "VAL_authority", "wrong_source_run", "missing_manifest_SHA"))
def test_common_scope_binding_has_no_source_or_task_shortcuts(monkeypatch, tmp_path, mutation):
    common, api = fixture_scope(tmp_path, monkeypatch)
    if mutation == "wrong_amendment":
        common["legal_amendment_sha256"] = "c" * 64
    elif mutation == "standalone":
        common["standalone_legal_run"] = True
    elif mutation == "legal_inference_oracle":
        common["legal_truth_scope"] = "all_legal_semantics_claimed_true"
    elif mutation == "VAL_authority":
        common["VAL_authorized"] = True
    elif mutation == "wrong_source_run":
        common["wave5_closure"]["head_sha"] = "c" * 40
    else:
        del common["legal_source_manifest_sha256"]
    dump(tmp_path / p.COMMON_PLAN, common)
    monkeypatch.setenv("SPANVER_V7_NEXT_COMMON_PLAN_SHA256", p.sha256(tmp_path / p.COMMON_PLAN))
    with pytest.raises(ValueError):
        p.approved_scope(root=tmp_path, api=api)
    assert not (tmp_path / p.OUT).exists()


def test_source_xml_adapter_uses_only_original_text_and_stable_family_identity():
    raw = xml(body="Заказчик вправе получить <ref>условную копию</ref> документа.")
    source, reason = p.decode_ruslawod_xml(raw, identifier="fixture.xml", payload_sha256=hashlib.sha256(raw).hexdigest())
    assert reason is None
    assert source["text"] == "Заказчик вправе получить условную копию документа."
    assert "IGNORE_THIS" not in source["text"]
    changed_nd = raw.replace(b"MUTABLE-FIXTURE", b"DIFFERENT-PORTAL-ID")
    other, _ = p.decode_ruslawod_xml(changed_nd, identifier="other.xml", payload_sha256=hashlib.sha256(changed_nd).hexdigest())
    assert source["family_id"] == other["family_id"]
    assert source["payload_sha256"] != other["payload_sha256"]


@pytest.mark.parametrize("raw,reason", ((xml(widely="0"), "not_source_marked_widely_used"),
                                       (xml(stable=False), "incomplete_stable_legal_identity"),
                                       (xml(body=""), "empty_original_textIPS")))
def test_declared_source_filters_are_explicit_never_silent_count_padding(raw, reason):
    source, actual = p.decode_ruslawod_xml(raw, identifier="authored.xml", payload_sha256=hashlib.sha256(raw).hexdigest())
    assert source is None and actual == reason


@pytest.mark.parametrize("raw", (b'<!DOCTYPE act [<!ENTITY x "bad">]><act>&x;</act>', b"<other><body>not_source</body></other>",
                                b"<act><body><taggedTextIPS>not_original</taggedTextIPS></body></act>", b""))
def test_wrong_or_entity_XML_is_not_imported(raw):
    with pytest.raises(ValueError):
        p.decode_ruslawod_xml(raw, identifier="authored.xml", payload_sha256="a" * 64)


def test_full_authored_source_catalog_logs_intent_before_each_payload_hash(monkeypatch, tmp_path):
    _, api, manifest = fixture_source(tmp_path, monkeypatch)
    events = []
    original_regular, original_journal = p.regular, p._journal
    source = tmp_path / p.SOURCE_DIRECTORY / manifest["xml_files"][0]["path"]
    def regular(path):
        if Path(path) in {source, tmp_path / p.SOURCE_MANIFEST}:
            events.append(("payload_touch", str(Path(path))))
        return original_regular(path)
    def journal(path, row):
        original_journal(path, row)
        events.append((row["phase"], row.get("path")))
    monkeypatch.setattr(p, "regular", regular)
    monkeypatch.setattr(p, "_journal", journal)
    report = p.catalog_sources(root=tmp_path, api=api)
    first_manifest_touch = next(i for i, e in enumerate(events) if e == ("payload_touch", str(tmp_path / p.SOURCE_MANIFEST)))
    first_xml_touch = next(i for i, e in enumerate(events) if e == ("payload_touch", str(source)))
    assert events[0][0] == "intent_before_source_manifest_hash" and first_manifest_touch > 0
    assert any(e[0] == "intent_before_XML_hash" for e in events[:first_xml_touch])
    assert report["source_XML_files_read"] == 1
    assert report["candidate_units"] == 1
    assert report["gold_style_selection_pending_own_A"]
    assert not report["generated_training_packet"] and not report["dataset_admitted_for_training"]
    assert not report["model_fitting_performed"] and not report["VAL_or_held_opened"]
    assert p.read(tmp_path / p.OUT / "catalog-report.json") == report
    with pytest.raises(ValueError, match="no favorable regeneration"):
        p.catalog_sources(root=tmp_path, api=api)


def test_journal_failure_prevents_manifest_and_payload_hash_or_read(monkeypatch, tmp_path):
    _, api, _ = fixture_source(tmp_path, monkeypatch)
    original = p.regular
    def guarded(path):
        if Path(path).is_relative_to(tmp_path / p.SOURCE_DIRECTORY):
            raise AssertionError("payload must not be touched if intent journal failed")
        return original(path)
    monkeypatch.setattr(p, "regular", guarded)
    monkeypatch.setattr(p, "_journal", lambda *_: (_ for _ in ()).throw(RuntimeError("journal unavailable")))
    with pytest.raises(RuntimeError, match="journal unavailable"):
        p.catalog_sources(root=tmp_path, api=api)


@pytest.mark.parametrize("mutation", ("traversal", "absolute", "duplicate", "wrong_XML_SHA", "wrong_manifest_SHA", "missing_volume", "MD5_instead_of_SHA256", "linked_XML"))
def test_changed_or_unbound_packets_fail_before_catalog_generation(monkeypatch, tmp_path, mutation):
    common, api, manifest = fixture_source(tmp_path, monkeypatch)
    if mutation == "traversal":
        manifest["xml_files"][0]["path"] = "../unapproved.xml"
    elif mutation == "absolute":
        manifest["xml_files"][0]["path"] = "/unapproved.xml"
    elif mutation == "duplicate":
        manifest["xml_files"].append(deepcopy(manifest["xml_files"][0]))
    elif mutation == "wrong_XML_SHA":
        manifest["xml_files"][0]["sha256"] = "f" * 64
    elif mutation == "missing_volume":
        manifest["upstream_lite_volumes_sha256"].pop(next(iter(manifest["upstream_lite_volumes_sha256"])))
    elif mutation == "MD5_instead_of_SHA256":
        manifest["upstream_lite_volumes_sha256"] = p.read(tmp_path / p.APPROVAL)["upstream_payload_manifest"]["lite_volume_md5"]
    elif mutation == "linked_XML":
        source = tmp_path / p.SOURCE_DIRECTORY / "xml/authored.xml"
        alias = source.with_name("actual.xml")
        source.rename(alias)
        source.symlink_to(alias)
    dump(tmp_path / p.SOURCE_MANIFEST, manifest)
    if mutation != "wrong_manifest_SHA":
        common["legal_source_manifest_sha256"] = p.sha256(tmp_path / p.SOURCE_MANIFEST)
        dump(tmp_path / p.COMMON_PLAN, common)
        monkeypatch.setenv("SPANVER_V7_NEXT_COMMON_PLAN_SHA256", p.sha256(tmp_path / p.COMMON_PLAN))
    else:
        # Keep a correct JSON but wrong registered digest, not a malformed packet.
        common["legal_source_manifest_sha256"] = "e" * 64
        dump(tmp_path / p.COMMON_PLAN, common)
        monkeypatch.setenv("SPANVER_V7_NEXT_COMMON_PLAN_SHA256", p.sha256(tmp_path / p.COMMON_PLAN))
    with pytest.raises(ValueError):
        p.catalog_sources(root=tmp_path, api=api)
    assert not (tmp_path / p.OUT / "candidates.jsonl").exists()


@pytest.mark.parametrize("duplicate,total", ((True, 2), (False, 101)))
def test_duplicate_or_incomplete_common_run_inventory_cannot_authorize_repeated_real_generation(monkeypatch, tmp_path, duplicate, total):
    _, api = fixture_scope(tmp_path, monkeypatch)
    def bad_history(path):
        result = api(path)
        if path.startswith("actions/workflows/"):
            if duplicate:
                other = deepcopy(result["workflow_runs"][0])
                other["id"] = 102
                result["workflow_runs"].append(other)
            result["total_count"] = total
        return result
    with pytest.raises(ValueError, match="no favorable manual repeat"):
        p.approved_scope(root=tmp_path, api=bad_history)


def test_unrelated_terminal_run_cannot_substitute_for_authorized_wave5_predecessor(tmp_path, monkeypatch):
    common, _ = fixture_scope(tmp_path, monkeypatch)
    common["wave5_closure"]["run_id"] = 999999
    dump(tmp_path / p.COMMON_PLAN, common)
    monkeypatch.setenv("SPANVER_V7_NEXT_COMMON_PLAN_SHA256", p.sha256(tmp_path / p.COMMON_PLAN))
    with pytest.raises(ValueError, match="exact authorized wave5 predecessor"):
        p.approved_scope(root=tmp_path, api=lambda _: (_ for _ in ()).throw(AssertionError("unrelated run must fail before API/payload")))


@pytest.mark.parametrize("field,value", (("status", "in_progress"), ("status", "queued"), ("run_attempt", 2),
                                        ("event", "push")))
def test_still_running_or_attempt2_predecessor_cannot_trigger_successor(tmp_path, monkeypatch, field, value):
    _, api = fixture_scope(tmp_path, monkeypatch)
    def changed(path):
        result = api(path)
        if path == "actions/runs/" + str(PREDECESSOR):
            result[field] = value
        return result
    with pytest.raises(ValueError, match="terminal source-authenticated"):
        p.approved_scope(root=tmp_path, api=changed)
    assert not (tmp_path / p.OUT).exists()
