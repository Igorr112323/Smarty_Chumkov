"""Candidate-training evidence is not complete-model or protected acceptance."""
import copy
import json

import pytest

from spanver.evaluate import metrics
from tools.protocol_common import sha256, write_json
from tools.verify_training import verify

SOURCE = {"sha": "a" * 40, "run_id": "123", "run_url": "https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/123"}
CODE = {"tools/train_ranker.py": "b" * 64}
DATA = {"train.jsonl": "c" * 64, "val.jsonl": "d" * 64}
FREEZE_SHA = "f" * 64


@pytest.fixture
def evidence():
    frozen = {"all_pass": True, "version": "synthetic-unit-freeze", "protocol_version": "1.0.0", "outputs": {
        "train.jsonl": {"sha256": DATA["train.jsonl"], "pairs": 8},
        "val.jsonl": {"sha256": DATA["val.jsonl"], "pairs": 1},
    }}
    val = metrics([{"model_output": "Синтетическая проверочная строка.", "spans": []}], lambda _: [])
    report = {
        "fit_complete": True, "runtime_promoted": False, "protected_data_used_for_selection": False,
        "training_data_sha256": DATA, "data_version": frozen["version"], "approved_data_manifest_sha256": FREEZE_SHA,
        "training_split": "train", "selection_split": "val", "provenance": SOURCE, "source_sha256": CODE,
        "weights_sha256": "e" * 64, "actual_weights_sha256": "e" * 64,
        "seed": 0, "versions": {"python": "synthetic-version", "scikit_learn": "synthetic-version"},
        "config": {"threshold": 0.6, "gate": 0.5, "max_spans": 1, "nms_iou": 0.1},
        "selection": {"split": "val", "max_token_fpr": 0.35}, "val": val,
        "train_pairs": 8, "val_pairs": 1, "train_sources": {"synthetic-unit-fixture": 8},
        "grid": [{"threshold": 0.6, "token_fpr": 0.0}], "initialization": "fresh fits", "reason": "synthetic test",
    }
    return report, copy.deepcopy(report), frozen


def check(first, second, frozen):
    return verify(first, second, frozen, expected_source=SOURCE, expected_code=CODE, expected_freeze_sha=FREEZE_SHA)


def test_repeated_candidate_reports_are_accepted_in_their_limited_scope(evidence):
    assert check(*evidence) == []


@pytest.mark.parametrize("mutation", ["protected", "data", "source", "weights", "fpr", "counts", "promotion", "versions", "missing_raw_tn", "rounded_fpr"])
def test_partial_tampered_or_cross_run_training_cannot_verify(evidence, mutation):
    first, second, frozen = evidence
    if mutation == "protected":
        first["protected_data_used_for_selection"] = True
    elif mutation == "data":
        first["training_data_sha256"] = {}
    elif mutation == "source":
        first["provenance"] = {**SOURCE, "sha": "9" * 40}
    elif mutation == "weights":
        first["actual_weights_sha256"] = "0" * 64
    elif mutation == "fpr":
        first["selection"]["max_token_fpr"] = -0.1
    elif mutation == "counts":
        first["train_pairs"] = 7
    elif mutation == "promotion":
        first["runtime_promoted"] = True
    elif mutation == "versions":
        first["versions"] = {}
    elif mutation == "missing_raw_tn":
        del first["val"]["span_level"]["tn"]
    else:
        first["val"]["token_level"]["fpr"] = 0.1234  # inconsistent with raw counts
    assert check(first, second, frozen)


def test_local_provenance_cannot_be_presented_as_ci_training(evidence):
    first, second, frozen = evidence
    local = {"sha": None, "run_id": None, "run_url": None}
    first["provenance"] = second["provenance"] = local
    assert verify(first, second, frozen, expected_source=local, expected_code=CODE, expected_freeze_sha=FREEZE_SHA)


def test_verifier_cli_hashes_real_candidate_files_but_never_promotes_runtime(tmp_path, monkeypatch, evidence):
    import tools.verify_training as tool

    first, second, frozen = evidence
    monkeypatch.setattr(tool, "provenance", lambda: SOURCE)
    monkeypatch.setattr(tool, "source_manifest", lambda: CODE)
    frozen_path = tmp_path / "frozen_manifest.json"
    write_json(frozen_path, frozen)
    for name, report in (("first", first), ("second", second)):
        directory = tmp_path / name
        payload = {"cand": {"fixture": True}, "pair": {"fixture": True}, "config": report["config"]}
        write_json(directory / "ranker_weights.json", payload)
        report["weights_sha256"] = sha256(directory / "ranker_weights.json")
        report["approved_data_manifest_sha256"] = sha256(frozen_path)
        write_json(directory / "training.json", report)
    output = tmp_path / "training-verification.json"
    args = ["--first", str(tmp_path / "first"), "--second", str(tmp_path / "second"),
            "--frozen", str(frozen_path), "--output", str(output)]
    assert tool.main(args) == 0
    result = json.loads(output.read_text(encoding="utf-8"))
    assert result["all_pass"] and result["deterministic"]
    assert result["complete_runtime_provenance"] is False
    assert result["held_inference_authorized"] is False
    assert result["runtime_promoted"] is False
    (tmp_path / "second/ranker_weights.json").write_text('{}\n', encoding='utf-8')
    assert tool.main(args) == 1
    assert not json.loads(output.read_text(encoding="utf-8"))["all_pass"]


def test_verifier_missing_outputs_fail_closed(tmp_path, monkeypatch):
    import tools.verify_training as tool

    monkeypatch.setattr(tool, "provenance", lambda: SOURCE)
    output = tmp_path / "training-verification.json"
    assert tool.main(["--first", str(tmp_path / "missing1"), "--second", str(tmp_path / "missing2"), "--output", str(output)]) == 1
    assert not json.loads(output.read_text(encoding="utf-8"))["all_pass"]


def test_lexical_candidate_report_cannot_authorize_held_model_provenance(evidence):
    from tools.check_model_provenance import check as check_runtime

    candidate, _, frozen = evidence
    with pytest.raises(ValueError, match='runtime model/config SHA'):
        check_runtime(frozen, candidate)
