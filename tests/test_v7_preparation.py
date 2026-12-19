"""V7 scope/admission/evidence regression fixtures, no large generation or tasks."""
import ast
import copy
import json
import os
from pathlib import Path
import subprocess
import sys
import zlib
import pytest
from spanver import v7_synthetic as s
from tools import v7_evidence as e
from tools import v7_prepare_synthetic as p
from tools.data_quality import document_keys, inspect_strict, split_integrity


def ci(monkeypatch, stage="fixtures"):
    env = {"GITHUB_ACTIONS": "true", "GITHUB_EVENT_NAME": "push" if stage == "fixtures" else "workflow_dispatch",
           "GITHUB_RUN_ATTEMPT": "1", "GITHUB_REPOSITORY": p.REPOSITORY, "GITHUB_REF": "refs/heads/" + p.BRANCH,
           "SPANVER_V7_PREPARATION_STAGE": stage, "GITHUB_RUN_ID": "100", "GITHUB_SHA": "a" * 40,
           "SPANVER_SOURCE_SHA": "a" * 40}
    for key, value in env.items():
        monkeypatch.setenv(key, value)
    monkeypatch.delenv("SPANVER_ACCEPTANCE", raising=False)


def fixture_report(success=True):
    return {"schema": "v7-preparation-fixtures-v1", "provenance": {"sha": "a" * 40, "run_id": "100", "run_attempt": "1"},
            "authored_tiny_fixtures_only": True, "corpora_opened": False, "pretrained_models_opened": False,
            "large_dataset_generated": False, "task_training_performed": False,
            "tests": 2, "failures": 0 if success else 1, "errors": 0, "skipped": 0, "all_pass": success}


def test_registered_preparation_is_not_a_training_or_val_authority():
    plan = p.plan()
    assert plan["parameters"]["training_pairs"] == 24000
    assert plan["parameters"]["synthetic_development_pairs"] == 2400
    assert plan["parameters"]["review_pairs"] == 96
    assert plan["research_completion_required"] and plan["semantic_review_before_training_required"]
    for key in ("corpus_input_authorized", "pretrained_models_authorized", "training_authorized", "OOF_authorized",
                "VAL_authorized", "held_authorized", "runtime_promotion_authorized", "favorable_retry_authorized"):
        assert plan[key] is False


def test_changed_source_pin_fails_before_preparation(monkeypatch):
    monkeypatch.setattr(p, "sha256", lambda path: "0" * 64)
    with pytest.raises(ValueError, match="source pin"):
        p.plan()


@pytest.mark.parametrize("key,value", [
    ("GITHUB_ACTIONS", "false"), ("GITHUB_EVENT_NAME", "pull_request"), ("GITHUB_RUN_ATTEMPT", "2"),
    ("GITHUB_REF", "refs/heads/main"), ("SPANVER_SOURCE_SHA", "b" * 40),
    ("SPANVER_ACCEPTANCE", "1"), ("SPANVER_V7_PREPARATION_STAGE", "prepare"),
])
def test_scope_fails_on_local_pr_retry_other_branch_or_acceptance_bypass(monkeypatch, key, value):
    ci(monkeypatch)
    monkeypatch.setenv(key, value)
    with pytest.raises(ValueError):
        p.context("fixtures")


def test_push_fixtures_are_allowed_but_push_bulk_generation_is_not(monkeypatch):
    ci(monkeypatch)
    p.context("fixtures")
    monkeypatch.setenv("SPANVER_V7_PREPARATION_STAGE", "prepare")
    with pytest.raises(ValueError):
        p.context("prepare")
    monkeypatch.setenv("GITHUB_EVENT_NAME", "workflow_dispatch")
    p.context("prepare")


def test_bulk_entry_rejects_scope_before_any_plan_or_generation(monkeypatch):
    monkeypatch.delenv("GITHUB_ACTIONS", raising=False)
    monkeypatch.setattr(p, "plan", lambda: pytest.fail("plan opened before CI context"))
    monkeypatch.setattr(s, "world_pairs", lambda *a, **k: pytest.fail("bulk generator ran locally"))
    with pytest.raises(ValueError):
        p.prepare()


