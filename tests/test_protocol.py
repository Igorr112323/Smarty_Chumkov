"""Hand-counted protocol regression fixtures; no repository held data is read."""
import json

import pytest

from spanver.evaluate import PROTOCOL_VERSION, confusion, covered_tokens, iou, match_spans, metrics, token_positions
from tools.evaluate_protocol import main, protected, target_status


def span(start, end):
    return {"start": start, "end": end, "type": "number"}


def test_inclusive_iou_at_boundary():
    assert iou(0, 3, 2, 5) == pytest.approx(2 / 6)
    assert iou(0, 3, 0, 1) == 0.5
    assert match_spans([span(0, 3)], [span(0, 1)])[0] == 1
    assert iou(0, 0, 1, 1) == 0
    assert iou(5, 5, 5, 5) == 1


def test_match_maximum_iou_not_first_eligible_gold():
    matched, used, _ = match_spans([span(0, 5)], [span(0, 2), span(0, 5)])
    assert matched == 1 and used == {1}


def test_match_is_one_to_one_and_ties_follow_gold_order():
    assert match_spans([span(0, 5)] * 2, [span(0, 5)])[0] == 1
    assert match_spans([span(0, 5)], [span(3, 5), span(0, 2)])[1] == {0}


def test_fixed_tokenizer_and_endpoint_coverage():
    assert token_positions(" а,\tёж\n42! ") == [(1, 2), (4, 5), (7, 9)]
    # Deliberately keep the audited endpoint rule: interior-only overlap is not coverage.
    assert covered_tokens("abcdef", [(2, 3)]) == set()
    assert covered_tokens("abcdef", [(0, 0)]) == {0}
    assert covered_tokens("abcdef", [(5, 5)]) == {0}


def test_exact_confusion_counts_and_pair_existence():
    pairs = [
        {"pair_id": "wrong-location", "model_output": "aa bb", "spans": [span(0, 1)]},
        {"pair_id": "fp", "model_output": "cc dd", "spans": []},
        {"pair_id": "fn", "model_output": "ee ff", "spans": [span(0, 1)]},
        {"pair_id": "tn", "model_output": "gg hh", "spans": []},
    ]
    predictions = {"wrong-location": [span(3, 4)], "fp": [span(0, 1)], "fn": [], "tn": []}
    result = metrics(pairs, lambda pair: predictions[pair["pair_id"]])
    assert result["protocol_version"] == PROTOCOL_VERSION
    assert [result["span_level"][key] for key in ("tp", "fp", "fn", "tn")] == [0, 2, 2, None]
    assert result["span_level"]["fpr"] is None
    assert [result["token_level"][key] for key in ("tp", "fp", "fn", "tn")] == [0, 2, 2, 4]
    assert result["token_level"]["fpr"] == pytest.approx(1 / 3)
    assert [result["pair_existence"][key] for key in ("tp", "fp", "fn", "tn")] == [1, 1, 1, 1]
    assert result["pair_existence"]["f1"] == 0.5
    assert result["legacy_pair_level"]["tp"] == 0
    assert result["pair_level"] == result["legacy_pair_level"]
    assert result["fpr"] == result["pair_existence"]["fpr"] == 0.5
    assert json.loads(json.dumps(result, allow_nan=False)) == result


def test_candidate_fpr_has_explicit_finite_universe(monkeypatch):
    monkeypatch.setattr("spanver.evaluate.candidate_spans", lambda text: [(0, 1, "aa"), (3, 4, "bb"), (6, 7, "cc")])
    pair = {"model_output": "aa bb cc", "spans": [span(0, 1)]}
    result = metrics([pair], lambda _: [span(0, 1), span(3, 4), span(2, 2)])
    assert [result["fragment_candidate_level"][key] for key in ("tp", "fp", "fn", "tn")] == [1, 1, 0, 1]
    assert result["fragment_candidate_level"]["fpr"] == 0.5
    assert result["span_level"]["fp"] == 2  # off-universe prediction is still span FP


def test_micro_aggregation_not_mean_of_pair_metrics():
    pairs = [{"model_output": "a b c d", "spans": [span(0, 6)]}, {"model_output": "x", "spans": []}]
    result = metrics(pairs, lambda pair: [] if pair["spans"] else [span(0, 0)])
    assert result["token_level"]["fn"] == 4
    assert result["token_level"]["fp"] == 1
    assert result["token_level"]["tn"] == 0


def test_zero_denominator_is_explicit_and_no_rounding_before_gate():
    assert confusion(0, 0, 0, 0)["denominators"] == {"precision": 0, "recall": 0, "f1": 0, "fpr": 0}
    assert confusion(0, 0, 0, 0)["fpr"] == 0
    assert confusion(1, 2, 0, 0)["precision"] == 1 / 3
    result = {
        "span_level": {"f1": 0.54999999},
        "token_level": {"f1": 0.58, "fpr": 0.35},
        "pair_existence": {"f1": 0.65, "fpr": 0.30},
        "fragment_candidate_level": {"fpr": 0.20},
    }
    assert not target_status(result)["checks"]["M1_span_f1"]


@pytest.mark.parametrize("dataset,split", [("gold.jsonl", "test"), ("gold1200_v3.jsonl", "train"), ("renamed.jsonl", "extra"), ("other.jsonl", "unknown")])
def test_protected_cli_rejects_before_file_open(dataset, split, tmp_path):
    with pytest.raises(SystemExit, match="protected|разрешён|split"):
        main(["--dataset", dataset, "--split", split, "--output", str(tmp_path / "report.json")])


def test_semantic_oracle_coordinates_are_frozen_and_complete():
    from pathlib import Path

    path = Path(__file__).parent / "fixtures/semantic_acceptance.json"
    cases = json.loads(path.read_text(encoding="utf-8"))["cases"]
    assert len(cases) == len({case["id"] for case in cases}) == len({case["name"] for case in cases}) == 32
    assert sum(not case["oracle_spans"] for case in cases) == 8
    for case in cases:
        for gold in case["oracle_spans"]:
            assert 0 <= gold["start"] <= gold["end"] < len(case["answer"])
            assert case["answer"][gold["start"]:gold["end"] + 1] == gold["text"]


def test_core_reader_blocks_legacy_protected_dataset_before_open(tmp_path, monkeypatch):
    from spanver.evaluate import load_split, read_jsonl

    monkeypatch.delenv("SPANVER_ACCEPTANCE", raising=False)
    # File does not exist: the policy must reject before even trying to open it.
    with pytest.raises(ValueError, match="protected"):
        read_jsonl(tmp_path / "gold1200_v3.jsonl")
    with pytest.raises(ValueError, match="protected"):
        load_split(tmp_path / "renamed.jsonl", "test")


def test_fragment_universe_is_frozen_independently_of_detector(monkeypatch):
    from spanver.protocol_candidates import CANDIDATE_UNIVERSE_VERSION, candidate_spans

    text = 'Первый длинный фрагмент, второй длинный фрагмент. Третье предложение.'
    universe = candidate_spans(text)
    assert CANDIDATE_UNIVERSE_VERSION == 'audit-candidates-v1'
    assert universe
    assert candidate_spans('short') == []
    monkeypatch.setattr('spanver.module.candidate_spans', lambda _: [])
    assert candidate_spans(text) == universe
    result = metrics([{'model_output': text, 'spans': []}], lambda _: [])
    assert result['fragment_candidate_level']['candidate_universe_size'] == len(universe)
    assert result['fragment_candidate_level']['universe_version'] == CANDIDATE_UNIVERSE_VERSION
