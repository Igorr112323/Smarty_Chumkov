"""Only temporary synthetic data: audit ordering is tested without repository held reads."""
import hashlib
import json
import os
from pathlib import Path

import pytest

import tools.protocol_common as policy
from spanver.evaluate import read_jsonl


@pytest.fixture
def acceptance(monkeypatch):
    # Emulate CI for unit tests only, never point these tests at repository data.
    for key, value in {
        "SPANVER_ACCEPTANCE": "1",
        "GITHUB_ACTIONS": "true",
        "GITHUB_EVENT_NAME": "workflow_dispatch",
        "GITHUB_RUN_ID": "123",
        "GITHUB_SHA": "a" * 40,
        "SPANVER_SOURCE_SHA": "a" * 40,
        "GITHUB_REPOSITORY": "Igorr112323/Smarty_Chumkov",
        "GITHUB_SERVER_URL": "https://github.com",
        "GITHUB_ACTOR": "fixture-actor",
        "SPANVER_LOGGED_DATASETS": "[]",
    }.items():
        monkeypatch.setenv(key, value)
    monkeypatch.setattr(policy, "source_manifest", lambda: {"tools/protocol_common.py": "b" * 64})


def records(path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


def test_intent_is_written_and_fsynced_before_first_dataset_hash(tmp_path, monkeypatch, acceptance):
    dataset = tmp_path / "held-synthetic.jsonl"
    raw = '{"split":"held","model_output":"synthetic fixture"}\n'.encode()
    dataset.write_bytes(raw)
    journal = tmp_path / "audit/access.jsonl"
    real_hash, real_fsync = policy.sha256, os.fsync
    synced = []

    def sync(fd):
        real_fsync(fd)
        synced.append(fd)

    def guarded_hash(path):
        assert Path(path) == dataset
        intent, = records(journal)
        assert intent["phase"] == "intent"
        assert intent["datasets"] == [{"path": str(dataset)}]
        assert len(synced) == 1
        assert str(dataset) not in json.loads(os.environ["SPANVER_LOGGED_DATASETS"])
        return real_hash(path)

    monkeypatch.setattr(policy.os, "fsync", sync)
    monkeypatch.setattr(policy, "sha256", guarded_hash)
    result = policy.log_access(journal, (item for item in [dataset, dataset]), "test ordering", "unit-fixture-read")
    intent, authorized = records(journal)
    assert len(synced) == 2
    assert intent["access_id"] == authorized["access_id"]
    assert authorized == result and result["phase"] == "authorized"
    assert result["datasets"] == [{"path": str(dataset), "sha256": hashlib.sha256(raw).hexdigest()}]
    assert json.loads(os.environ["SPANVER_LOGGED_DATASETS"]) == [str(dataset)]
    assert read_jsonl(dataset) == [json.loads(raw)]


@pytest.mark.parametrize('mutation', ['missing_path', 'wrong_type', 'invalid_digest', 'wrong_digest'])
def test_expected_sha_must_match_before_reader_permission(tmp_path, monkeypatch, acceptance, mutation):
    dataset = tmp_path / 'held-synthetic.jsonl'
    dataset.write_bytes(b'{}\n')
    journal = tmp_path / 'access.jsonl'
    expected = {str(dataset): hashlib.sha256(b'{}\n').hexdigest()}
    if mutation == 'missing_path':
        expected = {}
    elif mutation == 'wrong_type':
        expected = [str(dataset)]
    elif mutation == 'invalid_digest':
        expected[str(dataset)] = 'not-a-digest'
    else:
        expected[str(dataset)] = '0' * 64
    with pytest.raises(ValueError, match='expected protected|immutable freeze'):
        policy.log_access(journal, [dataset], 'unit expected SHA', 'unit-fixture-read', expected_sha256=expected)
    assert json.loads(os.environ['SPANVER_LOGGED_DATASETS']) == []
    if mutation == 'wrong_digest':
        intent, failed = records(journal)
        assert intent['phase'] == 'intent' and failed['phase'] == 'failed'
        assert intent['expected_datasets_sha256'] == expected == failed['expected_datasets_sha256']
    else:
        assert not journal.exists()


def test_context_alone_is_not_authorization(tmp_path, acceptance):
    with pytest.raises(ValueError, match="protected"):
        read_jsonl(tmp_path / "held-synthetic.jsonl")  # missing file must not be opened


@pytest.mark.parametrize("failure", ["open", "fsync"])
def test_unwritable_or_unsynced_journal_prevents_even_hashing(tmp_path, monkeypatch, acceptance, failure):
    journal = tmp_path / "access.jsonl"
    if failure == "open":
        journal.mkdir()
    else:
        def fail_sync(_fd):
            raise OSError("synthetic sync failure")
        monkeypatch.setattr(policy.os, "fsync", fail_sync)
    def forbidden_hash(_path):
        raise AssertionError("dataset opened before durable intent")
    monkeypatch.setattr(policy, "sha256", forbidden_hash)
    with pytest.raises(OSError):
        policy.log_access(journal, [tmp_path / "held-synthetic.jsonl"], "test fail closed", "unit-fixture-read")
    assert json.loads(os.environ["SPANVER_LOGGED_DATASETS"]) == []


def test_hash_failure_is_recorded_and_revokes_previous_permission(tmp_path, monkeypatch, acceptance):
    missing = tmp_path / "held-synthetic.jsonl"
    journal = tmp_path / "access.jsonl"
    monkeypatch.setenv("SPANVER_LOGGED_DATASETS", json.dumps([str(missing), "/other/authorized.jsonl"]))
    with pytest.raises(FileNotFoundError):
        policy.log_access(journal, [missing], "test missing data", "unit-fixture-read")
    intent, failed = records(journal)
    assert intent["phase"] == "intent" and failed["phase"] == "failed"
    assert failed["access_id"] == intent["access_id"]
    assert failed["error_type"] == "FileNotFoundError"
    assert json.loads(os.environ["SPANVER_LOGGED_DATASETS"]) == ["/other/authorized.jsonl"]


def test_terminal_log_failure_never_grants_permission(tmp_path, monkeypatch, acceptance):
    dataset = tmp_path / "held-synthetic.jsonl"
    dataset.write_text("{}\n", encoding="utf-8")
    journal = tmp_path / "access.jsonl"
    append = policy._append_access_record
    def fail_authorization(target, record):
        if record["phase"] == "authorized":
            raise OSError("synthetic terminal write failure")
        return append(target, record)
    monkeypatch.setattr(policy, "_append_access_record", fail_authorization)
    with pytest.raises(OSError, match="terminal"):
        policy.log_access(journal, [dataset], "test terminal failure", "unit-fixture-read")
    assert [record["phase"] for record in records(journal)] == ["intent", "failed"]
    with pytest.raises(ValueError, match="protected"):
        read_jsonl(dataset)


def test_journal_cannot_be_one_of_the_datasets(tmp_path, monkeypatch, acceptance):
    def forbidden_hash(_path):
        raise AssertionError("dataset must not be touched")
    monkeypatch.setattr(policy, "sha256", forbidden_hash)
    path = tmp_path / "held-synthetic.jsonl"
    with pytest.raises(ValueError, match="separate"):
        policy.log_access(path, [path], "test alias rejection", "unit-fixture-read")
    assert not path.exists()


@pytest.mark.parametrize("logged", ['"/tmp/held.jsonl"', '{}', 'null', '[1]', 'not json'])
def test_malformed_authorization_cannot_bypass_core_guard(tmp_path, monkeypatch, acceptance, logged):
    monkeypatch.setenv("SPANVER_LOGGED_DATASETS", logged)
    with pytest.raises(ValueError, match="protected"):
        read_jsonl(tmp_path / "held-synthetic.jsonl")


@pytest.mark.parametrize("variable", ["GITHUB_RUN_ID", "GITHUB_SHA"])
def test_core_guard_requires_actual_run_identity(tmp_path, monkeypatch, acceptance, variable):
    dataset = tmp_path / "held-synthetic.jsonl"
    monkeypatch.setenv("SPANVER_LOGGED_DATASETS", json.dumps([str(dataset)]))
    monkeypatch.delenv(variable)
    with pytest.raises(ValueError, match="protected"):
        read_jsonl(dataset)


def test_ordinary_local_flag_cannot_create_an_access_journal(tmp_path, monkeypatch):
    monkeypatch.setenv("SPANVER_ACCEPTANCE", "1")
    monkeypatch.delenv("GITHUB_ACTIONS", raising=False)
    journal = tmp_path / "access.jsonl"
    with pytest.raises(SystemExit, match="workflow"):
        policy.log_access(journal, [tmp_path / "held-synthetic.jsonl"], "local attempt", "unit-fixture-read")
    assert not journal.exists()


def test_audit_verifies_order_identity_hashes_and_coverage_without_dataset_open(tmp_path, monkeypatch, acceptance):
    from tools.check_access_log import main, validate

    dataset = tmp_path / 'held-synthetic.jsonl'
    dataset.write_text('{"private_text":"not for public reports"}\n', encoding='utf-8')
    journal = tmp_path / 'access.jsonl'
    policy.log_access(journal, [dataset], 'test audit metadata', 'unit-fixture-read')
    entries = records(journal)
    result = validate(entries, expected=policy.provenance(), expected_datasets=[str(dataset)])
    assert result['all_pass']
    assert result['intent_count'] == result['authorized_count'] == 1
    assert not validate(entries[::-1])['all_pass']
    assert not validate(entries[1:])['all_pass']
    assert not validate(entries[:1])['all_pass']
    assert not validate(entries, expected_datasets=[str(tmp_path / 'unlogged.jsonl')])['all_pass']
    assert not validate(entries, expected={**policy.provenance(), 'sha': 'c' * 40})['all_pass']
    original_open = Path.open
    def no_dataset_open(path, *args, **kwargs):
        assert path != dataset, 'journal verification must never reopen a protected dataset'
        return original_open(path, *args, **kwargs)
    monkeypatch.setattr(Path, 'open', no_dataset_open)
    output = tmp_path / 'access-audit.json'
    assert main(['--journal', str(journal), '--output', str(output), '--expect-dataset', str(dataset)]) == 0
    assert 'not for public reports' not in output.read_text(encoding='utf-8')


@pytest.mark.parametrize('mutation', ['reason', 'paths', 'digest', 'source_digest'])
def test_audit_rejects_mismatched_terminal_record(tmp_path, acceptance, mutation):
    from tools.check_access_log import validate

    dataset = tmp_path / 'held-synthetic.jsonl'
    dataset.write_text('{}\n', encoding='utf-8')
    journal = tmp_path / 'access.jsonl'
    policy.log_access(journal, [dataset], 'test audit metadata', 'unit-fixture-read')
    entries = records(journal)
    if mutation == 'reason':
        entries[1]['reason'] = 'changed'
    elif mutation == 'paths':
        entries[1]['datasets'][0]['path'] = '/other/path'
    elif mutation == 'digest':
        entries[1]['datasets'][0]['sha256'] = 'not a digest'
    else:
        entries[1]['source_sha256'] = {}
    assert not validate(entries)['all_pass']


def test_audit_missing_or_empty_journal_is_not_a_pass(tmp_path, acceptance):
    from tools.check_access_log import main, validate

    assert not validate([])['all_pass']
    assert main(['--journal', str(tmp_path / 'missing'), '--output', str(tmp_path / 'access-audit.json')]) == 1
