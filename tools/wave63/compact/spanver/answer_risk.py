"""Deterministic descriptive aggregation; it is not a calibrated probability."""


def attach(result):
    spans = result.get('spans', [])
    value = max((float(s['risk']) for s in spans), default=0.0)
    result['answer_risk'] = round(max(0.0, min(1.0, value)), 4)
    return result
