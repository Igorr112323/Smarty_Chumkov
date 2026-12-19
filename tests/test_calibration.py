"""Mechanical synthetic-mixture tests, not M8 or human/AI-origin acceptance."""
import json
from pathlib import Path

import pytest

from spanver.module import calibrate_share, sentence_spans, verify
from spanver import share_calibration
from tools import make_calibration as tool
from tools.freeze_data import write_jsonl
from tools.protocol_common import sha256, write_json


def synthetic_pairs(role="train"):
    return [{
        "pair_id": f"synthetic-{role}-{index}", "split": role,
        "document_text": f"Учебный документ {role} номер {index} описывает сборку деревянного макета.",
        "model_output": f"Синтетический ответ {role} номер {index} описывает рисунок зелёного воздушного шара.",
        "spans": [], "clean": True,
    } for index in range(48)]


@pytest.fixture
def registry(tmp_path):
    root = tmp_path / "synthetic-repo"
    directory = root / "out/data"
    outputs = {}
    for role in ("train", "val"):
        path = directory / f"{role}.jsonl"
        write_jsonl(path, synthetic_pairs(role))
        outputs[path.name] = {"sha256": sha256(path)}
    manifest = {"all_pass": True, "version": "synthetic-unit-freeze", "outputs": outputs}
    write_json(directory / "manifest.json", manifest)
    write_json(root / "data/frozen_manifest.json", manifest)
    write_json(root / "data/freeze_evidence.json", {
        "conclusion": "success", "event": "workflow_dispatch",
        "run_url": "https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/123",
        "files_sha256": {"frozen_manifest.json": sha256(root / "data/frozen_manifest.json")},
    })
    return root, directory


def test_synthetic_mixture_counts_coordinates_and_source_labels():
    rows = tool.build_mixtures(synthetic_pairs())
    assert [row["share"] for row in rows] == list(tool.SHARES)
    for row in rows:
        assert row["n_document"] + row["n_response"] == tool.SENTENCES_PER_MIXTURE
        assert row["share"] == row["n_response"] / len(row["components"])
        assert row["ai_origin_ground_truth"] is False
        assert "not true AI-origin" in row["share_definition"]
        assert len(row["text"]) == row["chars"] > 0 and row["document"]
        for source, field in (("document", "n_document"), ("response", "n_response")):
            assert sum(item["source"] == source for item in row["components"]) == row[field]
        for item in row["components"]:
            assert row["text"][item["start"]:item["end"] + 1] == item["text"]


@pytest.mark.parametrize("split", ["train", "val"])
def test_registry_mixture_regeneration_is_byte_identical_and_not_acceptance(registry, split):
    root, directory = registry
    arguments = ["--registry", str(directory), "--split", split]
    assert tool.main(arguments, root=root) == 0
    target = root / "out/calibration/calib_mixture.jsonl"
    before = target.read_bytes()
    assert tool.main(arguments, root=root) == 0
    assert target.read_bytes() == before
    rows = [json.loads(line) for line in before.decode("utf-8").splitlines()]
    assert all(f" {split} " in component["text"] for row in rows for component in row["components"])
    report = json.loads((target.parent / "mixture-report.json").read_text(encoding="utf-8"))
    assert report["output_sha256"] == sha256(target)
    assert report["registry"]["protected_data_used_for_selection"] is False
    assert report["mixture_source_split"] == split
    for flag in ("ai_origin_ground_truth", "calibration_fitted", "runtime_promoted", "quality_acceptance"):
        assert report[flag] is False


def test_short_source_pool_fails_instead_of_emitting_wrong_counts():
    with pytest.raises(ValueError, match="insufficient source"):
        tool.build_mixtures(synthetic_pairs()[:1])


def test_legacy_calibration_data_argument_is_rejected_before_any_loader(monkeypatch):
    def forbidden(*_args, **_kwargs):
        raise AssertionError("legacy flags must fail before opening data")
    monkeypatch.setattr(tool, "load_registry", forbidden)
    with pytest.raises(SystemExit) as raised:
        tool.main(["--data", "gold-do-not-open.jsonl"])
    assert raised.value.code == 2


