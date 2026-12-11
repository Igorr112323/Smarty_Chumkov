"""Temporary synthetic registries only; no held/gold1200 text is opened."""
import json
from pathlib import Path

import pytest

from tools.protocol_common import sha256, write_json
from tools.training_registry import load_registry

RUN = "https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/123"


def example(index, *, role="train", positive=False):
    document = f"На фабрике номер {index} изготовлено 17 медных скоб."
    answer = f"На фабрике номер {index} изготовлено 850 стеклянных колец." if positive else document
    spans = [{"start": 0, "end": len(answer) - 1, "text": answer, "type": "unsupported_addition"}] if positive else []
    return {"pair_id": f"{role}-{index}", "split": role, "document_text": document,
            "model_output": answer, "spans": spans, "clean": not positive, "source_dataset": "synthetic-unit-fixture"}


@pytest.fixture
def registry(tmp_path):
    from tools.freeze_data import write_jsonl

    root = tmp_path / "repo"
    directory = root / "out/data"
    train = [example(index, positive=index % 2 == 1) for index in range(8)]
    val = [example(100 + index, role="val", positive=index % 2 == 1) for index in range(4)]
    outputs = {}
    for role, rows in (("train", train), ("val", val)):
        path = directory / f"{role}.jsonl"
        write_jsonl(path, rows)
        outputs[path.name] = {"sha256": sha256(path)}
    manifest = {"all_pass": True, "version": "synthetic-unit-freeze", "outputs": outputs}
    write_json(directory / "manifest.json", manifest)
    write_json(root / "data/frozen_manifest.json", manifest)
    write_json(root / "data/freeze_evidence.json", {
        "conclusion": "success", "event": "workflow_dispatch", "run_url": RUN,
        "files_sha256": {"frozen_manifest.json": sha256(root / "data/frozen_manifest.json")},
    })
    return root, directory, train, val


def test_loader_reads_only_approved_train_val_and_public_metadata(registry, monkeypatch):
    root, directory, train, val = registry
    allowed = {root / "data/frozen_manifest.json", root / "data/freeze_evidence.json"}
    allowed |= {directory / name for name in ("manifest.json", "train.jsonl", "val.jsonl")}
    original_open = Path.open
    def guarded(path, *args, **kwargs):
        assert path in allowed, "unregistered/protected dataset must never be opened"
        return original_open(path, *args, **kwargs)
    monkeypatch.setattr(Path, "open", guarded)
    loaded_train, loaded_val, metadata = load_registry(directory, root=root, with_provenance=True)
    assert loaded_train == train and loaded_val == val
    assert metadata["protected_data_used_for_selection"] is False
    assert metadata["selection_split"] == "val" and metadata["training_split"] == "train"
    assert metadata["data_freeze_run_url"] == RUN
    assert metadata["training_data_sha256"] == {name: sha256(directory / name) for name in ("train.jsonl", "val.jsonl")}


def test_modified_freeze_manifest_cannot_self_approve(registry):
    root, directory, _, _ = registry
    lock = root / "data/frozen_manifest.json"
    data = json.loads(lock.read_text(encoding="utf-8"))
    data["version"] = "tampered"
    write_json(lock, data)
    with pytest.raises(ValueError, match="CI approval"):
        load_registry(directory, root=root)


def test_modified_local_manifest_and_training_file_cannot_bypass_pin(registry):
    root, directory, _, _ = registry
    path = directory / "train.jsonl"
    path.write_text('{}\n', encoding='utf-8')
    local = json.loads((directory / "manifest.json").read_text(encoding="utf-8"))
    local["outputs"][path.name]["sha256"] = sha256(path)
    write_json(directory / "manifest.json", local)
    with pytest.raises(ValueError, match="SHA mismatch"):
        load_registry(directory, root=root)


def test_failed_ci_freeze_is_not_approval(registry):
    root, directory, _, _ = registry
    path = root / "data/freeze_evidence.json"
    approval = json.loads(path.read_text(encoding="utf-8"))
    approval["conclusion"] = "failure"
    write_json(path, approval)
    with pytest.raises(ValueError, match="CI approval"):
        load_registry(directory, root=root)


def test_symlink_alias_is_rejected_before_dataset_hashing(registry, monkeypatch):
    import tools.training_registry as loader

    root, directory, _, _ = registry
    protected = root / "held-synthetic.jsonl"
    protected.write_text('{"private":"fixture"}\n', encoding="utf-8")
    (directory / "train.jsonl").unlink()
    (directory / "train.jsonl").symlink_to(protected)
    original = loader.sha256
    def guarded(path):
        assert Path(path).resolve() != protected, "must reject a held alias without opening it for SHA"
        return original(path)
    monkeypatch.setattr(loader, "sha256", guarded)
    with pytest.raises(ValueError, match="non-symlink"):
        load_registry(directory, root=root)


@pytest.mark.parametrize('alias', ['parent_symlink', 'hardlink'])
def test_registry_rejects_parent_and_hardlink_aliases_before_any_corpus_hash(registry, monkeypatch, alias):
    import os
    import tools.training_registry as loader

    root, directory, _, _ = registry
    train = directory / 'train.jsonl'
    if alias == 'hardlink':
        os.link(train, root / 'held-synthetic.jsonl')
    else:
        actual = directory.with_name('real-data')
        directory.rename(actual)
        directory.symlink_to(actual, target_is_directory=True)
    original = loader.sha256
    def guarded(path):
        assert Path(path).suffix != '.jsonl', 'aliases must be rejected BEFORE a training/corpus SHA read'
        return original(path)
    monkeypatch.setattr(loader, 'sha256', guarded)
    with pytest.raises(ValueError, match='non-symlink|non-hardlinked'):
        load_registry(directory, root=root)


