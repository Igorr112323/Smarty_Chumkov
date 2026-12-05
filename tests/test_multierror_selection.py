"""Selector isolation only; no product metrics or model fitting locally."""
import pytest
from tools import select_multierror


def test_multierror_selector_refuses_local_before_registry_or_data(monkeypatch):
    monkeypatch.delenv('GITHUB_ACTIONS',raising=False)
    monkeypatch.setattr(select_multierror,'load_registry',lambda *a,**k:pytest.fail('must refuse before any data IO'))
    with pytest.raises(SystemExit) as error:
        select_multierror.main(['--feature-cache','not-opened'])
    assert error.value.code==2


def test_selector_development_contains_only_the_declared_two_dev_groups():
    rows=select_multierror.development()
    assert len(rows)==48 and len({p['pair_id']for p in rows})==48
    assert sum(p['dev_group']=='old'for p in rows)==28
    assert sum(p['dev_group']=='multi'for p in rows)==20


def _multierror_cases():
    import json
    from pathlib import Path
    payload=json.loads((Path(__file__).parent/'fixtures/multierror_dev_v3.json').read_text())
    assert payload['frozen_before_selection'] is True
    return payload['cases']


@pytest.mark.parametrize('case',_multierror_cases(),ids=lambda c:c['id'])
def test_permanent_multierror_gold_is_inclusive_independent_and_not_a_prediction(case):
    # Fixture integrity only, no quality measurement or real model inference.
    # Preserve supported text between separate errors instead of marking the
    # entire answer as gold to make a coarse compound prediction pass.
    spans=case['oracle_spans'];answer=case['answer']
    assert len(spans)>=2
    previous=-1
    for span in spans:
        assert type(span['start'])is type(span['end'])is int
        assert previous<span['start']<=span['end']<len(answer)
        assert answer[span['start']:span['end']+1]==span['text']
        assert span['type']in {'number','entity','contradiction','scope','unsupported_addition'}
        previous=span['end']


def test_permanent_multierror_suite_retains_all_five_classes_and42_gold():
    cases=_multierror_cases()
    assert len(cases)==20
    assert len({c['id']for c in cases})==20
    assert sum(len(c['oracle_spans'])for c in cases)==42
    assert {s['type']for c in cases for s in c['oracle_spans']}=={
        'number','entity','contradiction','scope','unsupported_addition'}
    assert any(len(c['oracle_spans'])>=3 for c in cases)
    assert any(';'in c['answer']for c in cases)