@pytest.mark.parametrize("directory", ["artifacts", "data", "Dataset", "spanver", "models", "weights", "tests"])
def test_mixture_builder_cannot_overwrite_evidence_or_runtime(directory, tmp_path, monkeypatch):
    def forbidden(*_args, **_kwargs):
        raise AssertionError("invalid output must fail before reading data")
    monkeypatch.setattr(tool, "load_registry", forbidden)
    with pytest.raises(SystemExit) as raised:
        tool.main(["--out", str(tmp_path / directory / "mixture.jsonl")], root=tmp_path)
    assert raised.value.code == 2


def test_mixture_output_cannot_use_symlinked_parent_to_escape_protected_name(tmp_path, monkeypatch):
    root = tmp_path / "repo"
    root.mkdir()
    external = tmp_path / "external-output"
    external.mkdir()
    (root / "artifacts").symlink_to(external, target_is_directory=True)
    def forbidden(*_args, **_kwargs):
        raise AssertionError("invalid aliased output must fail before reading data")
    monkeypatch.setattr(tool, "load_registry", forbidden)
    with pytest.raises(SystemExit) as raised:
        tool.main(["--out", str(root / "artifacts/mixture.jsonl")], root=root)
    assert raised.value.code == 2
    assert not list(external.iterdir())


def test_calibrate_share_interpolation_is_monotone_and_bounded_not_a_quality_claim():
    observations = [(0.1, 0.), (0.3, .25), (0.5, .5), (0.7, .75), (0.9, 1.)]
    payload = share_calibration.fit(observations)
    values = [share_calibration.predict(i/100, payload=payload) for i in range(101)]
    assert values == sorted(values)
    assert values[0] == 0. and values[-1] == 1.
    assert abs(share_calibration.predict(.5, payload=payload)-.5) < 1e-4
    assert 0.0 <= calibrate_share(0.42) <= 1.0


def test_ai_share_stays_bounded_on_synthetic_text_without_in_sample_accuracy_assertion():
    for row in tool.build_mixtures(synthetic_pairs(), count=4):
        value = verify(row["text"], row["document"])["ai_share"]
        assert 0.0 <= value <= 1.0


def test_sentence_spans_have_valid_inclusive_coordinates():
    text = "Первая фраза здесь. Вторая фраза тоже здесь!"
    spans = sentence_spans(text)
    assert spans
    assert all(0 <= start <= end < len(text) for start, end in spans)


def test_model_share_is_separate_grounding_signal_not_head_mean_risk():
    rows = [{'values':[.2,.5,.8,1.,0.]}]
    assert share_calibration.model_signal(.4, rows) == pytest.approx(.34)
    rows[0]['values'][2] = -.2
    assert share_calibration.model_signal(.4, rows) > .34


def test_empty_answer_remains_zero_even_when_fitted_curve_has_positive_intercept(tmp_path, monkeypatch):
    config = tmp_path / 'source-curves.json'
    curve = {'slope': 1.2, 'intercept': .08}
    config.write_text(json.dumps({'curves': {'lexical': curve, 'model': curve}}))
    monkeypatch.setattr(share_calibration, 'FILE', config)
    assert share_calibration.predict(0.) == .08  # do not silently edit a CI fit
    result = verify('', 'Учебный документ.')
    assert result['spans'] == [] and result['ai_share'] == 0.
    assert result['meta']['ai_share_validation_accepted'] is False


@pytest.mark.parametrize('proof,accepted', [(None, False), (False, False), (True, True), ('true', False), (1, False)])
def test_source_curve_availability_is_not_validation_acceptance(tmp_path, monkeypatch, proof, accepted):
    config = tmp_path / 'source-curves.json'
    monkeypatch.setattr(share_calibration, 'FILE', config)
    assert share_calibration.validation_accepted() is False
    payload = {} if proof is None else {'validation_accepted': proof}
    config.write_text(json.dumps(payload))
    assert share_calibration.validation_accepted() is accepted


def test_unidentifiable_or_wrong_direction_mixtures_are_rejected():
    with pytest.raises(ValueError,match='identifiable'):
        share_calibration.fit([(.3,0.),(.3,.5),(.3,1.)])
    with pytest.raises(ValueError,match='positively'):
        share_calibration.fit([(.1,1.),(.3,.5),(.8,0.)])
