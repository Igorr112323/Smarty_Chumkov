"""Synthetic model assets only: binding correctness, never quality acceptance."""
import json

import pytest
from tools.windows_test_support import make_test_link

from spanver import model_features as features
from spanver import model_score as scoring


def dummy_head():
    width = len(scoring.HEAD_NAMES)
    return {"weights": [0.0] * width, "mean": [0.0] * width, "scale": [1.0] * width}


@pytest.fixture
def assets(tmp_path):
    directory = tmp_path / "synthetic-encoder"
    directory.mkdir()
    (directory / "config.json").write_text('{"model_type":"bert"}\n', encoding="utf-8")
    (directory / "model.safetensors").write_bytes(b"synthetic weight bytes, not a real model")
    (directory / "vocab.txt").write_text('[PAD]\n[UNK]\nучебный\n', encoding="utf-8")
    (directory / "tokenizer_config.json").write_text('{"do_lower_case":true}\n', encoding="utf-8")
    head = tmp_path / "head.json"
    scoring.save_head(head, dummy_head(), 0.7, features.weights_sha(directory))
    return directory, head


def test_head_roundtrip_binds_feature_order_schema_threshold_and_complete_encoder_id(assets):
    directory, head = assets
    loaded = scoring.load_head(head)
    assert loaded["head"] == dummy_head() and loaded["threshold"] == 0.7
    assert loaded["features"] == list(features.HEAD_FEATURES)
    assert loaded["weights_sha256"] == features.weights_sha(directory)
    raw = json.loads(head.read_text(encoding="utf-8"))
    assert raw["schema"] == scoring.HEAD_SCHEMA_VERSION
    assert raw["encoder_id_version"] == features.ENCODER_ID_VERSION
    assert raw["feature_schema_version"] == features.FEATURE_SCHEMA_VERSION
    assert raw['feature_schema_version'] == 'token-five-v2'  # schema binding, not M9 quality acceptance


@pytest.mark.parametrize("name", ["model.safetensors", "config.json", "vocab.txt", "tokenizer_config.json", "added_tokens.json", "model.safetensors.index.json"])
def test_any_encoder_weight_config_tokenizer_or_index_change_rejects_head_before_model_load(assets, name, monkeypatch):
    directory, head = assets
    def forbidden(*_args, **_kwargs):
        raise AssertionError("mismatched head must fail before allocating/loading a model")
    monkeypatch.setattr(features, "load_model", forbidden)
    (directory / name).write_text('changed synthetic asset\n', encoding="utf-8")
    with pytest.raises(scoring.HeadInvalid, match="encoder bundle SHA-256 mismatch"):
        scoring.verify_model("Учебный ответ для проверки.", "Учебный документ.", directory, head)


@pytest.mark.parametrize("field,value", [
    ("schema", "legacy-unversioned"), ("encoder_id_version", "filename-only-v0"),
    ("feature_schema_version", "changed-without-refit"), ("features", list(reversed(features.HEAD_FEATURES))),
    ("weights", [0.0]), ("mean", []), ("scale", [1.0] * (len(features.HEAD_FEATURES) - 1)),
    ("weights", [float('nan')] * len(features.HEAD_FEATURES)),
    ("mean", [True] * len(features.HEAD_FEATURES)), ("scale", [0.0] * len(features.HEAD_FEATURES)),
    ("threshold", None), ("threshold", float('inf')), ("threshold", -0.1), ("threshold", True), ("threshold", 10 ** 1000),
    ("weights_sha256", None), ("weights_sha256", "0" * 63),
])
def test_invalid_or_unversioned_heads_never_fall_back_or_truncate_vectors(assets, field, value):
    _, head = assets
    payload = json.loads(head.read_text(encoding="utf-8"))
    payload[field] = value
    head.write_text(json.dumps(payload), encoding="utf-8")
    with pytest.raises(scoring.HeadInvalid):
        scoring.load_head(head)


def test_legacy_head_with_only_numeric_arrays_is_not_silently_accepted(assets):
    _, head = assets
    head.write_text(json.dumps(dummy_head()), encoding="utf-8")
    with pytest.raises(scoring.HeadInvalid, match="schema"):
        scoring.load_head(head)


