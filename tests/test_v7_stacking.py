# SPDX-License-Identifier: MIT
"""Authored tiny strings and probabilities only; no corpus/pretrained IO."""
from copy import deepcopy
import json
import pytest

from spanver import v7_stacking as s
from spanver.v7_inputs import nested_graph
from tools.v7_learning_recipes import WAVE1, STACKED, recipe_for, arm_specs


def fixture():
    rows = [{"pair_id": f"authored-stack-{i}", "document_text": f"Авторский документ номер {i}.",
             "doc_id": f"authored-stack-doc-{i}", "model_output": "А Б В", "split": "train",
             "spans": [{"start": 2, "end": 2, "text": "Б", "type": "entity"}]} for i in range(15)]
    chain = nested_graph(rows)["chains"][0]
    def scores(ids):
        return {base: {pid: {"offsets": [(0, 1), (2, 3), (4, 5)], "probabilities": values} for pid in ids}
                for base, values in (("encoder", [.5, .5, .5]), ("lexical", [.1, .9, .1]))}
    records = [{"inner_fold": node["inner_fold"], "node": deepcopy(node),
                "fit_gold_ids": {base: list(node["fit_gold_ids"]) for base in ("encoder", "lexical", "idf")},
                "shared_pretrain_gold_labels_used": False, "scores": scores(node["predict_ids"])}
               for node in chain["inner_OOF"]]
    refit = {"fit_gold_ids": {base: list(chain["A_fit_ids"]) for base in ("encoder", "lexical", "idf")},
             "shared_pretrain_gold_labels_used": False, "scores": scores(chain["C_calibration_ids"] + chain["outer_target_ids"])}
    return rows, chain, records, refit


def test_real_inner_partition_required_and_meta_uses_A_only():
    rows, chain, records, refit = fixture()
    validation = s.validate_exclusions(rows, chain, records, refit)
    assert validation["A_meta_pairs"] == len(chain["A_fit_ids"])
    assert validation["inner_nodes"] == 3 and not validation["outer_T_or_C_in_base_or_meta_fit"]
    a_rows = [r for r in rows if r["pair_id"] in set(chain["A_fit_ids"])]
    meta, matrix = s.fit_meta(a_rows, records)
    assert meta["fit_A_pairs"] == len(a_rows) and meta["C_or_T_used_for_meta_fit"] is False
    assert matrix["weights"].sum() == pytest.approx(len(a_rows))
    assert meta["coefficients"][0] > 0 and abs(meta["coefficients"][1]) < 1e-12  # Authored useless DL, not real result.
    out = s.apply_meta(refit["scores"]["encoder"], refit["scores"]["lexical"], meta)
    assert set(out) == set(chain["C_calibration_ids"] + chain["outer_target_ids"])
    assert all(v["probabilities"][1] > v["probabilities"][0] for v in out.values())
    with pytest.raises(ValueError, match="exactly the complete A-inner"):
        s.fit_meta(rows, records)  # Adding C/T labels never becomes a meta-fit shortcut.


@pytest.mark.parametrize("base", ["encoder", "lexical", "idf"])
def test_outer_pooled_or_IDF_leakage_cannot_be_relabelled_inner_OOF(base):
    rows, chain, records, refit = fixture()
    records[0]["fit_gold_ids"][base].append(chain["outer_target_ids"][0])
    with pytest.raises(ValueError, match="both bases/IDF"):
        s.validate_exclusions(rows, chain, records, refit)


@pytest.mark.parametrize("fault", ["missing", "duplicate", "gold-pretrain", "refit-on-C", "incomplete-predictions"])
def test_incomplete_or_nonexcluded_fit_ledger_fails(fault):
    rows, chain, records, refit = fixture()
    if fault == "missing": records.pop()
    elif fault == "duplicate": records[1] = deepcopy(records[0])
    elif fault == "gold-pretrain": records[0]["shared_pretrain_gold_labels_used"] = True
    elif fault == "refit-on-C": refit["fit_gold_ids"]["encoder"].append(chain["C_calibration_ids"][0])
    else: records[0]["scores"]["encoder"].pop(chain["inner_OOF"][0]["predict_ids"][0])
    with pytest.raises(ValueError): s.validate_exclusions(rows, chain, records, refit)


def test_C_T_labels_do_not_change_inner_features_meta_or_predictions():
    rows, chain, records, refit = fixture()
    first, _ = s.fit_meta([r for r in rows if r["pair_id"] in set(chain["A_fit_ids"])], records)
    altered = deepcopy(rows)
    for row in altered:
        if row["pair_id"] not in chain["A_fit_ids"]: row["spans"] = []
    assert s.validate_exclusions(altered, chain, records, refit)
    second, _ = s.fit_meta([r for r in altered if r["pair_id"] in set(chain["A_fit_ids"])], records)
    assert first == second


