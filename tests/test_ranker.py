import json
import subprocess
import sys
from pathlib import Path

from spanver import ranker
from spanver.module import verify

ROOT = Path(__file__).resolve().parent.parent
WEIGHTS = ROOT / "spanver" / "ranker_weights.json"


def test_weights_are_bundled_and_valid():
    weights = json.loads(WEIGHTS.read_text(encoding="utf-8"))
    from spanver import fresh_ranker
    assert weights['schema'] == fresh_ranker.SCHEMA
    assert weights['features'] == list(fresh_ranker.FEATURE_NAMES)
    assert weights['candidate']['n_features'] == len(fresh_ranker.FEATURE_NAMES)
    assert weights['candidate']['kind'] in {'hgb', 'linear'}
    if weights['candidate']['kind'] == 'hgb':
        assert weights['candidate']['trees']
    else:
        assert len(weights['candidate']['params']['w']) == len(fresh_ranker.FEATURE_NAMES)
    assert weights['pair_features'] == list(fresh_ranker.PAIR_FEATURE_NAMES)
    assert all(len(weights['pair'][name]) == len(fresh_ranker.PAIR_FEATURE_NAMES) for name in ('w', 'mu', 'sd'))
    assert 0.0 <= weights["config"]["gate"] <= 1.0
    assert 0.0 <= weights["config"]["threshold"] <= 1.0
    assert weights["config"]["max_spans"] >= 1


def test_default_verify_uses_ranker_without_third_party_imports():
    code = (
        "import sitecustomize; import sys; import spanver.module as m; "
        "r=m.verify('В документе написано 45 процентов. Комета — это Marketing.', '45 процентов.'); "
        "print(r['ai_share']); assert 'sklearn' not in sys.modules and 'numpy' not in sys.modules"
    )
    result = subprocess.run(
        [sys.executable, "-S", "-c", code],
        cwd=str(ROOT),
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    assert 0.0 <= float(result.stdout.strip()) <= 1.0


def test_ranker_output_is_deterministic_and_bounded():
    answer = "В 1990 году завод выпустил 1200 деталей. Комета — это Marketing."
    document = "Завод выпускает детали с 1990 года."
    first = verify(answer, document)
    second = verify(answer, document)
    assert first["spans"] == second["spans"]
    assert first["ai_share"] == second["ai_share"]
    assert first["meta"]["n_spans"] == second["meta"]["n_spans"]
    for span in first["spans"]:
        assert 0 <= span["start"] <= span["end"] < len(answer)
        assert 0.0 <= span["risk"] <= 1.0
        assert 0.0 <= span["confidence"] <= 1.0
    assert len(first["spans"]) <= ranker._model()["config"]["max_spans"]


def test_explicit_threshold_disables_ranker():
    answer = "В 1990 году завод выпустил 1200 деталей. Возможно, это неверно."
    document = "Завод."
    ranked = verify(answer, document)
    legacy = verify(answer, document, threshold=0.98, use_ranker=False)
    assert set(legacy) == {"spans", "ai_share", "meta", "answer_risk"}
    assert all(span["risk"] >= 0.98 for span in legacy["spans"])
    assert set(ranked) == set(legacy)


def test_local_decoder_excludes_whole_answer_on_synthetic_candidates(monkeypatch):
    # Decoder invariant, not a recall claim on a legacy corpus example. Force
    # local mode with synthetic scores so no corpus or learned mode is needed.
    from spanver import local_ranker

    config = {"max_spans": 2, "threshold": 0.5, "nms_iou": 0.1}
    model = {"cand": {}, "mode": {}, "local_hgb": {}, "local_config": config}
    monkeypatch.setattr(ranker, "_model", lambda: model)
    monkeypatch.setattr(ranker, "_v26", lambda: {})
    monkeypatch.setattr(ranker, "decoder_config", lambda: {})
    monkeypatch.setattr(ranker, "_logit", lambda *_args: 0.9)
    monkeypatch.setattr(local_ranker, "logistic", lambda *_args: 1.0)
    monkeypatch.setattr(local_ranker, "predict_trees", lambda *_args: 0.9)
    answer = "Мастерская выпускает учебные макеты. На полке стоят зелёные кубики. Рядом лежит медный ключ."
    spans = ranker.select_spans(answer, "Описание учебной мастерской.")
    assert spans and len(spans) <= config["max_spans"]
    assert not any(span["start"] == 0 and span["end"] == len(answer) - 1 for span in spans)
