"""Паритет и предел качества: зафиксированы измерения, а не обещания.

Тесты вызываются на фиксированных артефактах, поэтому краснеют, если:
  * метрики поехали относительно зафиксированного снимка;
  * кто-то попытается объявить порог 0,50 достигнутым без нового замера.
"""

import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
SNAPSHOT = ROOT / "artifacts" / "metrics_snapshot.json"
GATE = ROOT / "artifacts" / "quality_gate.json"
ABLATION = ROOT / "artifacts" / "ablation_v31.json"


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def test_snapshot_is_measured_on_three_distinct_sets():
    data = load(SNAPSHOT)
    assert set(data) == {"val150", "test301", "contract_holdout351"}
    assert data["val150"]["n_pairs"] == 150
    assert data["test301"]["n_pairs"] == 301
    assert data["contract_holdout351"]["n_pairs"] == 351
    # наборы не смешаны: val и holdout дают разные числа
    assert data["val150"] != data["contract_holdout351"]


def test_all_levels_and_fpr_are_reported_for_every_set():
    for name, values in load(SNAPSHOT).items():
        assert set(values) >= {"span_f1", "token_f1", "pair_f1", "fpr"}, name
        for key in ("span_f1", "token_f1", "pair_f1", "fpr"):
            assert 0.0 <= values[key] <= 1.0, (name, key)


def test_fpr_within_contract_limit_everywhere():
    for name, values in load(SNAPSHOT).items():
        assert values["fpr"] <= 0.40, f"{name}: FPR {values['fpr']} выше договорного 0,40"


def test_quality_gate_report_says_not_passed():
    data = load(GATE)
    assert data["passed"] is False, "гейт не должен считаться пройденным"
    assert data["span_level"]["f1"] < 0.50
    assert data["fpr"] <= 0.40
    assert data["question_passed_to_model"] is False, "вопрос относится к недоговорному полю"
    assert data["pairs"] == 351


def test_ablation_confirms_no_available_variant_reaches_target():
    data = load(ABLATION)
    assert data["verdict"]["holdout"]["met"] is False
    for key in ("holdout_best_forced_global", "holdout_best_local_hgb"):
        assert data[key]["span_f1"] < 0.50, key
    # попытка «дожать» порогом упирается в FPR
    for key in ("holdout_best_forced_global", "holdout_best_local_hgb"):
        assert data[key]["fpr"] > 0.40, f"{key}: если FPR <= 0,40, отчёт нужно переписать"


def test_holdout_never_used_for_tuning():
    data = load(ABLATION)
    assert data["protocol"]["tuning_split"].startswith("val")
    assert data["protocol"]["holdout_evaluations"] <= 2


def test_speed_report_meets_all_three_limits():
    data = load(ROOT / "artifacts" / "speed_v32.json")
    points = {(p["doc_chars"], p["path"]): p for p in data["points"]}
    for chars in (1000, 50_000, 2_000_000):
        point = points[(chars, "with_question")]
        assert point["meets"], f"{chars} знаков: {point['median_seconds']} с > {point['limit_seconds']} с"
        assert point["median_seconds"] <= point["limit_seconds"]


def test_speed_report_records_environment():
    data = load(ROOT / "artifacts" / "speed_v32.json")
    for key in ("os", "cpu_count", "ram_mb", "python", "runs", "command"):
        assert data[key], key
    assert data["runs"] >= 3
    assert data["inputs"]["gold_sha256"]
    assert data["inputs"]["share_calibration_sha256"]


def test_contract_holdout_measurement_is_recorded_once():
    """Однократный замер договорной части: три уровня и FPR, без смешения наборов."""
    data = load(ROOT / "artifacts" / "eval_v32.json")
    sets = data["sets"]
    assert sets["holdout351"]["splits"] == ["test", "extra"]
    assert sets["test301_only"]["splits"] == ["test"]
    holdout = sets["holdout351"]["question"]["none"]
    assert holdout["n_pairs"] == 351
    assert holdout["span"]["f1"] == pytest.approx(0.3409, abs=1e-4)
    assert holdout["fpr"] == pytest.approx(0.3043, abs=1e-4)
    assert holdout["token"]["f1"] == pytest.approx(0.5172, abs=1e-4)
    assert holdout["pair"]["f1"] == pytest.approx(0.5108, abs=1e-4)
    # вопрос — недоговорное поле; он даёт другой (лучший) результат, но не подменяет договорной
    assert sets["holdout351"]["question"]["with_question"]["span"]["f1"] > holdout["span"]["f1"]
    assert data["hashes"]["gold1200_v3.jsonl"]


def test_experiments_report_does_not_claim_success():
    text = (ROOT / "artifacts" / "experiments_v32.md").read_text(encoding="utf-8")
    assert "достигнут**:" in text, "должно быть прямо сказано, что ориентир не достигнут"
    assert "0,3409" in text
    assert "0,4248" in text or "0,3622" in text
