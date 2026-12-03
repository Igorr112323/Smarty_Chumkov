"""Рантайм v26: бинарные веса, вопросные признаки и путь с вопросом в product API."""

import math
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from spanver import ranker, tree_model  # noqa: E402
from spanver.evaluate import evaluate_pairs  # noqa: E402
from spanver.module import verify  # noqa: E402
from spanver.question_features import question_features  # noqa: E402

ANSWER = ("Москва — столица России. Город основан в 1147 году по летописному известию. "
          "Население города превышает тринадцать миллионов человек.")
DOCUMENT = ("Москва — столица Российской Федерации. Первое летописное упоминание о Москве "
            "относится к 1147 году. Численность населения города — около тринадцати миллионов.")


def test_weights_are_shipped_and_loadable():
    assert (ROOT / "spanver" / ranker.V26_FILE).is_file()
    payload = ranker._v26()
    assert ranker.v26_available()
    assert len(payload["models"]["v26"]["trees"]) == 250
    assert payload["models"]["v26"]["n_features"] == 52
    assert len(payload["models"]["local"]["trees"]) == 150
    assert payload["config"] == {"threshold": 0.15, "max_spans": 2, "nms_iou": 0.1}
    assert payload["local_config"] == {"threshold": 0.3, "max_spans": 1, "nms_iou": 0.1}
    assert payload["mode_cut"] == 0.7
    assert set(payload["gates"]) == {"cand", "pair", "mode"}


def test_weight_file_fits_the_package_budget():
    size = (ROOT / "spanver" / ranker.V26_FILE).stat().st_size
    assert size < 90_000, size  # запас до LIMIT_BYTES пакета (614400)


def test_tree_model_roundtrip_keeps_predictions():
    models = {
        "demo": {
            "baseline": -0.5,
            "n_features": 3,
            "trees": [
                {"f": [0, 1, 1], "t": [0.5, 0.25, 0.75],
                 "l": [1, -1, -1], "r": [2, -1, -1], "v": [0.0, 0.3, -0.3]},
            ],
        }
    }
    blob = tree_model.pack(models, {"кто": "тест"})
    meta, back = tree_model.unpack(blob)
    assert meta["кто"] == "тест"
    rows = [(-1.0, 0.0, 0.0), (1.0, 0.1, 0.0), (1.0, 0.9, 0.0), (0.0, 0.5, 0.9)]
    # baseline -0.5: ветка 0->1 даёт +0.3, ветка 0->2 даёт -0.3
    expected = [-0.2, -0.8, -0.8, -0.2]
    after = [tree_model.predict(back["demo"], row) for row in rows]
    assert after == pytest.approx(expected)
    # лист кодируется left == -1; корень-лист тоже не должен зацикливаться
    single = {"root": {"baseline": 0.0, "n_features": 1,
                       "trees": [{"f": [0], "t": [0.0], "l": [-1], "r": [-1], "v": [0.7]}]}}
    _, single_back = tree_model.unpack(tree_model.pack(single, {}))
    assert tree_model.predict(single_back["root"], [123.0]) == pytest.approx(0.7)


def test_question_features_are_fifteen_and_deterministic():
    first = question_features("Когда основана Москва?", ANSWER, DOCUMENT, "1147 году", 40)
    second = question_features("Когда основана Москва?", ANSWER, DOCUMENT, "1147 году", 40)
    assert len(first) == 15
    assert first == second
    assert all(isinstance(value, (int, float)) and not isinstance(value, bool) for value in first)
    assert all(math.isfinite(value) for value in first)
    # вопрос про дату и кандидат-дата: флаг совпадения типа включён
    assert first[8] == 1.0
    # пустые входы не роняют признаки
    assert len(question_features("", "", "", "", 0)) == 15


def test_query_does_not_reactivate_legacy_v26_after_clean_ranker_replacement():
    legacy = verify(ANSWER, DOCUMENT)
    with_question = verify(ANSWER, DOCUMENT, question="Когда основана Москва?")
    assert isinstance(legacy["spans"], list) and isinstance(with_question["spans"], list)
    assert with_question["ai_share"] is not None
    assert with_question['spans'] == legacy['spans']
    # Чистый ranker имеет один document+answer path, с вопросом и без него.
    assert verify(ANSWER, DOCUMENT)["spans"] == legacy["spans"]
    # повторный вызов с вопросом детерминирован
    again = verify(ANSWER, DOCUMENT, question="Когда основана Москва?")
    assert again["spans"] == with_question["spans"]


def test_evaluate_passes_question_from_pairs():
    pair = {"pair_id": "p1", "query_text": "Когда основана Москва?", "model_output": ANSWER,
            "document_text": DOCUMENT, "spans": [{"start": 40, "end": 48, "type": "date"}], "split": "val"}
    clean = {"pair_id": "p2", "query_text": "Когда основана Москва?", "model_output": ANSWER,
             "document_text": DOCUMENT, "spans": [], "split": "val"}
    result = evaluate_pairs([pair, clean])
    assert result["n_pairs"] == 2
    assert 0.0 <= result["span_level"]["f1"] <= 1.0
    assert result["fpr"] in (0.0, 1.0)
