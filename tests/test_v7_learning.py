# SPDX-License-Identifier: MIT
"""Only authored tiny packets/models. No real gold, corpus or pretrained IO."""
import io
import json
from pathlib import Path
import zipfile

import pytest

from tools import v7_learning as m
from test_v7_inputs import row, packet


def sample(answer, probabilities):
    from spanver.evaluate import token_positions
    offsets = [(a, b + 1) for a, b in token_positions(answer)]
    assert len(offsets) == len(probabilities)
    return {"offsets": offsets, "probabilities": probabilities}


def test_native_decoder_uses_original_unicode_inclusive_coordinates():
    answer = "Да нет."
    actual = m.decode(answer, sample(answer, [.1, .9]), .5)
    assert [(s["start"], s["end"], s["text"]) for s in actual] == [(3, 6, "нет.")]
    assert m.decode(answer, sample(answer, [1., 1.]), None) == []


def test_threshold_is_selected_on_supplied_calibration_not_outer_labels():
    rows = [{"pair_id": "authored-C-positive", "model_output": "А Б", "spans": [{"start": 0, "end": 0, "type": "number"}]},
            {"pair_id": "authored-C-clean", "model_output": "В Г", "spans": []}]
    scores = {rows[0]["pair_id"]: sample("А Б", [.9, .1]), rows[1]["pair_id"]: sample("В Г", [.8, .8])}
    choice, raw = m.choose_threshold(rows, scores)
    assert choice["threshold"] == .9 and not choice["outer_labels_used"]
    assert choice["calibration_SpanF1"] == 1. and choice["calibration_tokenFPR"] == 0.
    assert raw.shape == (102, 2, 7)
    assert raw[choice["grid_index"]].sum(axis=0).tolist() == [1, 0, 0, 1, 0, 0, 3]


def test_explicit_empty_endpoint_handles_exactly_one_probability():
    rows = [{"pair_id": "authored-C", "model_output": "А", "spans": []}]
    choice, _ = m.choose_threshold(rows, {"authored-C": sample("А", [1.])})
    assert choice["threshold"] is None and choice["all_empty"]
    assert choice["calibration_tokenFPR"] == 0.


def test_contract_seven_counts_do_not_confuse_pair_fpr_with_token_fpr():
    q = {"model_output": "один два три", "spans": []}
    counts = m.seven_counts(q, [{"start": 0, "end": 3, "type": "number"}])
    assert counts == [0, 1, 0, 0, 1, 0, 2]


def test_authentication_failure_does_not_start_gold_payload_transport(tmp_path, monkeypatch):
    def refuse():
        raise ValueError("authored source identity mismatch")
    monkeypatch.setattr(m, "authenticate_source", refuse)
    def no_download(*_, **__):
        raise AssertionError("payload download before source authentication")
    monkeypatch.setattr(m.subprocess, "run", no_download)
    with pytest.raises(ValueError, match="source identity"):
        m.load_gold(tmp_path)
    assert not list(tmp_path.rglob("*.zip")) and not list(tmp_path.rglob("gold-qc.json"))


