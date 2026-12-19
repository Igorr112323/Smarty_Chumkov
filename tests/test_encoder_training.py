"""Temporary synthetic registry/weights only; no real corpus or held reads."""
import copy
import json
from pathlib import Path

import pytest

from spanver import local_model
from spanver.evaluate import confusion
from tools import encoder_training as mechanics
from tools import train_local_model as trainer
from tools import verify_encoder_training as verifier
from tools.freeze_data import write_jsonl
from tools.protocol_common import sha256, write_json

SOURCE = {"sha": "a" * 40, "run_id": "123", "run_url": "https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/123", "event": "workflow_dispatch"}


def pair(index, role="train", positive=False):
    document = f"Учебная мастерская номер {index} выпускает деревянные игрушки. На полке лежат медные ключи."
    answer = f"Учебная мастерская номер {index} выращивает серебряные цветы." if positive else document
    spans = [{"start": 0, "end": len(answer) - 1, "type": "unsupported_addition", "text": answer}] if positive else []
    return {"pair_id": f"synthetic-{role}-{index}", "split": role, "document_text": document,
            "model_output": answer, "spans": spans, "clean": not positive, "source_dataset": "synthetic-unit"}


@pytest.fixture
def registry(tmp_path):
    root = tmp_path / "synthetic-repo"
    directory = root / "out/data"
    train = [pair(index, positive=bool(index % 2)) for index in range(6)]
    val = [pair(20 + index, "val", positive=bool(index % 2)) for index in range(2)]
    outputs = {}
    for role, rows in (("train", train), ("val", val)):
        path = directory / f"{role}.jsonl"
        write_jsonl(path, rows)
        outputs[path.name] = {"sha256": sha256(path), "pairs": len(rows)}
    manifest = {"all_pass": True, "version": "synthetic-encoder-freeze", "outputs": outputs}
    write_json(directory / "manifest.json", manifest)
    write_json(root / "data/frozen_manifest.json", manifest)
    write_json(root / "data/freeze_evidence.json", {"conclusion": "success", "event": "workflow_dispatch",
               "run_url": SOURCE["run_url"], "files_sha256": {"frozen_manifest.json": sha256(root / "data/frozen_manifest.json")}})
    return root, directory, train, val


def test_encoder_candidate_mechanics_are_independent_of_legacy_scoring(monkeypatch):
    from spanver import model_features, ranker
    def forbidden(*_args, **_kwargs):
        raise AssertionError("legacy learned score/checkpoint must not select encoder examples")
    monkeypatch.setattr(model_features, "select_candidates", forbidden)
    monkeypatch.setattr(ranker, "_model", forbidden)
    rows = mechanics.examples([pair(1, positive=True), pair(2)], training=True)
    assert rows and {row["label"] for row in rows} == {0, 1}
    for row in rows:
        original = pair(1, positive=True) if row["pair_id"].endswith("-1") else pair(2)
        assert original["model_output"][row["start"]:row["end"] + 1] == row["fragment"]


def test_validation_candidate_membership_and_context_are_not_selected_using_val_labels():
    original = pair(2, "val")
    changed = copy.deepcopy(original)
    changed["spans"] = [{"start": 0, "end": len(changed["model_output"]) - 1}]
    first = mechanics.examples([original], training=False)
    second = mechanics.examples([changed], training=False)
    assert [{k: v for k, v in row.items() if k != "label"} for row in first] == [{k: v for k, v in row.items() if k != "label"} for row in second]
    assert first != second
    assert len(first) == len(mechanics.candidate_spans(original["model_output"]))


def test_context_ties_and_train_sampling_are_deterministic():
    item = pair(1, positive=True)
    assert mechanics.examples([item], training=True) == mechanics.examples([item], training=True)
    assert mechanics.context_for("abcdefghij", "no-overlap", {"document_chars": 4, "context_stride": 2}) == "abcd"


@pytest.mark.parametrize("flag", ["--data", "--weights", "--epochs", "--seed"])
def test_encoder_legacy_or_unfrozen_parameters_rejected_before_loading(flag, monkeypatch):
    def forbidden(*_args, **_kwargs):
        raise AssertionError("bad arguments must fail before any registry load")
    monkeypatch.setattr(trainer, "load_registry", forbidden)
    with pytest.raises(SystemExit) as raised:
        trainer.main([flag, "do-not-open"])
    assert raised.value.code == 2


@pytest.mark.parametrize("location", ["models", "spanver", "data", "artifacts", "Dataset", "weights"])
def test_encoder_cannot_overwrite_runtime_or_evidence(location, tmp_path, monkeypatch):
    def forbidden(*_args, **_kwargs):
        raise AssertionError("invalid output must fail before reading datasets")
    monkeypatch.setattr(trainer, "load_registry", forbidden)
    with pytest.raises(SystemExit) as raised:
        trainer.main(["--out", str(tmp_path / location)], root=tmp_path)
    assert raised.value.code == 2


