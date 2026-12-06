"""Authored source/scope/evidence adversarial checks only."""
import ast
import json
import zlib
import pytest
from tools import v7_window_mechanics as m


def ci(monkeypatch):
    for key, value in {"GITHUB_ACTIONS": "true", "GITHUB_REPOSITORY": "Igorr112323/Smarty_Chumkov",
        "GITHUB_REF": "refs/heads/" + m.BRANCH, "GITHUB_EVENT_NAME": "push", "GITHUB_RUN_ATTEMPT": "1",
        "GITHUB_RUN_ID": "100", "GITHUB_SHA": "a"*40, "SPANVER_SOURCE_SHA": "a"*40}.items():
        monkeypatch.setenv(key, value)
    monkeypatch.delenv("SPANVER_ACCEPTANCE", raising=False)


def report():
    return {"schema": m.SCHEMA, "provenance": {"run_id": "100", "run_attempt": "1", "sha": "a"*40},
            "tests": 2, "failures": 0, "errors": 0, "skipped": 0, "all_pass": True,
            **{k: False for k in ("corpora_opened", "pretrained_models_opened", "task_training_performed",
                "task_quality_measured", "VAL_or_held_opened", "contract_speed_gate_measured", "runtime_promoted")}}


def test_registered_scope_and_exact_source_inventory():
    p = m.load_plan()
    assert all(p[k] is False for k in m.DENIED) and p["authored_fixtures_only"] is True
    tree = ast.parse((m.ROOT / "spanver/v7_windows.py").read_text())
    imports = {n.module for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)}
    assert not any(n and n.startswith(("tools", "transformers", "huggingface_hub")) for n in imports)
    assert not any(isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id in {"open", "eval", "exec"} for n in ast.walk(tree))


def test_preexecution_controller_amendment_cannot_add_corpus_or_model_authority():
    from tools.v7_dispatch_amendment import validate
    current = m.load_plan()
    assert validate(current, "windows", root=m.ROOT)["scientific_recipe_or_models_changed"] is False
    altered = {**current, "corpus_inputs_authorized": True}
    with pytest.raises(ValueError, match="cannot change recipe"):
        validate(altered, "windows", root=m.ROOT)


def test_source_tampering_cannot_become_a_fixture_registration(monkeypatch):
    monkeypatch.setattr(m, "sha256", lambda _: "0"*64)
    with pytest.raises(ValueError, match="source pin"):
        m.load_plan()


def test_workflow_has_only_authored_push_or_manual_fixtures_and_no_task_path_or_pr_hook():
    import yaml
    p = yaml.load((m.ROOT / m.WORKFLOW).read_text(), Loader=yaml.BaseLoader)
    assert set(p["on"]) == {"workflow_dispatch"}
    assert p["jobs"]["authored-windows"]["if"] == "inputs.stage == 'windows'"
    assert p["jobs"]["fixtures"]["if"] == "inputs.stage != 'windows'"
    assert p["jobs"]["model"]["if"] == "github.event_name == 'workflow_dispatch' && inputs.stage == 'pilot'"
    assert set(p["jobs"]) == {"fixtures", "model", "authored-windows"}
    assert p["permissions"] == {"contents": "read", "actions": "read", "issues": "write"}


@pytest.mark.parametrize("key,value", [
    ("GITHUB_ACTIONS", "false"), ("GITHUB_EVENT_NAME", "pull_request"), ("GITHUB_EVENT_NAME", "schedule"),
    ("GITHUB_RUN_ATTEMPT", "2"), ("GITHUB_REF", "refs/heads/main"), ("SPANVER_SOURCE_SHA", "b"*40),
    ("SPANVER_ACCEPTANCE", "1"),
])
def test_no_local_pr_retry_other_branch_schedule_or_acceptance_bypass(monkeypatch, key, value):
    ci(monkeypatch)
    m.context()
    monkeypatch.setenv(key, value)
    with pytest.raises(ValueError):
        m.context()


def test_manual_entry_is_still_authored_only_and_cannot_select_a_task_stage(monkeypatch):
    ci(monkeypatch)
    monkeypatch.setenv("GITHUB_EVENT_NAME", "workflow_dispatch")
    m.context()
    assert m.load_plan()["authored_fixtures_only"] is True


@pytest.mark.parametrize("key", ["corpora_opened", "pretrained_models_opened", "task_training_performed",
    "task_quality_measured", "VAL_or_held_opened", "contract_speed_gate_measured", "runtime_promoted"])
def test_authored_mechanics_cannot_claim_task_authority(key):
    r = report()
    r[key] = True
    with pytest.raises(ValueError):
        m.validate(r)


def fake_api(r, *, bot="github-actions[bot]", head="a"*40):
    raw = m.a.canonical({"report": r, "aggregate_public_files": {}})
    frame = {"schema": "stage1-aggregate-frame-v1", "run_id": "100", "head_sha": head,
             "part": 1, "parts": 1, "bytes": len(raw), "sha256": m.a.sha(raw), "data": m.a.b64(zlib.compress(raw))}
    body = m.transport.MARKER + '\n```json\n' + json.dumps(frame) + '\n```'
    run = {"path": m.WORKFLOW, "head_branch": m.BRANCH, "run_attempt": 1, "status": "completed", "event": "push",
           "created_at": "2026-12-03T00:00:00Z", "head_sha": "a"*40}
    def gh(path):
        if path == "actions/runs/100":
            return run
        if path.startswith("issues/28/comments?"):
            return [{"body": body, "user": {"login": bot}}]
        if path.endswith("/artifacts?per_page=100"):
            return {"total_count": 0, "artifacts": []}
        if path.endswith("/jobs?per_page=100"):
            return {"total_count": 0, "jobs": []}
        raise AssertionError("unexpected authored API request")
    return gh


@pytest.mark.parametrize("failed", [False, True])
def test_transport_preserves_actual_authored_outcome_not_fake_green(tmp_path, failed):
    r = report()
    r.update(failures=int(failed), all_pass=not failed)
    m.fetch(100, tmp_path, gh=fake_api(r))
    assert json.loads((tmp_path / "fixtures.json").read_text())["all_pass"] is (not failed)
    assert json.loads((tmp_path / "_verified-run.json").read_text())["task_or_speed_acceptance_claimed"] is False


@pytest.mark.parametrize("kwargs", [{"bot": "not-ci"}, {"head": "b"*40}])
def test_transport_rejects_wrong_bot_or_source_head(tmp_path, kwargs):
    with pytest.raises(ValueError):
        m.fetch(100, tmp_path, gh=fake_api(report(), **kwargs))


def test_false_green_invalid_counts_and_plaintext_fail():
    for patch in ({"failures": 1}, {"tests": True}, {"skipped": 1}, {"document_text": "authored forbidden payload"}):
        with pytest.raises(ValueError):
            m.validate({**report(), **patch})
