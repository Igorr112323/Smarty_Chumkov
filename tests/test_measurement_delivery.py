import io
import json
from unittest.mock import Mock

import pytest

from spanver.api import Handler
from spanver.cli import value_of
from spanver.module import validate_input, verify
from spanver.measurement import hit, match, measure, scores
from spanver.model_score import verify_model
from tools.protocol_common import write_json


def test_assignment_and_inclusive_threshold():
    gold = [(0, 4), (5, 9)]
    assert hit((0, 9), gold[0])
    assert not hit((0, 10), gold[0])
    for pred in [[(0, 9), (0, 4)], [(0, 4), (0, 9)]]:
        assert len(match(pred, gold)) == 2
    assert len(match(gold * 2, gold)) == 2


def test_partial_token_and_denominators():
    row = {"model_output": "абвгд", "spans": [{"start": 1, "end": 2, "text": "бв"}]}
    out = measure([row], [row["spans"]])
    assert out["token"]["tp"] == 1 and out["outside"] == 1
    assert out["span"]["fpr"] is None
    assert out["candidate"]["fpr"] is None
    assert scores(1, 2, 3, 4)["fpr"] == 2/6
    with pytest.raises(ValueError):
        measure([row], [[] , []])
    with pytest.raises(ValueError):
        measure([row], [[{"start": 1, "end": 5}]])
    with pytest.raises(ValueError):
        measure([row], [[{"start": 1, "end": 2, "text": "вг"}]])


def test_limits_before_inference():
    text = "😀" * 2_000_000
    validate_input(text, text)
    with pytest.raises(ValueError):
        verify("", text + "я")
    with pytest.raises(ValueError):
        verify_model(text + "я", "", "no-weights")
    assert value_of("ж" * 800) == "ж" * 800


@pytest.mark.parametrize("value", [None, [], {}, {"document": 42, "answer": ""}, {"document": "", "answer": "\ud800"}])
def test_bad_requests(value):
    raw = json.dumps(value).encode()
    handler = Mock(path="/verify", headers={"Content-Length": str(len(raw))}, rfile=io.BytesIO(raw))
    Handler.do_POST(handler)
    assert handler.send_json.call_args.args[0] == 400
    handler.payload.assert_not_called()


def test_lf(tmp_path):
    p = tmp_path / "case.json"
    write_json(p, {"x": "Д"})
    assert b"\r" not in p.read_bytes()

def test_request_cache_cleared():
    from spanver.module import _request_cache
    verify("Короткий ответ.", "Локальный документ.")
    assert _request_cache.get() is None
    with pytest.raises(ValueError):
        verify([], "текст")
    assert _request_cache.get() is None
