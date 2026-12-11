# SPDX-License-Identifier: MIT
"""Only authored miniature strings/probabilities; no real corpus/model IO."""
import pytest
from tools import v7_diagnostics as d


def scored(answer, values):
    from spanver.evaluate import token_positions
    return {"offsets": [(a, b + 1) for a, b in token_positions(answer)], "probabilities": values}


def test_diagnostic_seven_counts_equal_authoritative_evaluator():
    from spanver.evaluate import metrics
    row = {"pair_id": "authored", "model_output": "А Б В", "spans": [{"start": 0, "end": 0, "type": "number"}]}
    predicted = [{"start": 0, "end": 0, "type": "number"}, {"start": 0, "end": 0, "type": "number"}]
    metric = metrics([row], lambda _: predicted)
    assert d.fast_counts(row, predicted) == [metric["span_level"][k] for k in ("tp", "fp", "fn")] + [metric["token_level"][k] for k in ("tp", "fp", "fn", "tn")]
    assert d.fast_counts(row, predicted) == [1, 1, 0, 1, 0, 0, 2]


def test_unrestricted_C_SpanF1_is_distinct_from_FPR_constrained_arm(tmp_path):
    rows = [{"pair_id": "authored-C-positive", "model_output": "7 8", "spans": [{"start": 0, "end": 2, "type": "number"}]},
            {"pair_id": "authored-C-negative", "model_output": "9", "spans": []}]
    scores = {rows[0]["pair_id"]: scored("7 8", [.6, .6]), rows[1]["pair_id"]: scored("9", [.7])}
    selected = d.choose(rows, scores, tmp_path, "authored", configs=(d.BASE_DECODER,))
    assert selected["max_span_f1"]["calibration_SpanF1"] == pytest.approx(2/3)
    assert selected["max_span_f1"]["calibration_tokenFPR"] == 1.
    assert selected["max_span_f1"]["calibration_budget"] is None
    assert selected["fpr_budget"]["calibration_SpanF1"] == 0.
    assert selected["fpr_budget"]["calibration_tokenFPR"] <= .35
    assert not selected["max_span_f1"]["target_labels_used_for_policy"]


def test_length_diagnosis_distinguishes_BPE_fragments_from_contract_coverage():
    row = {"pair_id": "authored-length", "model_output": "абвг дед", "spans": [{"start": 5, "end": 7, "type": "entity"}]}
    scores = {row["pair_id"]: {"offsets": [(0, 1), (1, 2), (2, 3), (3, 4), (5, 8)], "probabilities": [.5] * 5}}
    predicted = {row["pair_id"]: [{"start": 1, "end": 1, "type": "entity"}, {"start": 5, "end": 7, "type": "entity"}]}
    histogram = d.length_histograms([row], scores, predicted)
    assert histogram["FP"]["word_tokens_touched"]["1"] == 1
    assert histogram["FP"]["contract_covered_tokens"]["0"] == 1
    assert histogram["FP"]["unicode_characters"]["1"] == 1
    assert histogram["TP"]["unicode_characters"]["3-5"] == 1
    assert sum(histogram["all"]["word_tokens_touched"].values()) == 2


def test_failed_synthetic_source_authentication_opens_no_payload(tmp_path, monkeypatch):
    def refused(_):
        raise ValueError("authored source identity mismatch")
    monkeypatch.setattr(d.l, "generation_source", refused)
    monkeypatch.setattr(d.subprocess, "run", lambda *a, **k: pytest.fail("payload before source authentication"))
    with pytest.raises(ValueError, match="source identity"):
        d.load_development(tmp_path / "inputs")
    assert not list(tmp_path.rglob("*.jsonl")) and not list(tmp_path.rglob("*.zip"))


def test_cached_grid_geometry_equals_exact_decoder_for_every_candidate():
    from spanver.v7_decoding import policy_candidates, decode_policy
    row = {"pair_id": "authored-cache", "model_output": "Аб В! Г Д Е", "spans": []}
    scores = {"offsets": [(0, 1), (1, 2), (3, 4), (4, 5), (6, 7), (8, 9), (10, 11)],
              "probabilities": [.9, .1, .8, .8, .2, .9, 1.]}
    policies = policy_candidates(d.l.THRESHOLDS)
    assert list(d.policy_predictions(row, scores, policies)) == [decode_policy(row["model_output"], scores, p) for p in policies]


