"""Калибровка ai_share: что именно доказано, а что нет.

Тесты фиксируют честную границу: сигнал монотонен и отделяет текст с ИИ от
человеческого, но в шкалу 0..1 не откалиброван. Если кто-то захочет объявить
`ai_share` измеренной долей ИИ, эти тесты должны упасть — они сторожат
формулировку, а не только код.
"""

import json
from pathlib import Path

import pytest

from spanver.module import calibrate_share, verify

ROOT = Path(__file__).resolve().parent.parent
REPORT = ROOT / "artifacts" / "calibration_v31.json"


def test_calibration_report_exists_and_is_measured():
    assert REPORT.is_file(), "нет отчёта калибровки: запустите tools/calibrate_ai_share_v31.py"
    data = json.loads(REPORT.read_text(encoding="utf-8"))
    assert data["inputs"]["split"] == "train", "калибровку нельзя строить на отложенной части"
    assert data["mixtures"]["total"] >= 50
    assert data["ranking"]["spearman_raw_vs_true_share"] is not None


def test_signal_is_monotone_in_true_share():
    data = json.loads(REPORT.read_text(encoding="utf-8"))
    spearman = data["ranking"]["spearman_raw_vs_true_share"]
    assert spearman >= 0.8, f"сигнал обязан быть монотонным, получено {spearman}"


def test_detection_of_ai_presence_is_good():
    data = json.loads(REPORT.read_text(encoding="utf-8"))
    assert data["ranking"]["detection_auc_ai_vs_human"] >= 0.9


def test_calibration_to_0_1_is_NOT_claimed():
    """Честная фиксация: доля ИИ в шкале 0..1 не подтверждена.

    Если этот тест начнёт падать, значит калибровка улучшилась и утверждение
    можно менять — но только вместе с новым отчётом и новым обоснованием.
    """
    data = json.loads(REPORT.read_text(encoding="utf-8"))
    inside = data["tolerance_on_held_out"]["0.25"]["share"]
    if inside >= 0.95:
        pytest.skip("калибровка достигла допуска ±0.25 — обновите формулировки в README")
    assert inside < 0.95
    assert "НЕ подтверждена" in data["verdict"]


def test_product_ai_share_is_bounded_and_documented():
    result = verify("Москва — столица России. Основана в 1147 году.", "Москва — столица РФ.")
    assert 0.0 <= result["ai_share"] <= 1.0
    assert 0.0 <= result["meta"]["ai_share_attention"] <= 1.0
    assert 0.0 <= result["meta"]["ai_share_anchor"] <= 1.0
    # три величины отвечают на разные вопросы и не обязаны совпадать
    assert "ai_share_raw" in result["meta"]


def test_verbatim_copy_is_fully_supported():
    document = "Завод выпускает детали с 1990 года. Продукция поставляется в регионы."
    result = verify(document, document)
    assert result["ai_share"] == 0.0
    assert result["meta"]["ai_share_anchor"] == 0.0


def test_empty_document_means_full_absence_of_support():
    result = verify("Любой текст без источника.", "")
    assert result["ai_share"] == 1.0


def test_calibration_table_is_monotone():
    points = [calibrate_share(raw / 100.0) for raw in range(0, 101)]
    assert all(b >= a for a, b in zip(points, points[1:])), "калибровка обязана быть монотонной"
    assert points[0] == 0.0
    assert points[-1] == 1.0