def test_encoder_cannot_reuse_output_or_write_into_input_registry(registry):
    root, directory, _, _ = registry
    for output in (directory, directory / "encoder", root / "out"):
        with pytest.raises(SystemExit) as raised:
            trainer.main(["--registry", str(directory), "--out", str(output)], root=root)
        assert raised.value.code == 2


def test_missing_registry_reports_failure_without_importing_or_fitting_torch(tmp_path, monkeypatch):
    def forbidden(*_args, **_kwargs):
        raise AssertionError("fitting must not run without approved data")
    monkeypatch.setattr(trainer, "fit", forbidden)
    assert trainer.main(["--out", str(tmp_path / "out/fit")], root=tmp_path) == 2
    report = json.loads((tmp_path / "out/fit/encoder-training.json").read_text(encoding="utf-8"))
    assert not report["fit_complete"] and "clean registry missing" in report["error"]
    assert not (tmp_path / "out/fit/local_encoder.pt").exists()
    assert all(report[flag] is False for flag in mechanics.DISALLOWED_CLAIMS)


@pytest.fixture
def reports():
    spec = copy.deepcopy(mechanics.EXPERIMENT)
    validation = {"candidates": 2, "candidate_confusion": confusion(1, 0, 0, 1),
                  "mean_cross_entropy": 0.5, "examples_sha256": "val-examples"}
    expected = {"provenance": SOURCE, "training_data_sha256": {"train.jsonl": "c" * 64, "val.jsonl": "d" * 64},
                "approved_data_manifest_sha256": "e" * 64, "data_version": "synthetic-freeze", "source_sha256": {"code": "f" * 64},
                "experiment_files_sha256": {"spec": "1" * 64}, "experiment": spec, "training_pairs": 6, "validation_pairs": 2,
                "train_examples_sha256": "train-examples", "initial_state_sha256": "2" * 64, "tokenizer_sha256": "3" * 64,
                "config": spec["config"], "train_candidates": 6, "positive_train_candidates": 3, "negative_train_candidates": 3,
                "val_examples_sha256": "val-examples", "val_candidates": 2}
    report = {**copy.deepcopy(expected), "fit_complete": True, "training_split": "train", "validation_split": "val",
              "protected_data_used_for_selection": False, "validation_used_for_selection": False,
              **{flag: False for flag in mechanics.DISALLOWED_CLAIMS},
              "weights_sha256": "4" * 64, "actual_weights_sha256": "4" * 64, "state_sha256": "5" * 64, "actual_state_sha256": "5" * 64,
              "validation": validation, "actual_validation": copy.deepcopy(validation), "versions": {"torch": "unit-fixture"},
              "model_name": local_model.MODEL_NAME, "epoch_mean_batch_loss": [0.6] * spec["epochs"]}
    return report, copy.deepcopy(report), expected


def test_repeated_encoder_reports_accept_only_their_component_scope(reports):
    first, second, expected = reports
    assert verifier.verify(first, second, expected=expected) == []
    from tools.check_model_provenance import check
    frozen = {"outputs": {name: {"sha256": digest} for name, digest in first["training_data_sha256"].items()}}
    with pytest.raises(ValueError, match="runtime model/config SHA"):
        check(frozen, first)


@pytest.mark.parametrize("field,value", [
    ("fit_complete", False), ("runtime_promoted", True), ("held_inference_authorized", True),
    ("complete_runtime_provenance", True), ("protected_data_used_for_selection", True), ("validation_used_for_selection", True),
    ("training_data_sha256", {}), ("source_sha256", {}), ("experiment_files_sha256", {}),
    ("experiment", {}), ("weights_sha256", "wrong"), ("state_sha256", "wrong"), ("initial_state_sha256", "wrong"),
    ("validation", {}), ("versions", {}), ("epoch_mean_batch_loss", []), ("provenance", {}),
])
def test_tampered_or_promoted_encoder_reports_fail(field, value, reports):
    first, second, expected = reports
    first[field] = value
    assert verifier.verify(first, second, expected=expected)


def test_verifier_missing_outputs_fails_closed_without_real_registry(tmp_path):
    output = tmp_path / "out/verification.json"
    assert verifier.main(["--first", str(tmp_path / "first"), "--second", str(tmp_path / "second"), "--output", str(output)], root=tmp_path) == 1
    assert json.loads(output.read_text(encoding="utf-8"))["all_pass"] is False


