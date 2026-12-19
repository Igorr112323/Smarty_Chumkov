"""Synthetic unit mechanics, not calibration accuracy or authorship evidence."""
import pytest
from spanver.share_calibration import copy_novelty
from tools import calibrate_contract_share


def test_unit_count_not_character_count_and_no_head_risk():
    doc = 'Короткая фраза. Вторая исходная фраза.'
    answer = 'Короткая фраза. Совершенно другой длинный текст с описанием учебного аппарата.'
    assert copy_novelty(answer, doc) == .5
    assert copy_novelty(doc, doc) == 0.
    assert copy_novelty('Новая первая фраза. Новая вторая фраза.', doc) == 1.


def test_normalization_is_unicode_case_and_whitespace_not_stemming_or_facts():
    assert copy_novelty('ТЕКСТ\tс  числом １２.', 'текст с числом 12.') == 0.
    assert copy_novelty('Текст с числом 13.', 'Текст с числом 12.') == 1.
    assert copy_novelty('Парафраз поддержанного утверждения.', 'То же содержание в другой формулировке.') == 1.


def test_newlines_preserve_punctuation_free_source_unit_boundaries():
    assert copy_novelty('Исходный блок\nНовый блок', 'Исходный блок') == .5
    assert copy_novelty('', 'Исходный блок') == 0.
    assert copy_novelty(' \n\t', 'Исходный блок') == 0.


def test_contract_fitter_refuses_local_before_registry_read(monkeypatch):
    monkeypatch.delenv('GITHUB_ACTIONS', raising=False)
    monkeypatch.setattr(calibrate_contract_share, 'load_registry', lambda *a, **k: pytest.fail('must refuse before data'))
    with pytest.raises(SystemExit) as error:
        calibrate_contract_share.main([])
    assert error.value.code == 2


def test_contract_estimator_exposes_lexical_proof_and_not_model_curve(tmp_path, monkeypatch):
    import json
    from spanver import share_calibration, ensemble
    config = tmp_path/'curve.json'
    config.write_text(json.dumps({'signal_schema': 'sentence-copy-novelty-v1',
        'curves': {'lexical': {'slope': 1., 'intercept': .02}},
        'accepted_backends': {'lexical': True, 'model': False}}))
    monkeypatch.setattr(share_calibration, 'FILE', config)
    answer, document = 'Исходная фраза. Другая фраза.', 'Исходная фраза.'
    value, meta = share_calibration.estimate(answer, document)
    assert value == .52 and meta['ai_share_validation_accepted'] is True
    assert meta['ai_share_estimator'] == 'lexical'
    assert share_calibration.validation_accepted('model') is False
    assert share_calibration.estimate('', document)[0] == 0.
    predictor = object.__new__(ensemble.Predictor)
    # This fixture bypasses __init__ and must supply the per-instance cache state.
    predictor._salt = b'unit-test-fixture'
    predictor._recent = None
    predictor.model_predictor = None
    predictor.paired = None
    predictor.head = {'policy': {'alpha': .1, 'gate': 0.}}
    predictor.bundle = {'sha': 'a'*64}
    from spanver import fast_features
    monkeypatch.setattr(fast_features, 'feature_table', lambda *args: ({'rows': [], 'gate_probability': 0.}, []))
    monkeypatch.setattr(ensemble.precision, 'apply', lambda table, *_: table)
    result = predictor(answer, document)
    assert result['ai_share'] == value
    assert result['meta']['ai_share_estimator'] == 'lexical'
    assert result['meta']['model_ai_share_status'] == 'experimental_not_shipped'
