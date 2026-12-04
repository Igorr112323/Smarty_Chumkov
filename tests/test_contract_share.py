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
