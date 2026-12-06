"""Authored controller/metadata regressions only, never a task-data preflight."""
import copy
import json
from pathlib import Path
import subprocess
import sys
import pytest
from tools import v7_training_infrastructure as m


def ci(monkeypatch):
    values = {"GITHUB_ACTIONS": "true", "GITHUB_EVENT_NAME": "workflow_dispatch", "GITHUB_REPOSITORY": m.REPOSITORY,
              "GITHUB_REF": "refs/heads/" + m.BRANCH, "GITHUB_RUN_ATTEMPT": "1", "GITHUB_RUN_ID": "12345",
              "GITHUB_SHA": "a" * 40, "SPANVER_SOURCE_SHA": "a" * 40, "SPANVER_V7_TRAINING_INFRA_STAGE": "fixtures"}
    for k, v in values.items(): monkeypatch.setenv(k, v)
    monkeypatch.delenv("SPANVER_ACCEPTANCE", raising=False)


def test_exact_new_registration_does_not_repin_terminal_numerical_plans_or_authorize_data():
    p = m.load_plan()
    assert p["registration"] == m.REGISTRATION and len(p["files_sha256"]) == len(set(m.PIN_FILES))
    assert all(p[k] is False for k in m.DENIED)
    import yaml
    workflow = yaml.safe_load((m.ROOT / m.WORKFLOW).read_text())
    trigger = workflow.get("on", workflow.get(True))
    assert set(trigger) == {"workflow_dispatch"}
    assert trigger["workflow_dispatch"]["inputs"]["stage"]["options"] == ["fixtures"]
    assert len(workflow["jobs"]) == 1
    rendered = (m.ROOT / m.WORKFLOW).read_text()
    assert "download-artifact" not in rendered and "--run-fixtures" in rendered


@pytest.mark.parametrize("key,value", [("GITHUB_ACTIONS", "false"), ("GITHUB_EVENT_NAME", "pull_request"),
    ("GITHUB_RUN_ATTEMPT", "2"), ("GITHUB_REF", "refs/heads/main"), ("SPANVER_SOURCE_SHA", "b" * 40),
    ("SPANVER_V7_TRAINING_INFRA_STAGE", "gold-preflight"), ("SPANVER_ACCEPTANCE", "1")])
def test_no_local_PR_retry_wrong_branch_source_or_corpus_scope_bypass(monkeypatch, key, value):
    ci(monkeypatch); monkeypatch.setenv(key, value)
    with pytest.raises(ValueError, match="authored CI only"): m.context()


def test_guard_authenticates_exact_current_source_and_rejects_duplicate_dispatch(monkeypatch, tmp_path):
    ci(monkeypatch); (tmp_path / "data").mkdir(); (tmp_path / m.PLAN).write_text('{}')
    monkeypatch.setenv("SPANVER_V7_TRAINING_INFRA_PLAN_SHA256", m.sha256(tmp_path / m.PLAN))
    monkeypatch.setattr(m, "load_plan", lambda **_: {"authored": True})
    current = {"id": 12345, "head_branch": m.BRANCH, "head_sha": "a" * 40, "path": m.WORKFLOW,
               "display_title": m.TITLE, "event": "workflow_dispatch", "run_attempt": 1, "repository": {"full_name": m.REPOSITORY}}
    history = {"total_count": 1, "workflow_runs": [current]}
    def api(path): return copy.deepcopy(current if path.startswith("actions/runs/") else history)
    assert m.guard(root=tmp_path, api=api) == {"authored": True}
    history["workflow_runs"].append(current); history["total_count"] += 1
    with pytest.raises(ValueError, match="one exact"): m.guard(root=tmp_path, api=api)


@pytest.mark.parametrize("missing,prior", [(False, "success"), (False, "failure"), (True, "failure")])
def test_publisher_uses_actual_JUnit_and_prior_failure_never_fabricates_green(tmp_path, monkeypatch, missing, prior):
    ci(monkeypatch); monkeypatch.setattr(m, "ROOT", tmp_path); monkeypatch.setattr(m, "load_plan", lambda: {})
    (tmp_path / "data").mkdir(); (tmp_path / m.PLAN).write_text('{}')
    monkeypatch.setenv("SPANVER_V7_TRAINING_INFRA_PRIOR_STATUS", prior)
    source = tmp_path / "unit.xml"; output = tmp_path / "fixtures.json"; published = []
    if not missing: source.write_text('<testsuites><testsuite><testcase name="authored-pass"/></testsuite></testsuites>')
    monkeypatch.setattr(m.transport, "publish", published.append)
    report = m.publish_junit(source, output)
    assert report["tests"] == (0 if missing else 1) and report["all_pass"] is (not missing and prior == "success")
    assert report["junit_present"] is (not missing) and all(report[k] is False for k in m.MEASURED_FALSE)
    assert published == [json.loads(output.read_text())]


def test_python_IO_boundary_blocks_fake_repository_corpus_model_and_other_run_payload_in_child(tmp_path):
    root = tmp_path / "fake"
    blocked = ["Dataset/fixture.json", "models/checkpoint.pt", "weights/fixture.bin", "out/other/state.pt", ".private/fixture.json"]
    for name in blocked + [m.OUT + "/allowed.json"]:
        path = root / name; path.parent.mkdir(parents=True, exist_ok=True); path.write_text("AUTHORED ONLY")
    code = '''
import sys
from pathlib import Path
from tools.v7_training_infrastructure import install_io_guard, OUT
root=Path(sys.argv[1]); install_io_guard(root=root)
for name in ['Dataset/fixture.json','models/checkpoint.pt','weights/fixture.bin','out/other/state.pt','.private/fixture.json']:
    try: (root/name).read_bytes()
    except PermissionError: pass
    else: raise AssertionError('authored forbidden path was opened')
assert (root/OUT/'allowed.json').read_text() == 'AUTHORED ONLY'
'''
    subprocess.run([sys.executable, "-c", code, str(root)], check=True, timeout=30)
