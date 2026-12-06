"""Authored metadata/packets only. This does NOT read actual gold551."""
import copy
import json
from pathlib import Path
import pytest
from tools import v7_train_inputs as m
from test_v7_inputs import row, packet


def ci(monkeypatch):
    values = {"GITHUB_ACTIONS": "true", "GITHUB_EVENT_NAME": "workflow_dispatch", "GITHUB_RUN_ATTEMPT": "1",
              "GITHUB_RUN_ID": "12345", "GITHUB_SHA": "a" * 40, "SPANVER_SOURCE_SHA": "a" * 40,
              "GITHUB_REPOSITORY": m.REPOSITORY, "GITHUB_REF": "refs/heads/" + m.BRANCH,
              "SPANVER_V7_TRAIN_INPUT_STAGE": "gold-preflight", "SPANVER_ACCEPTANCE": "1"}
    for k, v in values.items(): monkeypatch.setenv(k, v)
    monkeypatch.delenv("SPANVER_LOGGED_DATASETS", raising=False)


def source_api():
    s = m.GOLD_SOURCE
    run = {"id": s["run_id"], "head_sha": s["head_sha"], "head_branch": m.BRANCH,
           "path": s["workflow"], "status": "completed", "conclusion": "success", "run_attempt": 1,
           "event": "workflow_dispatch", "repository": {"full_name": m.REPOSITORY}}
    artifact = {"id": s["artifact_id"], "name": s["artifact_name"], "digest": s["artifact_digest"], "size_in_bytes": s["size_in_bytes"],
                "expired": False, "workflow_run": {"id": s["run_id"], "head_sha": s["head_sha"]}}
    values = {"actions/runs/" + str(s["run_id"]): run, "actions/artifacts/" + str(s["artifact_id"]): artifact}
    return run, artifact, lambda path: copy.deepcopy(values[path])


def test_approved_source_metadata_including_exact_original_workflow_digest_and_attempt():
    _, _, api = source_api()
    report = m.authenticate_source(api=api)
    assert report["artifact_id"] == 15981936605 and report["run_id"] == 47636261727


@pytest.mark.parametrize("kind", ["sha", "workflow", "attempt", "event", "branch", "repo", "failed", "expired", "name", "digest", "size", "parent"])
def test_unapproved_live_source_metadata_is_terminal_before_any_artifact_read(kind):
    run, artifact, api = source_api()
    if kind == "sha": run["head_sha"] = "b" * 40
    elif kind == "workflow": run["path"] = ".github/workflows/other.yml"
    elif kind == "attempt": run["run_attempt"] = 2
    elif kind == "event": run["event"] = "pull_request"
    elif kind == "branch": run["head_branch"] = "other"
    elif kind == "repo": run["repository"]["full_name"] = "other/repo"
    elif kind == "failed": run["conclusion"] = "failure"
    elif kind == "expired": artifact["expired"] = True
    elif kind == "name": artifact["name"] = "v6-QC-fit-TRAIN"
    elif kind == "digest": artifact["digest"] = "sha256:" + "b" * 64
    elif kind == "size": artifact["size_in_bytes"] += 1
    else: artifact["workflow_run"]["id"] += 1
    with pytest.raises(ValueError, match="exact approved"): m.authenticate_source(api=api)


def test_current_missing_admission_plan_blocks_gold_even_in_faked_valid_CI(tmp_path, monkeypatch):
    ci(monkeypatch)
    def refuse(_): raise AssertionError("API/payload access must not start without a separate sealed admission plan")
    with pytest.raises(ValueError, match="no sealed"): m.load_gold551(root=tmp_path, api=refuse)
    assert not (tmp_path / m.JOURNAL).exists()


@pytest.mark.parametrize("key,value", [("GITHUB_ACTIONS", "false"), ("GITHUB_EVENT_NAME", "pull_request"),
    ("GITHUB_RUN_ATTEMPT", "2"), ("GITHUB_REF", "refs/heads/main"), ("SPANVER_SOURCE_SHA", "b" * 40),
    ("SPANVER_ACCEPTANCE", ""), ("SPANVER_V7_TRAIN_INPUT_STAGE", "fixtures")])
def test_no_local_PR_retry_branch_source_or_fixture_bypass(tmp_path, monkeypatch, key, value):
    ci(monkeypatch); monkeypatch.setenv(key, value)
    with pytest.raises(ValueError, match="separately registered"): m.approved_read_scope(root=tmp_path, api=lambda _: None)


