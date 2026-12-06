"""Small authored scope/transport/ONNX fixtures; no real pretrained provisioning."""
import ast
import copy
import json
import subprocess
import sys
import zlib
import pytest
from tools import v7_engineering_pilot_002 as p
from tools import v7_pilot_002_evidence as e


def ci(monkeypatch, stage="fixtures"):
    env = {"GITHUB_ACTIONS": "true", "GITHUB_EVENT_NAME": "push" if stage == "fixtures" else "workflow_dispatch",
           "GITHUB_RUN_ATTEMPT": "1", "GITHUB_REPOSITORY": p.REPOSITORY, "GITHUB_REF": "refs/heads/" + p.BRANCH,
           "SPANVER_V7_PILOT_002_STAGE": stage, "GITHUB_RUN_ID": "100", "GITHUB_SHA": "a" * 40,
           "SPANVER_SOURCE_SHA": "a" * 40}
    for key, value in env.items():
        monkeypatch.setenv(key, value)
    monkeypatch.delenv("SPANVER_ACCEPTANCE", raising=False)


def fixture_report(success=True):
    return {"schema": e.SCHEMAS["fixtures"], "provenance": {"sha": "a"*40, "run_id": "100", "run_attempt": "1"},
            **{k: False for k in ("corpora_opened", "pretrained_models_opened", "task_training_performed", "task_quality_measured",
                "VAL_or_held_opened", "contract_speed_gate_measured", "runtime_promoted", "pilot_weights_used_for_task")},
            "tests": 2, "failures": 0 if success else 1, "errors": 0, "skipped": 0, "all_pass": success}


def model_report(slot):
    r = fixture_report()
    r.update(schema=e.SCHEMAS["pilot"], registration="v7-pilot-002", slot=slot, execution_complete=False,
             all_pass=False, failure={"phase": "authored_failure_only"})
    r.pop("pretrained_models_opened")
    return r


def test_plan_has_no_task_authority_or_mutable_model_revision():
    plan = p.load_plan()
    assert plan["recipe"]["cpu_cores"] == 2 and plan["recipe"]["measured_steps_per_bucket"] == 3
    assert set(plan["models"]) == {"small", "base"}
    assert all(len(v["revision"]) == 40 and "model.safetensors" in v["files"] for v in plan["models"].values())
    assert all(plan[k] is False for k in p.DENIED_SCOPES)
    assert plan["pretrained_provisioning_authorized"] and plan["full_encoder_backward_on_generated_ids_authorized"]


def test_preexecution_controller_amendment_cannot_change_numerical_recipe_or_initial_plan():
    from tools.v7_dispatch_amendment import validate
    current = p.load_plan()
    assert validate(current, "pilot002", root=p.ROOT)["failed_dispatch_created_a_run"] is False
    altered = copy.deepcopy(current)
    altered["recipe"]["seed"] += 1
    with pytest.raises(ValueError, match="cannot change recipe"):
        validate(altered, "pilot002", root=p.ROOT)


def test_source_tampering_fails_before_any_model_work(monkeypatch):
    monkeypatch.setattr(p, "sha256", lambda path: "0"*64)
    with pytest.raises(ValueError, match="source pin"):
        p.load_plan()


def test_workflow_yaml_has_only_scoped_push_fixtures_and_manual_corpus_free_models():
    import yaml
    workflow = yaml.load((p.ROOT / p.WORKFLOW).read_text(), Loader=yaml.BaseLoader)
    assert set(workflow["on"]) == {"workflow_dispatch"}
    assert workflow["on"]["workflow_dispatch"]["inputs"]["stage"]["options"] == ["fixtures", "windows", "pilot"]
    assert workflow["jobs"]["fixtures"]["if"] == "inputs.stage != 'windows'"
    assert workflow["jobs"]["authored-windows"]["if"] == "inputs.stage == 'windows'"
    assert workflow["jobs"]["model"]["if"] == "github.event_name == 'workflow_dispatch' && inputs.stage == 'pilot'"
    assert workflow["jobs"]["model"]["strategy"]["fail-fast"] == "false"
    assert workflow["jobs"]["model"]["strategy"]["matrix"]["slot"] == ["small", "base"]
    assert workflow["permissions"] == {"contents": "read", "actions": "read", "issues": "write"}
    assert not ({"HF_HOME", "XDG_CACHE_HOME"} & set(workflow.get("env", {})))
    assert not ({"HF_HOME", "XDG_CACHE_HOME"} & set(workflow["jobs"]["model"].get("env", {})))
    step = next(s for s in workflow["jobs"]["model"]["steps"] if "Same fixed" in s.get("name", ""))
    assert step["shell"] == "bash" and "tee" in step["run"]