def test_existing_six_recipes_unchanged_and_only_explicit_suffix_fits_inner_meta():
    assert len(STACKED) == len(WAVE1) == 6
    for name, parent in STACKED.items():
        old, new = recipe_for(parent), recipe_for(name)
        assert not old["learned_meta_head"] and "require_completed_diagnostics" not in old
        assert new["learned_meta_head"] and new["require_completed_diagnostics"]
        assert new["shared_pretrain_receipt"] == old["shared_pretrain_receipt"]
        assert new["gamma"] == old["gamma"] and new["gold_replay_epochs"] == old["gold_replay_epochs"]
        arms = arm_specs(new)
        assert len(arms) == 6 and sum(a["score_source"] == "nested_stack" for a in arms.values()) == 2
        assert all(a["eligible_for_final_ensemble"] for a in arms.values() if a["score_source"] == "nested_stack")


def test_missing_diagnostics_prevents_next_fit_before_any_data_model_IO(tmp_path, monkeypatch):
    from tools import v7_learning as l
    monkeypatch.setattr(l, "ROOT", tmp_path)
    monkeypatch.setattr(l, "OUT", tmp_path / "new-learning")
    monkeypatch.setitem(l.RECIPE, "require_completed_diagnostics", True)
    def forbidden(*args, **kwargs): pytest.fail("next fit/data/model access before complete diagnostic receipt")
    for name in ("gh", "fit", "pretrain", "load_gold", "provision_small"):
        monkeypatch.setattr(l, name, forbidden)
    published = []
    monkeypatch.setattr(l, "public", lambda report, name: published.append(report))
    with pytest.raises(FileNotFoundError): l.run("pretrain")
    assert len(published) == 1 and not published[0]["all_pass"]


def test_diagnostic_gate_accepts_completed_measurement_not_an_F1_waiver(tmp_path, monkeypatch):
    from tools import v7_learning as l
    from tools.protocol_common import sha256
    run = {"id": 47718824366, "head_sha": "3ced59ec96c561e207e8c6b1e42f3249d0e9e9fc", "run_attempt": 1,
           "status": "completed", "conclusion": "success", "head_branch": "arena/a09b0669-smarty-chumkov",
           "event": "workflow_dispatch", "path": ".github/workflows/v7-pilot-log-diagnostic.yml"}
    common = {"provenance": {"run_id": str(run["id"]), "sha": run["head_sha"]}, "all_pass": True, "VAL_or_held_opened": False}
    reports = {}
    for name, body in {"synthetic-dev": {"schema": "v7-learning-diagnostic-synthetic-dev-v1", "evaluated_pairs": 1008, "new_optimizer_updates": 0},
                       "gold-OOF": {"schema": "v7-learning-diagnostic-gold-OOF-v1", "completed_outer_folds": list(range(5)), "OOF_pairs": 551,
                                    "OOF_spans": 213, "original_OOF_exact_prediction_count_parity": True}}.items():
        # Tiny aggregate metadata fixture; no actual1008/551-row data made/read.
        path = tmp_path / f"docs/reports/v7-evidence/learning-diagnostic-001/{name}.json"
        path.parent.mkdir(parents=True, exist_ok=True); path.write_text(json.dumps({**common, **body}))
        reports[name] = {"path": str(path.relative_to(tmp_path)), "sha256": sha256(path)}
    receipt = tmp_path / "data/v7_learning_diagnostic_001_receipt.json"; receipt.parent.mkdir()
    receipt.write_text(json.dumps({"schema": "v7-learning-diagnostic-receipt-v1", "run": run,
                                  "diagnostics_1_and_2_complete": True, "reports": reports}))
    monkeypatch.setattr(l, "ROOT", tmp_path); monkeypatch.setattr(l, "gh", lambda _: run)
    assert l.require_completed_diagnostics()["completed_measurement_not_quality_waiver"]
    run["status"] = "in_progress"; run["conclusion"] = None
    with pytest.raises(ValueError, match="complete exact-source"): l.require_completed_diagnostics()


