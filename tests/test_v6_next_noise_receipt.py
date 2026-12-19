"""Read only public terminal evidence: no resampling/model/corpus work."""
import hashlib
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent


def read(path): return json.loads(path.read_text())

def test_noise_closed_before_further_model_work_and_archive_bytes_pinned():
    r = read(ROOT / 'data/v6_next_noise_receipt.json')
    p = ROOT / 'docs/reports/v6-next-evidence/v6-next-noise.json'
    d = read(p)
    assert r['run_id'] == 47518532150 and r['head_sha'] == '424a6a66477a69c430e9493ce783bf56f3e3c8c7'
    assert r['conclusion'] == 'success' and r['run_attempt'] == 1
    assert hashlib.sha256(p.read_bytes()).hexdigest() == r['report_sha256']
    assert d['resamples'] == r['resamples'] == 20000
    assert not any(r[k] for k in ('repeat_authorized', 'new_model_inference', 'fit_performed', 'held_opened', 'product_changed'))
    count = d['pair_bootstrap']['interpretation_counts']['SpanF1']
    assert count['new_interventions'] == 11 and count['negative_direction_points'] == 11
    assert count['Holm_significantly_worse'] == count['Holm_significantly_better'] == 0
    assert count['not_distinguishable_from_zero'] == 11
    assert d['document_component_sensitivity']['analysis']['interpretation_counts']['SpanF1'] == count


def test_noise_receipt_blocks_repeat_before_plan_corpus_or_matrices(monkeypatch):
    from tools import noise_v6
    monkeypatch.setattr(noise_v6, '_object', lambda *a: pytest.fail('repeat guard must precede file parsing'))
    with pytest.raises(ValueError, match='cannot be repeated'): noise_v6.check_plan()