def test_public_freeze_loader_never_opens_a_dataset(registry, monkeypatch):
    from tools.training_registry import load_approved_freeze

    root, _, _, _ = registry
    original = Path.open
    def guarded(path, *args, **kwargs):
        assert path in {root / 'data/frozen_manifest.json', root / 'data/freeze_evidence.json'}
        return original(path, *args, **kwargs)
    monkeypatch.setattr(Path, 'open', guarded)
    frozen, metadata = load_approved_freeze(root=root)
    assert frozen['all_pass'] and metadata['data_freeze_run_url'] == RUN


@pytest.mark.parametrize('raw', ['{"all_pass":true,"all_pass":false}', '{"all_pass":NaN}'])
def test_ambiguous_registry_metadata_is_rejected_before_corpus_open(registry, raw):
    root, directory, _, _ = registry
    (directory / 'manifest.json').write_text(raw, encoding='utf-8')
    with pytest.raises(ValueError, match='duplicate|nonfinite'):
        load_registry(directory, root=root)


def test_legacy_training_arguments_rejected_before_any_loader(monkeypatch):
    from tools import train_ranker

    def forbidden(*_args, **_kwargs):
        raise AssertionError("legacy flag must fail before any data open")
    monkeypatch.setattr(train_ranker, "load_registry", forbidden)
    with pytest.raises(SystemExit) as raised:
        train_ranker.main(["--gold", "held-do-not-open.jsonl", "--extra", "another.jsonl"])
    assert raised.value.code == 2


def test_trainer_cannot_overwrite_bundled_runtime(tmp_path, monkeypatch):
    from tools import train_ranker

    def forbidden(*_args, **_kwargs):
        raise AssertionError("invalid output path must fail before data reads")
    monkeypatch.setattr(train_ranker, "load_registry", forbidden)
    with pytest.raises(SystemExit) as raised:
        train_ranker.main(["--weights", str(tmp_path / "spanver/ranker_weights.json")], root=tmp_path)
    assert raised.value.code == 2


def test_missing_registry_writes_failure_report_before_fitting(tmp_path, monkeypatch):
    from tools import train_ranker

    def forbidden(*_args, **_kwargs):
        raise AssertionError("fitting must not run without an approved registry")
    monkeypatch.setattr(train_ranker, "fit_models", forbidden)
    report = tmp_path / "out/training.json"
    result = train_ranker.main(["--report", str(report), "--weights", str(tmp_path / "out/ranker_weights.json")], root=tmp_path)
    assert result == 2
    data = json.loads(report.read_text(encoding="utf-8"))
    assert not data["fit_complete"] and "clean registry missing" in data["error"]
    assert not (tmp_path / "out/ranker_weights.json").exists()


def test_candidate_runtime_never_loads_legacy_model_and_restores_state(monkeypatch):
    from spanver import ranker
    from tools.train_ranker import candidate_model

    previous, previous_v26 = {"legacy": True}, {"legacy": True}
    monkeypatch.setattr(ranker, "_WEIGHTS", previous)
    monkeypatch.setattr(ranker, "_V26", previous_v26)
    params = lambda width: {"w": [0.0] * width, "mu": [0.0] * width, "sd": [1.0] * width, "b": 2.0}
    fresh = {"cand": params(ranker.FEATURE_COUNT), "pair": params(ranker.PAIR_FEATURE_COUNT),
             "config": {"threshold": 0.1, "gate": 0.1, "max_spans": 1, "nms_iou": 0.1}}
    original = Path.open
    def no_legacy_weights(path, *args, **kwargs):
        assert not path.name.startswith("ranker_weights"), "candidate inference must not read bundled legacy models"
        return original(path, *args, **kwargs)
    monkeypatch.setattr(Path, "open", no_legacy_weights)
    with pytest.raises(RuntimeError, match="fixture"):
        with candidate_model(fresh):
            assert ranker.select_spans("Синтетический ответ для проверки состояния.", "Отдельный документ.")
            raise RuntimeError("fixture")
    assert ranker._WEIGHTS is previous and ranker._V26 is previous_v26


def test_synthetic_training_repeats_exact_weights_and_reports_val_scope(registry):
    pytest.importorskip("numpy")
    pytest.importorskip("sklearn")
    from threadpoolctl import threadpool_limits
    from tools.train_ranker import main

    root, directory, _, _ = registry
    results = []
    with threadpool_limits(limits=1):
        for name in ("first", "second"):
            target = root / "out" / name
            weights, report = target / "ranker_weights.json", target / "training.json"
            assert main(["--registry", str(directory), "--weights", str(weights), "--report", str(report)], root=root) == 0
            data = json.loads(report.read_text(encoding="utf-8"))
            assert data["fit_complete"] and not data["runtime_promoted"]
            assert data["protected_data_used_for_selection"] is False
            assert data["selection"]["constraint"].startswith("token_level.fpr")
            assert data["val"]["token_level"]["fpr"] <= data["selection"]["max_token_fpr"]
            assert data["weights_sha256"] == sha256(weights)
            assert data["val"]["n_pairs"] == 4
            results.append(weights.read_bytes())
    assert results[0] == results[1]