def test_only_exact_train_zip_member_is_parsed_and_actual_operation_is_logged(tmp_path, monkeypatch):
    from tools import v7_train_inputs as reader
    rows = [row(f"authored-learning-{i}") for i in range(10)]
    raw, contract = packet(rows)
    memory = io.BytesIO()
    with zipfile.ZipFile(memory, "w") as archive:
        archive.writestr("registry/gold-qc.json", raw)
        archive.writestr("registry/train-qc.json", b"DO NOT PARSE OR EXTRACT THIS SIBLING")
    monkeypatch.setattr(m, "ROOT", tmp_path)
    monkeypatch.setattr(m, "GOLD_CONTRACT", contract)
    monkeypatch.setattr(reader, "GOLD_CONTRACT", contract)
    monkeypatch.setattr(m, "authenticate_source", lambda: {"source": "authored-only"})
    monkeypatch.setattr(m, "source_inventory", lambda: {"authored.py": "a" * 64})
    for key, value in {"SPANVER_ACCEPTANCE": "1", "GITHUB_ACTIONS": "true", "GITHUB_EVENT_NAME": "workflow_dispatch",
                       "GITHUB_RUN_ID": "12345", "GITHUB_SHA": "a" * 40}.items():
        monkeypatch.setenv(key, value)
    def download(args, *, stdout, check):
        assert args[:2] == ["gh", "api"] and check
        journal = tmp_path / "source/gold-access.jsonl"
        assert json.loads(journal.read_text().splitlines()[0])["phase"] == "artifact_intent_before_download"
        stdout.write(memory.getvalue())
    monkeypatch.setattr(m.subprocess, "run", download)
    path = tmp_path / "data/protected_fingerprints.json"
    path.parent.mkdir()
    path.write_text(json.dumps({"roles": {"opaque": {"pair_ids": ["forbidden"], "document_keys": []}}}))
    actual, info = m.load_gold(tmp_path / "source")
    assert actual == rows and not (tmp_path / "source/registry/train-qc.json").exists()
    events = [json.loads(line) for line in (tmp_path / "source/gold-access.jsonl").read_text().splitlines()]
    assert [e["phase"] for e in events] == ["artifact_intent_before_download", "intent", "authorized"]
    assert events[1]["operation"] == "v7-gold551-curriculum-and-disjoint-OOF-read"
    assert "examples" not in info["QC"] and "repeated_pair_ids" not in info["QC"]


@pytest.mark.parametrize("gamma", [0., 2.])
def test_tiny_authored_modernbert_executes_new_curriculum_driver(tmp_path, monkeypatch, gamma):
    import torch
    from transformers import ModernBertConfig, ModernBertModel
    from spanver.v7_token_model import build_token_classifier
    from spanver.v7_windows import TokenStream, build_window_plan
    old_deterministic, old_threads = torch.are_deterministic_algorithms_enabled(), torch.get_num_threads()
    torch.use_deterministic_algorithms(True)
    torch.set_num_threads(2)
    torch.manual_seed(123)
    try:
        config = ModernBertConfig(vocab_size=32, hidden_size=8, intermediate_size=16, num_hidden_layers=2,
            num_attention_heads=2, max_position_embeddings=64, local_attention=8, global_attn_every_n_layers=2,
            pad_token_id=0, cls_token_id=1, sep_token_id=2, reference_compile=False)
        config._attn_implementation = "eager"
        model = build_token_classifier(ModernBertModel(config)).train()
        context = TokenStream("А Б В", [3, 4, 5], [(0, 1), (2, 3), (4, 5)])
        answer = TokenStream("Г Д Е", [6, 7, 8], [(0, 1), (2, 3), (4, 5)])
        plan = build_window_plan(context, answer, cls_id=1, sep_id=2, max_length=16,
            context_capacity=8, answer_capacity=5, context_overlap=0, answer_overlap=0)
        def encoded(_):
            return plan, torch.tensor([0, 1, 0], dtype=torch.long)
        phases = [{"phase": "authored-gold-and-replay", "epochs": 1, "members": [
            {"pair_id": "authored-gold", "source": "gold", "weight": 8.},
            {"pair_id": "authored-replay", "source": "synthetic", "weight": 1.}]}]
        monkeypatch.setattr(m, "source_inventory", lambda: {"authored.py": "a" * 64})
        monkeypatch.setattr(m, "read", lambda _: {"models": {"small": {"files": {"tokenizer.json": {"sha256": "b" * 64}}}}})
        monkeypatch.setitem(m.RECIPE, "gamma", gamma)
        monkeypatch.setitem(m.RECIPE, "effective_batch_size", 1)
        monkeypatch.setitem(m.RECIPE, "gold_max_updates", 2)
        actual = m.fit(model, encoded, phases, {"name": "authored-only"}, tmp_path / "fit",
            seconds=10., input_identity={"authored": True}, checkpoint=True)
        assert actual["complete_schedule"] and actual["optimizer_updates"] == 2
        assert len(actual["checkpoint_continuations"]) == 1
        continuation = actual["checkpoint_continuations"][0]
        assert continuation["same_signature_after_restore"] and continuation["restored_next_batch"] == 1
        assert actual["checkpoint"]["manifest"]["next_batch"] == 2
        assert actual["consumed_unique_gold_pairs"] == actual["consumed_unique_synthetic_pairs"] == 1
        assert actual["committed_counts"]["gold_pairs"] == actual["committed_counts"]["synthetic_pairs"] == 1
        assert actual["all_parameters_trainable"] and actual["initial_model_sha256"] != actual["final_model_sha256"]
        assert all(p["before"] != p["after"] for p in actual["encoder_and_head_probe_changes"].values())
    finally:
        torch.use_deterministic_algorithms(old_deterministic)
        torch.set_num_threads(old_threads)