def test_existing_cache_directory_failure_is_explicit_without_model_work(tmp_path, monkeypatch):
    # Reproduces a real potential entry-path bug, NOT a diagnosis of the
    # inaccessible original job logs and never a real numerical execution.
    monkeypatch.setattr(p, "ROOT", tmp_path)
    (tmp_path / "data").mkdir()
    (tmp_path / p.PLAN).write_text('{}')
    monkeypatch.setattr(p, "context", lambda _: None)
    monkeypatch.setattr(p, "load_plan", lambda: {"registration": "v7-pilot-002"})
    monkeypatch.setattr(p, "sole_dispatch", lambda _: None)
    monkeypatch.setattr(p, "provision", lambda *a: pytest.fail("no pretrained work allowed by this fixture"))
    out = tmp_path / p.OUT / "small"
    (out / "system-cache/pip").mkdir(parents=True)
    result = p.run_pilot("small")
    assert result["all_pass"] is False and result["execution_complete"] is False
    assert result["failure"]["phase"] == "fresh destination before cache creation"
    assert result["failure"]["exception_type"] == "FileExistsError"
    assert json.loads((out / "report.json").read_text())["failure"]["exception_type"] == "FileExistsError"


def test_preinitialization_exception_was_outside_original_parent_report_try(tmp_path, monkeypatch):
    # The frozen old implementation is exercised only with authored temp dirs,
    # fake authority functions and a no-op IO hook, never real CI/model inputs.
    old = p.core
    monkeypatch.setattr(old, "ROOT", tmp_path)
    monkeypatch.setattr(old, "context", lambda _: None)
    monkeypatch.setattr(old, "load_plan", lambda: {})
    monkeypatch.setattr(old, "sole_dispatch", lambda _: None)
    monkeypatch.setattr(old, "install_io_guard", lambda: None)
    out = tmp_path / old.OUT / "small"
    (out / "system-cache/pip").mkdir(parents=True)
    with pytest.raises(FileExistsError):
        old.run_pilot("small")
    assert not (out / "report.json").exists()


@pytest.mark.parametrize("key,value", [
    ("GITHUB_ACTIONS", "false"), ("GITHUB_EVENT_NAME", "pull_request"), ("GITHUB_RUN_ATTEMPT", "2"),
    ("GITHUB_REF", "refs/heads/main"), ("SPANVER_SOURCE_SHA", "b"*40), ("SPANVER_ACCEPTANCE", "1"),
    ("SPANVER_V7_PILOT_002_STAGE", "pilot"),
])
def test_fixture_context_has_no_local_pr_retry_other_branch_or_acceptance_bypass(monkeypatch, key, value):
    ci(monkeypatch)
    monkeypatch.setenv(key, value)
    with pytest.raises(ValueError):
        p.context("fixtures")


def test_push_cannot_load_real_pretrained_models(monkeypatch):
    ci(monkeypatch)
    p.context("fixtures")
    monkeypatch.setenv("SPANVER_V7_PILOT_002_STAGE", "pilot")
    with pytest.raises(ValueError):
        p.context("pilot")
    monkeypatch.setenv("GITHUB_EVENT_NAME", "workflow_dispatch")
    p.context("pilot")


def test_real_entry_stops_before_plan_or_model_when_not_in_ci(monkeypatch):
    monkeypatch.delenv("GITHUB_ACTIONS", raising=False)
    monkeypatch.setattr(p, "load_plan", lambda: pytest.fail("plan opened before context"))
    monkeypatch.setattr(p, "provision", lambda *a: pytest.fail("pretrained work before context"))
    with pytest.raises(ValueError):
        p.run_pilot("small")