def test_missing_or_placeholder_half_day_research_receipt_blocks_preparation(tmp_path):
    with pytest.raises(ValueError, match="still in progress"):
        p.research_barrier({}, root=tmp_path)
    (tmp_path / "data").mkdir()
    (tmp_path / "data/v7_research_completion.json").write_text(json.dumps({"schema": "v7-research-completion-v1", "status": "in_progress"}))
    with pytest.raises(ValueError, match="completed source-bound"):
        p.research_barrier({}, root=tmp_path)


def test_rank_partition_keeps_whole_worlds_and_does_not_use_labels():
    tiny = {"parameters": {"seed": 1, "training_worlds": 8, "synthetic_development_worlds": 2}}
    partition = p.partition_worlds(tiny)
    assert len(partition) == 10 and list(partition.values()).count("synthetic_dev") == 2
    assert p.partition_worlds(copy.deepcopy(tiny)) == partition
    rows = [r for i, role in partition.items() for r in s.world_pairs(1, i, split=role)]
    qc = s.validate_collection(rows, expected_worlds=10)
    groups = {role: [r for r in rows if r["split"] == role] for role in ("train", "synthetic_dev")}
    assert qc["dimensions"]["split"] == {"synthetic_dev": 24, "train": 96}
    assert all(inspect_strict(group)["ok"] for group in groups.values())
    assert split_integrity(groups)["ok"]


def test_opaque_protected_fingerprints_exclude_identity_without_opening_gold():
    rows = s.world_pairs(2, 0)
    empty = {"roles": {"protected_fixture": {"pair_ids": [], "document_keys": []}}}
    assert p.check_opaque_isolation(rows, empty)["protected_texts_or_labels_opened"] is False
    by_id = copy.deepcopy(empty)
    by_id["roles"]["protected_fixture"]["pair_ids"] = [rows[0]["pair_id"]]
    with pytest.raises(ValueError):
        p.check_opaque_isolation(rows, by_id)
    by_doc = copy.deepcopy(empty)
    by_doc["roles"]["protected_fixture"]["document_keys"] = list(document_keys(rows[0]))
    with pytest.raises(ValueError):
        p.check_opaque_isolation(rows, by_doc)


def test_duplicate_json_keys_nonfinite_and_symlink_authorities_fail(tmp_path):
    duplicate, nonfinite, source = [tmp_path / x for x in ("dup.json", "nan.json", "source.json")]
    duplicate.write_text('{"x":1,"x":2}')
    nonfinite.write_text('{"x":NaN}')
    source.write_text('{}')
    alias = tmp_path / "alias.json"
    alias.symlink_to(source)
    for path in (duplicate, nonfinite, alias):
        with pytest.raises(ValueError):
            p.read(path)


def test_preparation_python_guard_blocks_corpora_models_unrelated_outputs_and_symlink(tmp_path):
    script = r'''
import sys
from pathlib import Path
from tools.v7_prepare_synthetic import install_preparation_io_guard
root=Path(sys.argv[1]); (root/'Dataset').mkdir(); (root/'models').mkdir(); (root/'out/other').mkdir(parents=True)
(root/'out/v7-preparation').mkdir(); (root/'Dataset/example.jsonl').write_text('synthetic fixture')
(root/'models/example.json').write_text('{}'); (root/'out/other/example.json').write_text('{}')
(root/'alias.json').symlink_to(root/'Dataset/example.jsonl')
install_preparation_io_guard(root=root)
for name in ('Dataset/example.jsonl','models/example.json','out/other/example.json','alias.json'):
    try: (root/name).read_text()
    except PermissionError: pass
    else: raise AssertionError('accidental-access guard bypass')
(root/'out/v7-preparation/own.json').write_text('{}')
assert (root/'out/v7-preparation/own.json').read_text()=='{}'
print('authored IO boundary passed')
'''
    result = subprocess.run([sys.executable, "-c", script, str(tmp_path)], capture_output=True, text=True, check=True)
    assert "authored IO boundary passed" in result.stdout