def test_decoder_policy_is_calibrated_on_C_with_raw_counts_and_no_true_type_routing():
    from spanver.v7_decoding import decode_policy
    rows = [{"pair_id": "authored-C-merged", "model_output": "А Б В",
             "spans": [{"start": 0, "end": 4, "type": "contradiction"}]},
            {"pair_id": "authored-C-clean-words", "model_output": "Г Д Е", "spans": []}]
    scores = {rows[0]["pair_id"]: sample("А Б В", [.9, .1, .9]),
              rows[1]["pair_id"]: sample("Г Д Е", [.2, .2, .2])}
    selected, raw, grid = m.choose_decoder(rows, scores)
    assert selected["decoder"]["merge_gap_tokens"] == 1
    assert selected["calibration_SpanF1"] == 1. and selected["calibration_tokenFPR"] == 0.
    assert not selected["outer_labels_used"] and not selected["per_type_thresholds"]
    assert raw.shape == (1213, 2, 7) and len(grid) == selected["candidate_grid_size"] == 1213
    assert raw[selected["grid_index"]].sum(axis=0).tolist() == [1, 0, 0, 3, 0, 0, 3]
    frozen = decode_policy("А Б В", scores[rows[0]["pair_id"]], selected)
    assert [(span["start"], span["end"]) for span in frozen] == [(0, 4)]
    assert frozen[0]["type"] == "unsupported_addition"  # Never borrow true contradiction type.


def test_calibrated_decoder_keeps_one_explicit_empty_endpoint_available():
    rows = [{"pair_id": "authored-clean", "model_output": "А", "spans": []}]
    policy, _, _ = m.choose_decoder(rows, {"authored-clean": sample("А", [1.])})
    assert policy["threshold"] is None and policy["all_empty"]


def test_twenty_k_selection_authenticates_extension_not_original_generation(monkeypatch):
    spec = m.SYNTHETIC_SOURCES[20016]
    paths = []
    receipt = {"run_id": 20016, "head_sha": "e" * 40, "report_sha256": "c" * 64,
               "all_artifacts": [{"id": 23, "name": "v7-synthetic-20k", "digest": "sha256:" + "d" * 64}]}
    report = {"total_train_pairs": 20016}
    def read(path):
        paths.append(str(path.relative_to(m.ROOT)))
        return receipt if paths[-1] == spec["receipt"] else report
    run = {"id": 20016, "head_sha": receipt["head_sha"], "status": "completed", "conclusion": "success",
           "run_attempt": 1, "event": "workflow_dispatch", "head_branch": "arena/a09b0669-smarty-chumkov",
           "path": ".github/workflows/v7-pilot-log-diagnostic.yml"}
    artifact = {"id": 23, "digest": receipt["all_artifacts"][0]["digest"], "expired": False,
                "workflow_run": {"id": 20016, "head_sha": receipt["head_sha"]}}
    monkeypatch.setattr(m, "read", read)
    monkeypatch.setattr(m, "sha256", lambda _: "c" * 64)
    monkeypatch.setattr(m, "gh", lambda path: run if path == "actions/runs/20016" else artifact)
    assert m.generation_source(20016) == (receipt, report, artifact)
    assert paths == [spec["receipt"], spec["report"]]


