"""Authored planning arithmetic and honest-primary reporting, no corpus I/O."""
import hashlib
import json
from pathlib import Path

import pytest

from tools.fresh_eval_budget_v6 import estimate

ROOT=Path(__file__).resolve().parent.parent


def test_person_hour_ranges_and_precision_are_explicit_analytic_assumptions_not_F1():
    for n,low,high in ((50,10.333333333333334,18.416666666666668),
                       (100,18.666666666666668,32.833333333333336),
                       (250,43.666666666666664,76.08333333333333)):
        r=estimate(n)
        assert r['total_person_hours']==pytest.approx([low,high])
        assert r['is_F1_CI_width_or_power_promise'] is False
        assert r['approval_or_data_collection_authorized'] is False
    assert estimate(100)['illustrative_independent_Bernoulli_p50_normal95_half_width']==pytest.approx(.0979981992270027)
    ratio=estimate(100)['illustrative_independent_Bernoulli_p50_normal95_half_width']/estimate(50)['illustrative_independent_Bernoulli_p50_normal95_half_width']
    assert ratio==pytest.approx(2**-.5)
    with pytest.raises(ValueError): estimate(75)


def test_new_plan_and_complete_source_pins_are_valid_without_corpus():
    from tools.run_contract40_v6 import check_plan
    p=check_plan('fixtures')
    assert p['selector']['FPR_limit']==.40 and p['selector']['soft_preference']==.35
    assert p['independent_outer_inner_bundles']==114 and len(p['comparisons'])==30


def test_honest_primary_template_and_dossier_keep_selection_inflation_confounders_and_missingness():
    template=(ROOT/'docs/templates/stage2-quality-with-ci.md').read_text()
    for phrase in ('honest outer TRAIN OOF','selection-inflated','не causal','не измерено','до','warm1k/cold50k'):
        assert phrase in template
    dossier=(ROOT/'docs/reports/negative-results.md').read_text()
    assert 'selection bias val150' in dossier and 'Нельзя приписать всю разницу' in dossier
    assert 'не измерение и не установленный диапазон' in dossier
    fresh=(ROOT/'docs/annotation/new-gold-v6-fresh-eval-proposal.md').read_text()
    for phrase in ('43.7–76.1','10.3–18.4','18.7–32.8','29.3%','не даёт их CI','fresh_eval_quarantine','«нет эталона»'):
        assert phrase in fresh


def test_old_plan_and_closed_numerical_receipts_have_not_been_rewritten():
    pins={'data/v6_oof_plan.json':'7afb430c34f1eb28cc5c688bafe1fb5d13cb181ffd91690344b45798ace34c13',
        'docs/reports/v6-oof-evidence/v6-oof-selection.json':'ff8ea766e0beff1f67ef83a4213581ef04c80431305268a9c9c99fcc8a4c1b23',
        'docs/reports/v6-oof-evidence/v6-oof-confirmation.json':'6495dd152cf5e9f9f6207a0c6ea4f1ce932e21638bb9df79688f36f4a49df8bf'}
    for name,expected in pins.items(): assert hashlib.sha256((ROOT/name).read_bytes()).hexdigest()==expected
    for name in ('v6_oof_selection_receipt.json','v6_oof_confirmation_receipt.json'):
        assert json.loads((ROOT/'data'/name).read_text())['repeat_authorized'] is False