def test_aggregate_rejects_fake_green_counts_or_private_payloads():
    e.validate_public(fixture_report())
    wrong = fixture_report()
    wrong["failures"] = 1
    with pytest.raises(ValueError):
        e.validate_public(wrong)
    wrong = fixture_report()
    wrong["document_text"] = "no plaintext publishing"
    with pytest.raises(ValueError):
        e.validate_public(wrong)
    wrong = fixture_report()
    wrong["large_dataset_generated"] = True
    with pytest.raises(ValueError):
        e.validate_public(wrong)


def test_aggregate_preparation_cannot_grant_its_own_semantic_admission():
    report = {"schema": "v7-synthetic-preparation-v1", "semantic_review_completed": False,
              "dataset_admitted_for_training": False, "universal_semantic_zero_noise_proven": False,
              "existing_corpora_opened": False, "pretrained_models_opened": False,
              "training_or_model_inference_performed": False, "VAL_or_held_opened": False, "runtime_promoted": False}
    e.validate_public(report)
    report["dataset_admitted_for_training"] = True
    with pytest.raises(ValueError):
        e.validate_public(report)


def _transport_fixture(report, *, bot="github-actions[bot]", head=None):
    from tools import auto_v6_evidence as a
    from tools import stage1_evidence as bridge
    raw = a.canonical({"report": report, "aggregate_public_files": {}})
    frame = {"schema": "stage1-aggregate-frame-v1", "run_id": "100", "head_sha": head or "a" * 40,
             "part": 1, "parts": 1, "bytes": len(raw), "sha256": a.sha(raw), "data": a.b64(zlib.compress(raw))}
    run = {"path": p.WORKFLOW, "head_branch": p.BRANCH, "run_attempt": 1, "status": "completed",
           "event": "push", "display_title": "V7 data preparation / fixtures / v7-preparation-001",
           "head_sha": "a" * 40, "created_at": "2026-12-03T00:00:00Z", "conclusion": "success" if report["all_pass"] else "failure"}
    def gh(path):
        if path == "actions/runs/100":
            return run
        if path.startswith("issues/28/comments?"):
            return [{"body": bridge.MARKER + '\n```json\n' + json.dumps(frame) + '\n```', "user": {"login": bot}}]
        if path.endswith("/artifacts?per_page=100"):
            return {"total_count": 0, "artifacts": []}
        if path.endswith("/jobs?per_page=100"):
            return {"total_count": 0, "jobs": []}
        raise AssertionError("unexpected synthetic API route")
    return gh


@pytest.mark.parametrize("success", [True, False])
def test_fetch_authenticates_success_and_saved_failure_without_numerical_rerun(tmp_path, success):
    report = fixture_report(success)
    e.fetch(100, tmp_path, gh=_transport_fixture(report))
    assert json.loads((tmp_path / "report.json").read_text()) == report
    metadata = json.loads((tmp_path / "_verified-run.json").read_text())
    assert metadata["aggregate_authenticated"]
    assert metadata["run_scope_success"] is success
    assert metadata["does_not_authorize_training_or_VAL"]


@pytest.mark.parametrize("kwargs", [{"bot": "not-the-ci-bot"}, {"head": "b" * 40}])
def test_fetch_rejects_unauthenticated_author_or_different_source_sha(tmp_path, kwargs):
    with pytest.raises(ValueError):
        e.fetch(100, tmp_path, gh=_transport_fixture(fixture_report(), **kwargs))


def test_new_entry_point_does_not_import_train_val_loader_or_legacy_training_main():
    source = (p.ROOT / "tools/v7_prepare_synthetic.py").read_text()
    modules = {n.module for n in ast.walk(ast.parse(source)) if isinstance(n, ast.ImportFrom)}
    assert "tools.training_registry" not in modules
    assert not any("cand_oof" in (m or "") or "run_contract40" in (m or "") for m in modules)
    assert "--stage" in source and "research_barrier(p)" in source