def test_fresh_encoder_bytes_tensors_padding_and_saved_validation_repeat(registry, monkeypatch):
    torch = pytest.importorskip("torch")
    pytest.importorskip("numpy")
    root, directory, _, _ = registry
    spec = copy.deepcopy(mechanics.EXPERIMENT)
    spec.update(version="synthetic-unit-encoder", epochs=1, batch=4, document_chars=64, fragment_chars=48, context_stride=32,
                config={"dim": 8, "layers": 1, "heads": 2, "ff": 16, "positions": 128})
    monkeypatch.setattr(trainer, "EXPERIMENT", spec)
    monkeypatch.setattr(verifier, "EXPERIMENT", spec)
    monkeypatch.setattr(trainer, "provenance", lambda: SOURCE)
    monkeypatch.setattr(verifier, "provenance", lambda: SOURCE)
    def no_legacy_load(*_args, **_kwargs):
        raise AssertionError("fresh fits may not load legacy/pretrained checkpoints")
    with monkeypatch.context() as training_patch:
        training_patch.setattr(local_model, "load", no_legacy_load)
        for name in ("first", "second"):
            assert trainer.main(["--registry", str(directory), "--out", str(root / "out" / name)], root=root) == 0
    first = root / "out/first/local_encoder.pt"
    second = root / "out/second/local_encoder.pt"
    assert first.read_bytes() == second.read_bytes()
    output = root / "out/verification.json"
    args = ["--first", str(first.parent), "--second", str(second.parent), "--registry", str(directory), "--output", str(output)]
    assert verifier.main(args, root=root) == 0
    result = json.loads(output.read_text(encoding="utf-8"))
    assert result["all_pass"] and result["deterministic"] and result["saved_checkpoint_validation_recomputed"]
    assert result["state_sha256"] != result["initial_state_sha256"]
    assert all(result[flag] is False for flag in mechanics.DISALLOWED_CLAIMS)
    _, model, tokenizer, _, _ = local_model.load(first.parent)
    packed = local_model.encode(tokenizer, "Учебный документ.", "Учебный ответ.", 64, 48)
    ids = packed["ids"]
    with torch.no_grad():
        compact = model(torch.tensor([ids]))[0]
        padded = model(torch.tensor([ids + [tokenizer.pad_id] * 5]))[0]
    assert torch.allclose(compact, padded, atol=1e-6, rtol=1e-6)
    report = first.parent / "encoder-training.json"
    tampered = json.loads(report.read_text(encoding="utf-8"))
    tampered["validation"]["candidate_confusion"]["tp"] += 1
    write_json(report, tampered)
    assert verifier.main(args, root=root) == 1
    assert not json.loads(output.read_text(encoding="utf-8"))["all_pass"]


def _unexpected_pickle_global(marker):
    Path(marker).write_text('unsafe pickle executed', encoding='utf-8')


class _UnsafeCheckpointFixture:
    def __init__(self, marker):
        self.marker = str(marker)

    def __reduce__(self):
        return _unexpected_pickle_global, (self.marker,)


def test_local_encoder_checkpoint_rejects_pickle_globals_without_execution(tmp_path):
    import pickle
    torch = pytest.importorskip('torch')
    marker = tmp_path / 'must-not-be-created'
    torch.save({'unsafe_fixture': _UnsafeCheckpointFixture(marker)}, tmp_path / local_model.LOCAL_FILE)
    with pytest.raises(pickle.UnpicklingError, match='Weights only load failed'):
        local_model.load(tmp_path)
    assert not marker.exists()


def test_fixed_experiment_is_finite_and_within_encoder_position_capacity():
    spec = mechanics.EXPERIMENT
    assert spec['document_chars'] + spec['fragment_chars'] + 3 <= spec['config']['positions']
    assert spec['seed'] == 0 and spec['threads'] == 1 and spec['epochs'] > 0
    assert spec['classification_threshold'] == 0.5
    assert spec['candidate_universe'] == mechanics.CANDIDATE_UNIVERSE_VERSION
    assert 'no label-based selection' in spec['validation_sampling']


@pytest.mark.parametrize('location', ['data/provenance.json', 'models/report.json', 'spanver/config.json', 'out/first/encoder-training.json'])
def test_encoder_verifier_cannot_overwrite_runtime_or_input_reports(location, tmp_path, monkeypatch):
    def forbidden(*_args, **_kwargs):
        raise AssertionError('invalid verification destination must fail before data reads')
    monkeypatch.setattr(verifier, 'load_registry', forbidden)
    with pytest.raises(SystemExit) as raised:
        verifier.main(['--first', str(tmp_path / 'out/first'), '--second', str(tmp_path / 'out/second'),
                       '--output', str(tmp_path / location)], root=tmp_path)
    assert raised.value.code == 2