def test_dispatch_is_source_bound_and_cannot_repeat_or_reopen(tmp_path, monkeypatch):
    ci(monkeypatch, "pilot")
    (tmp_path / "data").mkdir()
    (tmp_path / p.PLAN).write_text("{}")
    monkeypatch.setenv("SPANVER_V7_PILOT_002_PLAN_SHA256", p.sha256(tmp_path / p.PLAN))
    run = {"id": 100, "head_branch": p.BRANCH, "display_title": "V7 corpus-free engineering / pilot / v7-pilot-002",
           "path": p.WORKFLOW, "head_sha": "a"*40, "event": "workflow_dispatch", "run_attempt": 1}
    history = {"total_count": 1, "workflow_runs": [run]}
    def gh(path):
        return run if path == "actions/runs/100" else history
    p.sole_dispatch({"registration": "v7-pilot-002"}, root=tmp_path, gh=gh)
    history["workflow_runs"].append({**run, "id": 101})
    history["total_count"] = 2
    with pytest.raises(ValueError):
        p.sole_dispatch({"registration": "v7-pilot-002"}, root=tmp_path, gh=gh)
    history.update(total_count=1, workflow_runs=[run])
    (tmp_path / "data/v7_engineering_pilot_002_receipt.json").write_text("{}")
    with pytest.raises(ValueError):
        p.sole_dispatch({"registration": "v7-pilot-002"}, root=tmp_path, gh=gh)


def test_io_guard_denies_task_files_aliases_and_other_experiments_but_allows_own_outputs(tmp_path):
    script = r'''
import sys
from pathlib import Path
from tools.v7_engineering_pilot_002 import install_io_guard
root=Path(sys.argv[1]);(root/'Dataset').mkdir();(root/'models').mkdir();(root/'data').mkdir()
(root/'out/other').mkdir(parents=True);(root/'out/v7-engineering-pilot').mkdir()
for name in ('Dataset/example.jsonl','models/config.json','data/unregistered.json','out/other/report.json','task.onnx'):
    (root/name).write_text('authored synthetic fixture')
(root/'alias.json').symlink_to(root/'Dataset/example.jsonl')
install_io_guard(root=root)
for name in ('Dataset/example.jsonl','models/config.json','data/unregistered.json','out/other/report.json','alias.json','task.onnx'):
    try:(root/name).read_text()
    except PermissionError:pass
    else:raise AssertionError('pilot IO guard bypass')
(root/'out/v7-engineering-pilot/own.json').write_text('{}')
assert (root/'out/v7-engineering-pilot/own.json').read_text()=='{}'
print('authored pilot isolation passed')
'''
    run = subprocess.run([sys.executable, "-c", script, str(tmp_path)], text=True, capture_output=True, check=True)
    assert "authored pilot isolation passed" in run.stdout


def test_offline_scope_denies_network_and_restores_it():
    import socket
    previous = socket.create_connection
    with p.offline():
        with pytest.raises(PermissionError):
            socket.create_connection(("example.invalid", 443))
    assert socket.create_connection is previous


def test_no_import_of_legacy_numerical_main_or_train_val_registry():
    tree = ast.parse((p.ROOT / "tools/v7_engineering_pilot_002.py").read_text())
    modules = {n.module for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)}
    assert "tools.training_registry" not in modules and "tools.stage1_modern_encoder" not in modules
    assert not any("cand_oof" in (m or "") or "run_contract40" in (m or "") for m in modules)


@pytest.mark.parametrize("key", ["corpora_opened", "task_training_performed", "task_quality_measured", "VAL_or_held_opened",
                                 "contract_speed_gate_measured", "runtime_promoted", "pilot_weights_used_for_task"])
def test_transport_cannot_turn_pilot_into_contract_acceptance(key):
    report = fixture_report()
    report[key] = True
    with pytest.raises(ValueError):
        e.validate(report)


def test_fake_green_or_raw_text_payload_rejected():
    report = fixture_report()
    report["failures"] = 1
    with pytest.raises(ValueError):
        e.validate(report)
    report = fixture_report()
    report["document_text"] = "forbidden plaintext payload"
    with pytest.raises(ValueError):
        e.validate(report)
    report = model_report("small")
    report["all_pass"] = True
    with pytest.raises(ValueError):
        e.validate(report)


def fake_transport(reports, *, title="pilot", bot="github-actions[bot]", head=None):
    from tools import auto_v6_evidence as a
    from tools import stage1_evidence as bridge
    comments = []
    for report in reports:
        raw = a.canonical({"report": report, "aggregate_public_files": {}})
        frame = {"schema": "stage1-aggregate-frame-v1", "run_id": "100", "head_sha": head or "a"*40,
                 "part": 1, "parts": 1, "bytes": len(raw), "sha256": a.sha(raw), "data": a.b64(zlib.compress(raw))}
        comments.append({"body": bridge.MARKER+'\n```json\n'+json.dumps(frame)+'\n```', "user": {"login": bot}})
    run = {"path": p.WORKFLOW, "head_branch": p.BRANCH, "run_attempt": 1, "status": "completed",
           "event": "push" if title == "fixtures" else "workflow_dispatch",
           "display_title": f"V7 corpus-free engineering / {title} / v7-pilot-002", "head_sha": "a"*40,
           "created_at": "2026-12-03T00:00:00Z", "conclusion": "failure"}
    def gh(path):
        if path == "actions/runs/100":return run
        if path.startswith("issues/28/comments?"):return comments
        if path.endswith("/artifacts?per_page=100"):return {"total_count": 0, "artifacts": []}
        if path.endswith("/jobs?per_page=100"):return {"total_count": 0, "jobs": []}
        raise AssertionError("unexpected authored API path")
    return gh