def authored_loader(tmp_path, monkeypatch):
    ci(monkeypatch)
    # Temporary test-only authority replacement; never a production grant.
    monkeypatch.setattr(m, "approved_read_scope", lambda **_: {"files_sha256": {"authored-only.py": "a" * 64}})
    rows = [row(f"authored-{i}") for i in range(10)]; raw, contract = packet(rows)
    monkeypatch.setattr(m, "GOLD_CONTRACT", contract)
    def refuse_legacy_inventory(): raise AssertionError("TRAIN-only reader must not hash legacy shipped learned weights")
    monkeypatch.setattr(m.protocol, "source_manifest", refuse_legacy_inventory)
    path = tmp_path / m.SOURCE_DIRECTORY / "registry/gold-qc.json"
    path.parent.mkdir(parents=True); path.write_bytes(raw)
    (path.parent / "train-qc.json").write_bytes(b"SIBLING PACKET MUST NEVER BE OPENED")
    (tmp_path / "data").mkdir()
    (tmp_path / "data/protected_fingerprints.json").write_text(json.dumps({"roles": {"opaque": {"pair_ids": ["forbidden"], "document_keys": []}}}))
    return rows, path, source_api()[2]


def test_durable_intent_precedes_first_hash_read_only_exact_gold_packet_is_opened(tmp_path, monkeypatch):
    rows, packet_path, api = authored_loader(tmp_path, monkeypatch)
    journal = tmp_path / m.JOURNAL; actual_open = m.os.open; gold_reads = []
    def tracked(path, *args, **kwargs):
        path = Path(path)
        if path.parent == packet_path.parent:
            assert path == packet_path
            phases = [json.loads(line)["phase"] for line in journal.read_text().splitlines()]
            assert phases == ["intent"]  # BEFORE even the original-byte SHA read.
            gold_reads.append(phases)
        return actual_open(path, *args, **kwargs)
    monkeypatch.setattr(m.os, "open", tracked)
    actual, graph, report = m.load_gold551(root=tmp_path, api=api)
    assert actual == rows and graph["encoder_gold_fit_nodes"] == 20 and gold_reads[0] == ["intent"]
    assert gold_reads == [["intent"]]  # Parse the same authenticated in-memory bytes; no second corpus open.
    assert not report["VAL_or_held_opened"] and not report["model_or_fit_performed"]
    records = [json.loads(line) for line in journal.read_text().splitlines()]
    assert len(records) == 2 and records[0]["access_id"] == records[1]["access_id"]
    assert records[1]["datasets"] == [{"path": str(packet_path), "sha256": m.GOLD_CONTRACT["sha256"]}]


def test_failed_intent_write_prevents_even_gold_hash_pass(tmp_path, monkeypatch):
    _, packet_path, api = authored_loader(tmp_path, monkeypatch)
    actual_open = m.os.open
    def tracked(path, *args, **kwargs):
        if Path(path) == packet_path: raise AssertionError("gold must not be opened after failed access intent")
        return actual_open(path, *args, **kwargs)
    def fail(*_, **__): raise OSError("authored journal failure")
    monkeypatch.setattr(m.protocol, "_append_access_record", fail); monkeypatch.setattr(m.os, "open", tracked)
    with pytest.raises(OSError, match="authored journal"): m.load_gold551(root=tmp_path, api=api)


def test_changed_gold_bytes_are_logged_failed_not_parsed_or_repaired(tmp_path, monkeypatch):
    _, path, api = authored_loader(tmp_path, monkeypatch)
    raw = path.read_bytes(); path.write_bytes(raw.replace(b"authored-0", b"authored-X", 1))
    def refuse(*_): raise AssertionError("wrong gold SHA must not reach parser")
    monkeypatch.setattr(m, "decode_gold", refuse)
    with pytest.raises(ValueError, match="SHA-256 differs"): m.load_gold551(root=tmp_path, api=api)
    records = [json.loads(line) for line in (tmp_path / m.JOURNAL).read_text().splitlines()]
    assert [r["phase"] for r in records] == ["intent", "failed"]


@pytest.mark.parametrize("kind", ["hardlink", "symlink"])
def test_gold_alias_rejected_before_intent_and_hash(tmp_path, monkeypatch, kind):
    _, path, api = authored_loader(tmp_path, monkeypatch)
    other = path.with_name("authored-source.json"); path.rename(other)
    if kind == "symlink": path.symlink_to(other)
    else:
        import os
        os.link(other, path)
    with pytest.raises(ValueError, match="linked|regular"): m.load_gold551(root=tmp_path, api=api)
    assert not (tmp_path / m.JOURNAL).exists()


def test_failed_authorized_record_prevents_parsing_even_after_the_intended_hash_read(tmp_path, monkeypatch):
    _, _, api = authored_loader(tmp_path, monkeypatch)
    actual_append = m.protocol._append_access_record
    def fail(journal, record):
        if record['phase'] == 'authorized': raise OSError('authored terminal journal failure')
        actual_append(journal, record)
    def refuse(*_): raise AssertionError('failed terminal journal must prevent JSON parsing')
    monkeypatch.setattr(m.protocol, '_append_access_record', fail); monkeypatch.setattr(m, 'decode_gold', refuse)
    with pytest.raises(OSError, match='terminal journal'): m.load_gold551(root=tmp_path, api=api)
    records = [json.loads(line) for line in (tmp_path / m.JOURNAL).read_text().splitlines()]
    assert [r['phase'] for r in records] == ['intent', 'failed']