def test_extension_loader_reads_only_exact_train_member_with_its_own_count_schema(tmp_path, monkeypatch):
    # Two authored bytes-only rows stand in for the extension schema; no20k
    # corpus is manufactured or opened in this regression test.
    rows = [{"pair_id": "authored-a", "split": "train"}, {"pair_id": "authored-b", "split": "train"}]
    path = tmp_path / "synthetic_train_20016.jsonl"
    path.write_text("".join(json.dumps(row) + "\n" for row in rows))
    import hashlib
    report = {"total_train_pairs": 2, "outputs": {path.name: {
        "bytes": path.stat().st_size, "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}}}
    monkeypatch.setattr(m, "OUT", tmp_path)
    monkeypatch.setitem(m.SYNTHETIC_SOURCES, 2, m.SYNTHETIC_SOURCES[20016])
    monkeypatch.setattr(m, "generation_source", lambda count: ({"run_id": 20016}, report, {"id": 23}))
    monkeypatch.setattr(m.subprocess, "run", lambda *a, **k: pytest.fail("unexpected download"))
    loaded, source = m.load_synthetic(tmp_path, download=False, pairs=2)
    assert loaded == rows and source == report
    event = json.loads((tmp_path / "input-access.jsonl").read_text().splitlines()[0])
    assert event["member"] == "synthetic_train_20016.jsonl" and event["expected_pairs"] == 2


def test_shared_initialization_path_performs_no_new_synthetic_fit(tmp_path, monkeypatch):
    reference = {"run": {"id": 123}, "artifact": {"id": 456},
        "actual_fit": {"optimizer_updates": 25, "consumed_unique_synthetic_pairs": 200}}
    monkeypatch.setattr(m, "OUT", tmp_path)
    monkeypatch.setitem(m.RECIPE, "shared_pretrain_receipt", "authored-only")
    monkeypatch.setattr(m, "shared_pretrain_source", lambda: reference)
    monkeypatch.setattr(m, "source_inventory", lambda: {"authored-only": "a" * 64})
    published = []
    monkeypatch.setattr(m, "public", lambda report, name: published.append((report, name)))
    def no_fit(*args, **kwargs):
        pytest.fail("shared initialization must not provision a model or fit synthetic again")
    monkeypatch.setattr(m, "fit", no_fit)
    monkeypatch.setattr(m, "provision_small", no_fit)
    result = m.pretrain()
    assert not result["pretrain_fit_performed_in_this_run"] and result["new_synthetic_optimizer_updates"] == 0
    assert result["upstream_actual_synthetic_updates"] == 25 and result["upstream_actual_synthetic_unique"] == 200
    assert published[0][1] == "pretrain-reuse" and (tmp_path / "pretrain/shared-pretrain-reference.json").is_file()


def test_changed_shared_report_is_rejected_before_model_asset_is_read(monkeypatch):
    monkeypatch.setitem(m.RECIPE, "shared_pretrain_receipt", "authored-only")
    monkeypatch.setattr(m, "read", lambda _: {"authored": "changed"})
    monkeypatch.setattr(m, "shared_pretrain_source", lambda: {"report_canonical_sha256": "0" * 64})
    monkeypatch.setattr(m, "sha256", lambda _: pytest.fail("changed parent report must stop before model asset read"))
    with pytest.raises(ValueError, match="downloaded shared pretrain report differs"):
        m.verified_pretrain()