def test_family_arms_and_unseen_T_are_not_selection_inputs(tmp_path):
    row = {"pair_id": "authored-C-only", "model_output": "А Б В", "spans": [{"start": 0, "end": 4, "type": "entity"}]}
    scores = {row["pair_id"]: scored(row["model_output"], [.9, .1, .9]), "authored-T-UNREAD": object()}
    selected = d.choose([row], scores, tmp_path, "authored", families=d.FAMILIES)
    assert set(selected) == set(d.FAMILIES)
    assert selected["joint_span_grid"]["max_span_f1"]["calibration_SpanF1"] == 1.
    forced = selected["wordmean_min2_merge1"]["max_span_f1"]
    assert forced["decoder"] == d.FAMILIES["wordmean_min2_merge1"][0]
    assert forced["calibration_budget"] is None and not forced["per_type_thresholds"]
    assert forced["family_grid_size"] == 102


def test_histogram_uses_greedy_predicted_order_not_independent_gold_hits():
    row = {"pair_id": "authored-duplicate-prediction", "model_output": "А Б", "spans": [{"start": 0, "end": 0, "type": "entity"}]}
    span = {"start": 0, "end": 0, "type": "entity"}
    histogram = d.length_histograms([row], {row["pair_id"]: scored("А Б", [.9, .1])}, {row["pair_id"]: [span, span]})
    assert histogram["TP"]["word_tokens_touched"]["1"] == 1
    assert histogram["FP"]["word_tokens_touched"]["1"] == 1


def test_all_requested_fixed_lexical_weights_and_geometry_guard():
    assert list(d.SOURCES.values()) == [0., .5, .8, .9, .95, 1.]
    first, second = {"authored": scored("А Б", [.1, .9])}, {"authored": scored("А Б", [.9, .1])}
    assert d.blend(first, second, .9)["authored"]["probabilities"] == pytest.approx([.82, .18])
    second["authored"]["offsets"] = [(0, 3)]
    with pytest.raises(ValueError, match="geometry"):
        d.blend(first, second, .9)


@pytest.mark.parametrize("corrupted", [False, True])
def test_saved_scores_archive_digest_precedes_decoding_and_only_exact_members_open(tmp_path, monkeypatch, corrupted):
    import hashlib
    import io
    import json
    import zipfile
    run = {"id": 123, "head_sha": "a" * 40, "head_branch": "arena/a09b0669-smarty-chumkov",
           "path": ".github/workflows/v7-pilot-log-diagnostic.yml", "event": "workflow_dispatch", "run_attempt": 1,
           "status": "completed", "conclusion": "success"}
    saved = {"outer_fold": 0, "provenance": {"sha": run["head_sha"], "run_id": str(run["id"])}, "arms": {}}
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, "w") as archive:
        for name, content in {"scores.json": {}, "predictions.json": {}, "fold-result.json": saved, "fit/membership.json": {}}.items():
            archive.writestr("0/" + name, json.dumps(content))
        archive.writestr("0/fit/checkpoint/state.pt", b"DO NOT DECODE OR EXTRACT THIS SIBLING")
    checksum = hashlib.sha256(stream.getvalue()).hexdigest()
    artifact = {"id": 234, "name": "v7-small-ce-001-outer-0", "expired": False,
                "digest": "sha256:" + ("0" * 64 if corrupted else checksum),
                "workflow_run": {"id": run["id"], "head_sha": run["head_sha"]}}
    doc = tmp_path / "docs/reports/v7-evidence/learning-small-ce-001/outer-0.json"
    doc.parent.mkdir(parents=True); doc.write_text(json.dumps(saved))
    receipt = tmp_path / d.LONG_RECEIPT; receipt.parent.mkdir()
    receipt.write_text(json.dumps({"run": run, "all_artifacts": [artifact], "reports": [
        {"path": str(doc.relative_to(tmp_path)), "sha256": hashlib.sha256(doc.read_bytes()).hexdigest()}]}))
    monkeypatch.setattr(d, "ROOT", tmp_path)
    monkeypatch.setattr(d.l, "gh", lambda path: run if path == "actions/runs/123" else artifact)
    def download(args, *, stdout, check):
        assert args[:2] == ["gh", "api"] and check
        assert (tmp_path / "saved/access.jsonl").is_file()
        stdout.write(stream.getvalue())
    monkeypatch.setattr(d.subprocess, "run", download)
    if corrupted:
        with pytest.raises(ValueError, match="archive bytes differ"):
            d.fetch_long_fold(0, tmp_path / "saved")
        assert not (tmp_path / "saved/scores.json").exists()
    else:
        report, source = d.fetch_long_fold(0, tmp_path / "saved")
        assert report == saved and source["archive_bytes_verified_before_score_parse"]
        assert set(source["member_hashes"]) == {"scores.json", "predictions.json", "fold-result.json", "fit/membership.json"}
        assert not list((tmp_path / "saved").rglob("*.pt")) and not (tmp_path / "saved/source.zip").exists()
