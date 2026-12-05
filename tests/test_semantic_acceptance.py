import json
import math
import os
from pathlib import Path

import pytest

from spanver.evaluate import match_spans
from spanver.module import verify

ROOT = Path(__file__).resolve().parent.parent
FIXTURE = json.loads((ROOT / "tests/fixtures/semantic_acceptance.json").read_text(encoding="utf-8"))
CASES = FIXTURE["cases"]
ALLOWED_TYPES = {"contradiction", "entity", "number", "omission", "scope", "temporal", "unsupported_addition"}


def record(case, payload):
    directory = os.environ.get("SEMANTIC_RESULTS_DIR")
    if not directory:
        return
    target = Path(directory)
    target.mkdir(parents=True, exist_ok=True)
    (target / f"{case['id']:02d}_{case['name']}.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )


@pytest.mark.semantic
@pytest.mark.parametrize("case", CASES, ids=[f"{case['id']:02d}_{case['name']}" for case in CASES])
def test_semantic_acceptance(case):
    result = verify(case["answer"], case["document"])
    predicted = result["spans"]
    gold = case["oracle_spans"]
    matched, used_gold, _ = match_spans(predicted, gold)
    semantic_pass = not predicted if not gold else matched == len(gold) == len(predicted)
    coordinate_checks = []
    for span in predicted:
        start, end = span.get("start"), span.get("end")
        valid = isinstance(start, int) and not isinstance(start, bool) and isinstance(end, int) and not isinstance(end, bool) and 0 <= start <= end < len(case["answer"])
        coordinate_checks.append({
            "span": span,
            "slice": case["answer"][start:end + 1] if valid else None,
            "coordinates_valid": valid,
            "risk_valid": isinstance(span.get("risk"), (int, float)) and math.isfinite(span["risk"]) and 0 <= span["risk"] <= 1,
            "confidence_valid": isinstance(span.get("confidence"), (int, float)) and math.isfinite(span["confidence"]) and 0 <= span["confidence"] <= 1,
            "type_valid": span.get("type") in ALLOWED_TYPES,
        })
    schema_pass = all(all(item[key] for key in ("coordinates_valid", "risk_valid", "confidence_valid", "type_valid")) for item in coordinate_checks)
    schema_pass = schema_pass and isinstance(result.get("ai_share"), (int, float)) and math.isfinite(result["ai_share"]) and 0 <= result["ai_share"] <= 1
    payload = {
        "protocol_version": FIXTURE["protocol_version"],
        "case": case,
        "result": result,
        "matched": matched,
        "used_gold": sorted(used_gold),
        "semantic_pass": semantic_pass,
        "schema_pass": schema_pass,
        "passed": semantic_pass and schema_pass,
        "coordinate_checks": coordinate_checks,
    }
    record(case, payload)
    assert all(item["coordinates_valid"] for item in coordinate_checks)
    assert all(item["risk_valid"] for item in coordinate_checks)
    assert all(item["confidence_valid"] for item in coordinate_checks)
    assert all(item["type_valid"] for item in coordinate_checks)
    assert semantic_pass, json.dumps({
        "case": case["name"],
        "expected": gold,
        "predicted": predicted,
        "matched": matched,
    }, ensure_ascii=False)
