"""All approvals and datasets here are temporary authored fixtures, not corpora."""
import json
import os
from pathlib import Path

import pytest

from test_training_registry import registry  # temporary synthetic parent fixture
from tools.protocol_common import sha256, write_json
from tools.span_coordinates import INCLUSIVE, inspect_pairs
from tools.training_registry import load_auxiliary_registry


@pytest.fixture
def sidecar(registry):
    root, parent_dir, _, _ = registry
    parent = json.loads((root / "data/frozen_manifest.json").read_text())
    directory = root / "out/sidecar/registry"
    directory.mkdir(parents=True)
    p = {"pair_id": "silver-toy", "split": "train", "document_text": "Искусственный документ.",
         "model_output": "Искусственный ответ.", "spans": [], "clean": True,
         "source_path": "Dataset/RAGTruth_ru/ragtruth_ru_negative.jsonl",
         "supervision_role": "MT_weak_TRAIN_only_never_evaluation_gold"}
    path = directory / "silver_train.jsonl"
    path.write_text(json.dumps(p, ensure_ascii=False) + "\n")
    entry = {"sha256": sha256(path), "bytes": path.stat().st_size, "pairs": 1, "spans": 0,
             "coordinate_convention": INCLUSIVE}
    qc_path, quarantine_path = directory.parent / "auxiliary-qc.json", directory.parent / "auxiliary-quarantine.json"
    write_json(qc_path, {"all_pass": True, "all_proposed_outputs_QC_isolated": True,
                        "output_checks": {path.name: {"prohibited_overlap_pairs": 0,
                            "qc": inspect_pairs([p], source_convention=INCLUSIVE)}}})
    write_json(quarantine_path, {"records": []})
    write_json(directory / "probe-lock.json", {"created_before_any_probe_inference": True})
    manifest = {"schema": "v6-auxiliary-research-registry-v1", "version": "toy-sidecar",
                "all_pass": True, "coordinate_convention": INCLUSIVE,
                "purpose": "authorized_parallel_A-E_research_only_not_final_campaign_retrain",
                "parent_approved_manifest_sha256": sha256(root / "data/frozen_manifest.json"),
                "parent_training_data_sha256": {n: v["sha256"] for n, v in parent["outputs"].items()},
                "outputs": {path.name: entry}, "final_campaign_training_authorized": False,
                "supervision_role": "MT_weak_TRAIN_only_never_evaluation_gold",
                "qc_sha256": sha256(qc_path), "quarantine_sha256": sha256(quarantine_path),
                "probe_lock_sha256": sha256(directory / "probe-lock.json")}
    write_json(directory / "auxiliary-manifest.json", manifest)
    approval = {"schema": "v6-auxiliary-research-approval-v1", "version": "toy-sidecar", "conclusion": "success",
                "event": "workflow_dispatch", "run_id": 123,
                "run_url": "https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/123",
                "approved_for": ["isolated_silver_experiment", "frozen_mfava_diagnostic"],
                "final_campaign_training_authorized": False,
                "manifest_sha256": sha256(directory / "auxiliary-manifest.json"),
                "outputs_sha256": {path.name: sha256(path)},
                **{k: manifest[k] for k in ("qc_sha256", "quarantine_sha256", "probe_lock_sha256")}}
    write_json(root / "data/auxiliary_registry_v6_approval.json", approval)
    return root, directory, p


def load(sidecar):
    root, directory, _ = sidecar
    return load_auxiliary_registry(directory, purpose="isolated_silver_experiment", root=root)


def test_separately_approved_research_sidecar_does_not_modify_parent(sidecar):
    root, directory, pair = sidecar
    before = (root / "data/frozen_manifest.json").read_bytes()
    rows, metadata = load(sidecar)
    assert rows["silver_train.jsonl"] == [pair]
    assert metadata["final_campaign_training_authorized"] is False
    assert (root / "data/frozen_manifest.json").read_bytes() == before


def test_final_campaign_purpose_refused_before_any_metadata_read(tmp_path, monkeypatch):
    def fail(*a, **k):
        raise AssertionError("final campaign must fail before reading")
    monkeypatch.setattr(Path, "open", fail)
    with pytest.raises(ValueError, match="final campaign"):
        load_auxiliary_registry(tmp_path, purpose="final_campaign_retrain", root=tmp_path)


def test_arbitrary_local_sidecar_is_not_permission(sidecar):
    root, _, _ = sidecar
    (root / "data/auxiliary_registry_v6_approval.json").unlink()
    with pytest.raises(ValueError, match="separate committed"):
        load(sidecar)


def test_tampered_manifest_cannot_self_approve(sidecar):
    _, d, _ = sidecar
    p = d / "auxiliary-manifest.json"
    r = json.loads(p.read_text()); r["all_pass"] = False
    write_json(p, r)
    with pytest.raises(ValueError, match="manifest SHA"):
        load(sidecar)


def test_tampered_corpus_and_local_manifest_cannot_bypass_ci_pin(sidecar):
    _, d, _ = sidecar
    (d / "silver_train.jsonl").write_text("{}\n")
    with pytest.raises(ValueError, match="dataset SHA"):
        load(sidecar)


@pytest.mark.parametrize("kind", ["symlink", "hardlink", "parent-symlink"])
def test_aliases_rejected_before_corpus_hash(sidecar, monkeypatch, kind):
    import tools.training_registry as loader
    root, d, _ = sidecar
    p = d / "silver_train.jsonl"
    if kind == "symlink":
        target = root / "opaque-synthetic.jsonl"; p.rename(target); p.symlink_to(target)
    elif kind == "hardlink":
        os.link(p, root / "opaque-synthetic.jsonl")
    else:
        actual = d.with_name("actual-registry"); d.rename(actual); d.symlink_to(actual, target_is_directory=True)
    original = loader.sha256
    def guarded(path):
        assert Path(path).suffix != ".jsonl", "alias must fail before corpus SHA pass"
        return original(path)
    monkeypatch.setattr(loader, "sha256", guarded)
    with pytest.raises(ValueError, match="non-symlink|non-hardlinked"):
        load(sidecar)


def test_qc_quarantine_tampering_blocks_dataset_read(sidecar, monkeypatch):
    _, d, _ = sidecar
    (d.parent / "auxiliary-quarantine.json").write_text("{}\n")
    original = Path.open
    def guarded(self, *a, **k):
        assert self.suffix != ".jsonl", "bad QC metadata must fail before dataset read"
        return original(self, *a, **k)
    monkeypatch.setattr(Path, "open", guarded)
    with pytest.raises(ValueError, match="QC/quarantine SHA"):
        load(sidecar)


def test_wrong_coordinates_fail_before_data_when_approval_scope_is_invalid(sidecar):
    root, _, _ = sidecar
    p = root / "data/auxiliary_registry_v6_approval.json"
    r = json.loads(p.read_text()); r["conclusion"] = "failure"; write_json(p, r)
    with pytest.raises(ValueError, match="successful-CI"):
        load(sidecar)