def test_tiny_authored_nested_driver_executes_three_real_random_encoder_fits(tmp_path, monkeypatch):
    """CI-only tiny RANDOM weights; authored lexical stub, never a real model.

    Executes the actual new nested orchestrator, optimizer/checkpoint/inference
    and meta fit. No native snapshot/corpus may be provisioned by this test.
    """
    import torch
    from safetensors.torch import save_file
    from transformers import ModernBertConfig, ModernBertModel
    from spanver.v7_token_model import build_token_classifier
    from spanver.v7_windows import TokenStream, build_window_plan
    from tools import v7_learning as l
    from tools import v7_engineering_pilot as pilot
    from tools.protocol_common import write_json
    old_deterministic, old_threads = torch.are_deterministic_algorithms_enabled(), torch.get_num_threads()
    torch.use_deterministic_algorithms(True); torch.set_num_threads(2); torch.manual_seed(123)
    try:
        config = ModernBertConfig(vocab_size=32, hidden_size=8, intermediate_size=16, num_hidden_layers=2,
            num_attention_heads=2, max_position_embeddings=64, local_attention=8, global_attn_every_n_layers=2,
            pad_token_id=0, cls_token_id=1, sep_token_id=2, reference_compile=False)
        config._attn_implementation = "eager"
        initial = build_token_classifier(ModernBertModel(config)).train()
        pre_dir = tmp_path / "pretrain"; pre_dir.mkdir()
        save_file({n: t.detach().contiguous() for n,t in initial.state_dict().items()}, str(pre_dir / "model.safetensors"))
        pre = {"fit": {"final_model_sha256": l.tensor_sha(initial.state_dict())}, "model_file": {"sha256": "a" * 64}}
        rows, chain, _, _ = fixture(); by_id = {r["pair_id"]:r for r in rows}
        context = TokenStream("Г Д Е", [3, 4, 5], [(0, 1), (2, 3), (4, 5)])
        answer = TokenStream("А Б В", [6, 7, 8], [(0, 1), (2, 3), (4, 5)])
        plan = build_window_plan(context, answer, cls_id=1, sep_id=2, max_length=16,
            context_capacity=8, answer_capacity=5, context_overlap=0, answer_overlap=0)
        def encoded(_): return plan, torch.tensor([0, 1, 0], dtype=torch.long)
        fresh, lex_fit_ids = [], []
        def native(_):
            fresh.append(True)
            return ModernBertModel(config), None, {"authored_random_only": True}
        def lexical(fitting, targets, token_scores, directory, fold_index):
            ids = [r["pair_id"] for r in fitting]; lex_fit_ids.append(ids)
            assert not set(ids) & set(chain["C_calibration_ids"] + chain["outer_target_ids"])
            directory.mkdir(parents=True)
            write_json(directory / "membership.json", {"fit_gold_ids": ids, "authored_lexical_stub": True})
            return {r["pair_id"]: {"offsets": token_scores[r["pair_id"]]["offsets"], "probabilities": [.1, .9, .1]} for r in targets}, {
                "new_model_sha256": "b" * 64, "new_idf_sha256": "c" * 64}
        monkeypatch.setattr(l, "ROOT", tmp_path); monkeypatch.setattr(l, "OUT", tmp_path)
        monkeypatch.setattr(l, "require_completed_diagnostics", lambda: {"authored_mock_gate_only": True})
        monkeypatch.setattr(l, "source_inventory", lambda: {"authored-random-only": "d" * 64})
        monkeypatch.setattr(l, "read", lambda _: {"models": {"small": {"files": {"tokenizer.json": {"sha256": "e" * 64}}}}})
        monkeypatch.setattr(pilot, "load_native", native); monkeypatch.setattr(l, "lexical_scores", lexical)
        monkeypatch.setattr(l, "provision_small", lambda: pytest.fail("real model provisioning in authored nested test"))
        for key, value in {"effective_batch_size": 2, "gold_max_updates": 2, "gold_replay_epochs": 1,
                           "gamma": 0., "gold_training_seconds": 10.}.items():
            monkeypatch.setitem(l.RECIPE, key, value)
        refit_scores = {base: {pid: {"offsets": [(0, 1), (2, 3), (4, 5)], "probabilities": probs}
                              for pid in chain["C_calibration_ids"] + chain["outer_target_ids"]}
                        for base, probs in (("encoder", [.4, .6, .4]), ("lexical", [.1, .9, .1]))}
        output, evidence = l.nested_stacking(rows, chain, [], encoded, pre, refit_scores, tmp_path / "nested")
        assert len(fresh) == len(lex_fit_ids) == 3
        assert lex_fit_ids == [node["fit_gold_ids"] for node in chain["inner_OOF"]]
        assert set(output) == set(chain["C_calibration_ids"] + chain["outer_target_ids"])
        assert evidence["executed_inner_encoder_nodes"] == evidence["executed_inner_lexical_IDF_nodes"] == 3
        assert evidence["meta_fit_summary"]["fit_A_pairs"] == len(chain["A_fit_ids"])
        assert all(f["optimizer_updates"] == 2 for f in evidence["inner_actual_counts"])
        assert all(len(json.loads((tmp_path / f"nested/inner-{i}/fit/fit.json").read_text())["checkpoint_continuations"]) == 1 for i in range(3))
        assert not evidence["validation"]["outer_T_or_C_in_base_or_meta_fit"]
    finally:
        torch.use_deterministic_algorithms(old_deterministic); torch.set_num_threads(old_threads)