@pytest.mark.parametrize("body", ["not json", "[]", "null"])
def test_corrupt_head_is_an_explicit_unavailability_error(assets, body):
    _, head = assets
    head.write_text(body, encoding="utf-8")
    with pytest.raises(scoring.HeadMissing):  # includes HeadInvalid, handled by CLI
        scoring.load_head(head)


def test_extra_metadata_cannot_overwrite_binding(assets):
    _, head = assets
    before = head.read_bytes()
    with pytest.raises(scoring.HeadInvalid, match="cannot override"):
        scoring.save_head(head, dummy_head(), 0.7, '0' * 64, extra={"features": []})
    assert head.read_bytes() == before


def test_bundle_id_is_directory_independent_and_local_loader_uses_the_same_scheme(tmp_path):
    from spanver import local_model
    first, second = tmp_path / 'first', tmp_path / 'renamed-second'
    first.mkdir()
    second.mkdir()
    for directory in (first, second):
        (directory / local_model.LOCAL_FILE).write_bytes(b'synthetic self-contained checkpoint')
    assert features.weights_sha(first) == features.weights_sha(second)
    assert features.weights_sha(first) != local_model.digest(first / local_model.LOCAL_FILE)


def test_symlink_encoder_asset_and_head_are_rejected_before_content_open(assets, tmp_path, make_test_link):
    directory, head = assets
    alias = tmp_path / 'head-alias.json'
    make_test_link(alias, head)
    with pytest.raises(scoring.HeadInvalid, match='symlink'):
        scoring.load_head(alias)
    (directory / 'vocab.txt').unlink()
    make_test_link(directory / 'vocab.txt', tmp_path / 'not-a-real-vocab.txt')
    # A dangling tokenizer alias must not be silently omitted from bundle identity.
    with pytest.raises(features.ModelUnavailable, match='symlink'):
        features.weights_sha(directory)


def test_invalid_head_cli_returns_controlled_error_without_loading_ml(assets, capsys):
    from spanver.cli import main
    directory, head = assets
    head.write_text('{broken json', encoding='utf-8')
    assert main(['verify', '--backend', 'model', '--weights', str(directory), '--head', str(head),
                 '--answer', 'Учебный ответ.', '--document', 'Учебный документ.']) == 2
    output = capsys.readouterr()
    assert 'invalid JSON' in output.out and 'Traceback' not in output.out + output.err


def test_matching_synthetic_hf_head_runs_with_honest_architecture_identity(tmp_path):
    pytest.importorskip('torch')
    pytest.importorskip('transformers')
    from tiny_model import build_tiny
    directory = build_tiny(tmp_path / 'not-the-real-pretrained-brand')
    bundle = features.load_model(directory)
    assert bundle['name'] == 'hf-architecture:bert'
    assert bundle['sha'] == features.weights_sha(directory)
    head = tmp_path / 'matched-head.json'
    scoring.save_head(head, dummy_head(), 1.0, bundle['sha'])
    result = scoring.verify_model('Учебный завод выпускает макеты.', 'Завод выпускает макеты.', directory, head)
    assert result['meta']['backend'] == 'model' and result['spans'] == []


def test_local_bundle_identity_matches_loader_and_rejects_a_different_head(tmp_path):
    pytest.importorskip('torch')
    pytest.importorskip('numpy')
    from spanver import local_model
    _, model, tokenizer, config = local_model.create(config={'dim': 8, 'layers': 1, 'heads': 2, 'ff': 16, 'positions': 512})
    directory = tmp_path / 'local-encoder'
    local_model.save(directory, model, tokenizer, config)
    bundle = features.load_model(directory)
    assert bundle['sha'] == features.weights_sha(directory)
    assert bundle['checkpoint_sha256'] == local_model.digest(directory / local_model.LOCAL_FILE)
    head = tmp_path / 'head.json'
    scoring.save_head(head, dummy_head(), 1.0, bundle['sha'])
    result = scoring.verify_model('Учебный ответ для проверки.', 'Отдельный учебный документ.', directory, head)
    assert result['meta']['backend'] == 'model'
    payload = json.loads(head.read_text(encoding='utf-8'))
    payload['weights_sha256'] = '0' * 64
    head.write_text(json.dumps(payload), encoding='utf-8')
    with pytest.raises(scoring.HeadInvalid, match='SHA-256 mismatch'):
        scoring.verify_model('Учебный ответ.', 'Учебный документ.', directory, head)