def test_transport_can_archive_two_honest_technical_failures_without_retry(tmp_path):
    e.fetch(100, tmp_path, gh=fake_transport([fixture_report(), model_report("small"), model_report("base")]))
    assert json.loads((tmp_path / "small.json").read_text())["all_pass"] is False
    assert json.loads((tmp_path / "base.json").read_text())["all_pass"] is False
    meta = json.loads((tmp_path / "_verified-run.json").read_text())
    assert meta["aggregate_authenticated"] and meta["task_or_speed_acceptance_claimed"] is False


@pytest.mark.parametrize("kwargs", [{"bot": "not-ci"}, {"head": "b"*40}])
def test_transport_rejects_spoofed_bot_or_source_head(tmp_path, kwargs):
    with pytest.raises(ValueError):
        e.fetch(100, tmp_path, gh=fake_transport([fixture_report()], title="fixtures", **kwargs))


def tiny():
    torch = pytest.importorskip("torch")
    from transformers import ModernBertConfig, ModernBertModel
    torch.set_num_threads(1)
    torch.manual_seed(23)
    config = ModernBertConfig(vocab_size=32, hidden_size=16, intermediate_size=32, num_hidden_layers=2,
        num_attention_heads=2, max_position_embeddings=128, local_attention=8, global_attn_every_n_layers=2,
        reference_compile=False, attention_dropout=0., embedding_dropout=0., mlp_dropout=0.,
        pad_token_id=0, cls_token_id=1, sep_token_id=2)
    config._attn_implementation = "eager"
    from spanver.v7_token_model import build_token_classifier
    return build_token_classifier(ModernBertModel(config))


def test_fabricated_ids_reproducible_and_loss_masks_context_and_padding():
    torch = pytest.importorskip("torch")
    model = tiny()
    a = p.generated_inputs(model.encoder.config, [2, 24], 3)
    b = p.generated_inputs(model.encoder.config, [2, 24], 3)
    assert all(torch.equal(x, y) for x, y in zip(a, b))
    ids, mask, labels = a
    assert ids.shape == mask.shape == labels.shape == (2, 24)
    assert torch.all(labels[:, :13] == -100) and torch.all(labels[mask == 0] == -100)
    assert (labels == 1).any() and (labels == 0).any()


def test_tiny_authored_full_backward_records_every_warmup_and_measured_step():
    recipe = {**p.RECIPE, "buckets": [[1, 16], [2, 24]], "warmup_steps_per_bucket": 1, "measured_steps_per_bucket": 2}
    result = p.profile_backward(tiny(), recipe)
    assert result["optimizer_steps_total_including_warmups"] == 6
    assert result["all_parameters_trainable"] and all(result["first_last_head_parameter_probes_changed"].values())
    assert all(len(row["all_measured_steps"]) == 2 and len(row["all_warmup_steps"]) == 1 for row in result["buckets"])
    assert result["task_fit"] is False and result["epoch_or_dataset_throughput_claimed"] is False


def test_tiny_native_to_dynamic_shape_onnx_and_real_int8_offline_reload(tmp_path):
    pytest.importorskip("onnx")
    pytest.importorskip("onnxruntime")
    class AuthoredTokenizer:
        def save_pretrained(self, path):
            (tmp_path / "export/tokenizer-authored-fixture.json").write_text('{}')
    recipe = {**p.RECIPE, "export_shape": [1, 16], "parity_shapes": [[1, 12], [2, 24], [1, 32]],
              "ort_intra_threads": 1, "inference_repeats": 1, "inference_warmups": 1}
    with p.offline():
        report = p.export_onnx(tiny(), AuthoredTokenizer(), tmp_path / "export", recipe)
    assert report["native_fp32_parity_pass"] and report["int8_offline_reload_exact"]
    assert report["int8_operators"]["MatMulInteger"] > 0 and report["standalone_budget_met"]
    assert report["quality_preservation_measured"] is False and report["ensemble_budget_certified"] is False
    assert len(report["parity_and_forward_only_timings"]) == 3
