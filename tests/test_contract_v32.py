"""Требования ТЗ из PDF: интерфейсы, калибровка доли, поставка, .exe, контракт полей."""

import json
import shutil
import subprocess
from pathlib import Path

import pytest

from spanver import share
from spanver.module import verify

ROOT = Path(__file__).resolve().parent.parent


# --------------------------------------------------------------- контракт полей

def test_output_contract_matches_technical_spec():
    """ТЗ п. 4.1.2: оценка риска 0..1 и фрагменты с координатами, меткой, уверенностью."""
    result = verify(
        "Совет директоров одобрил рекордную программу модернизации на двенадцать миллиардов рублей.",
        "Завод выпускает детали с 1990 года.",
    )
    assert set(result) == {"spans", "ai_share", "meta"}
    assert 0.0 <= result["ai_share"] <= 1.0
    for item in result["spans"]:
        assert set(item) >= {"start", "end", "risk", "type", "confidence"}
        assert isinstance(item["start"], int) and isinstance(item["end"], int)
        assert 0.0 <= item["risk"] <= 1.0
        assert 0.0 <= item["confidence"] <= 1.0
        assert isinstance(item["type"], str) and item["type"]


def test_five_token_features_present_for_every_token():
    """ТЗ п. 4.1.3: пять числовых признаков на токен, включая три названных."""
    result = verify("Москва — столица России. Основана в 1147 году.", "Москва — столица РФ.")
    features = result["meta"]["token_features"]
    assert features["names"] == [
        "doc_attention_share",
        "attention_entropy",
        "cos_proximity",
        "doc_overlap",
        "uncertainty",
    ]
    assert set(features["mean"]) == set(features["names"])
    assert features["rows"] >= 5
    for value in features["mean"].values():
        assert isinstance(value, float)
        assert 0.0 <= value <= 1.0


def test_maximum_input_length_two_million():
    """ТЗ п. 4.1.1: максимальная длина текста 2 000 000 знаков."""
    document = "Завод выпускает детали. " * 90_000
    assert len(document) >= 2_000_000
    result = verify("Завод выпускает детали.", document)
    assert result["meta"]["doc_len"] >= 2_000_000
    assert 0.0 <= result["ai_share"] <= 1.0


# --------------------------------------------------------------- калибровка доли

def test_share_calibration_is_monotone_and_bounded():
    calibration = share.load_calibration()
    assert calibration["points"], "калибровка должна быть в пакете"
    values = [share.calibrate(raw / 100, calibration)[0] for raw in range(101)]
    assert all(b >= a - 1e-12 for a, b in zip(values, values[1:]))
    assert all(0.0 <= value <= 1.0 for value in values)


def test_share_calibration_comes_from_train_report():
    calibration = share.load_calibration()
    report_path = ROOT / "artifacts" / "calibration_v32.json"
    if not report_path.is_file():
        pytest.skip("отчёт калибровки не собран")
    report = json.loads(report_path.read_text(encoding="utf-8"))
    assert report["protocol"]["split"] == "train", "калибровка не должна строиться на test"
    assert report["protocol"]["step"] == 0.25, "ТЗ: шаг смеси 0,25"
    assert calibration["source"].endswith("calibration_v32.json")
    assert calibration["signal"] == report["chosen_signal"]


def test_share_report_does_not_claim_unmeasured_tolerance():
    report_path = ROOT / "artifacts" / "calibration_v32.json"
    if not report_path.is_file():
        pytest.skip("отчёт калибровки не собран")
    report = json.loads(report_path.read_text(encoding="utf-8"))
    verdict = report["verdict"]
    if verdict["aggregate_tolerance_0.125_met"]:
        assert verdict["aggregate_max_abs_error"] <= 0.125
    else:
        assert "не решается" in verdict["text"] or "ограничение" in verdict["text"]


def test_ai_share_without_calibration_is_identity():
    value, data = share.calibrate(0.4, {"points": [], "source": "identity"})
    assert value == 0.4
    assert data["source"] == "identity"


# --------------------------------------------------------------- поставка

def test_package_within_six_hundred_kilobytes():
    """ТЗ п. 4.2: переносимый пакет не более 0,6 МБ."""
    package = ROOT / "artifacts" / "spanver-0.2.0.zip"
    if not package.is_file():
        pytest.skip("пакет не собран")
    assert package.stat().st_size <= 614400


def test_exe_builder_refuses_wrong_platform():
    """Кросс-компиляции .exe не существует — сборка обязана честно отказать."""
    completed = subprocess.run(
        ["python3", "tools/build_exe.py", "--target", "windows", "--dry-run"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        timeout=300,
    )
    if completed.returncode == 0:
        # запуск на Windows: тогда проверяем, что скрипт дошёл до плана
        assert "PyInstaller" in completed.stdout
        pytest.skip("запуск на Windows")
    assert completed.returncode == 2
    assert "Windows" in completed.stderr


def test_exe_workflow_targets_windows_runner():
    workflow = (ROOT / ".github" / "workflows" / "exe.yml").read_text(encoding="utf-8")
    assert "windows-latest" in workflow
    assert "tools/build_exe.py" in workflow
    assert "9" in workflow or "exe.json" in workflow


def test_interfaces_exist():
    """ТЗ п. 4.1.8: командная строка, локальный веб-интерфейс, HTTP."""
    from spanver import api, cli

    assert callable(cli.main)
    assert api.DEFAULT_HOST == "127.0.0.1"
    page = api.PAGE
    assert "http://" not in page and "https://" not in page