def test_prepare_pipeline_on_only_small_temporary_authored_worlds_does_not_self_admit(tmp_path, monkeypatch):
    # Exercise orchestration, not the registered large run: 16 tiny fictional
    # worlds, no repository data, remote API, pretrained encoder or fit.
    fixture_plan = {"registration": "authored-test-only", "parameters": {"seed": 3, "training_worlds": 8,
                    "synthetic_development_worlds": 8, "training_pairs": 96, "synthetic_development_pairs": 96,
                    "review_pairs": 96}, "files_sha256": {}}
    (tmp_path / "data").mkdir()
    (tmp_path / p.PLAN).write_text(json.dumps(fixture_plan))
    (tmp_path / "data/protected_fingerprints.json").write_text(json.dumps({"roles": {"fixture": {"pair_ids": [], "document_keys": []}}}))
    monkeypatch.setattr(p, "ROOT", tmp_path)
    monkeypatch.setattr(p, "context", lambda stage: None)
    monkeypatch.setattr(p, "plan", lambda: fixture_plan)
    monkeypatch.setattr(p, "research_barrier", lambda plan: {"authored_fixture_not_actual_research_completion": True})
    monkeypatch.setattr(p, "unique_dispatch", lambda plan: None)
    monkeypatch.setattr(p, "install_preparation_io_guard", lambda: None)
    monkeypatch.setattr(p, "partition_worlds", lambda plan: {i: "train" if i < 8 else "synthetic_dev" for i in range(16)})
    report = p.prepare()
    assert report["all_pass"] and report["structural_and_constructed_truth_QC_pass"]
    assert report["dataset_admitted_for_training"] is False and report["semantic_review_completed"] is False
    assert report["existing_corpora_opened"] is False and report["VAL_or_held_opened"] is False
    assert report["counts"]["pairs_by_role"] == {"train": 96, "synthetic_dev": 96}
    e.validate_public(report)
    output = tmp_path / p.OUT
    packet = [json.loads(line) for line in (output / "semantic-review-blind.jsonl").read_text().splitlines()]
    assert len(packet) == 96 and all(set(row) == {"review_id", "document_text", "model_output"} for row in packet)
    journal = [json.loads(line) for line in (output / "preparation-access.jsonl").read_text().splitlines()]
    assert [row["phase"] for row in journal] == ["intent_before_generation", "completed_preparation_NOT_training_admission"]
    with pytest.raises(FileExistsError):
        p.prepare()  # no overwrite/reuse of a partial or completed raw directory


def test_sole_prepare_dispatch_rejects_second_dispatch_before_any_generated_data(tmp_path, monkeypatch):
    ci(monkeypatch, "prepare")
    (tmp_path / "data").mkdir()
    (tmp_path / p.PLAN).write_text("{}")
    monkeypatch.setenv("SPANVER_V7_PREPARATION_PLAN_SHA256", p.sha256(tmp_path / p.PLAN))
    current = {"id": 100, "path": p.WORKFLOW, "head_sha": "a" * 40,
               "event": "workflow_dispatch", "run_attempt": 1}
    one = {"id": 100, "head_branch": p.BRANCH, "display_title": "V7 data preparation / prepare / v7-preparation-001"}
    history = {"total_count": 1, "workflow_runs": [one]}
    def gh(path):
        return current if path == "actions/runs/100" else history
    authority = {"registration": "v7-preparation-001"}
    p.unique_dispatch(authority, root=tmp_path, gh=gh)
    history["total_count"] = 2
    history["workflow_runs"].append(dict(one, id=101))
    with pytest.raises(ValueError, match="one source-bound"):
        p.unique_dispatch(authority, root=tmp_path, gh=gh)
    history["total_count"] = 1
    history["workflow_runs"] = [one]
    (tmp_path / "data/v7_synthetic_preparation_receipt.json").write_text("{}")
    with pytest.raises(ValueError, match="cannot be reopened"):
        p.unique_dispatch(authority, root=tmp_path, gh=gh)
