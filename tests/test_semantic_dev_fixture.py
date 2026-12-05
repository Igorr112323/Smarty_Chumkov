import json
from pathlib import Path


def test_synthetic_dev_oracles_declared_separately_and_have_raw_offsets():
    root = Path(__file__).parent / 'fixtures'
    dev = json.loads((root / 'semantic_dev_v1.json').read_text(encoding='utf-8'))
    acceptance = json.loads((root / 'semantic_acceptance.json').read_text(encoding='utf-8'))
    assert 20 <= len(dev['cases']) <= 30
    assert len({case['id'] for case in dev['cases']}) == len(dev['cases'])
    assert not ({case['id'] for case in dev['cases']} & {case['id'] for case in acceptance['cases']})
    assert not ({case['document'] for case in dev['cases']} & {case['document'] for case in acceptance['cases']})
    assert sum(not case['oracle_spans'] for case in dev['cases']) == 14
    for case in dev['cases']:
        for span in case['oracle_spans']:
            assert case['answer'][span['start']:span['end']+1] == span['text']


def test_twenty_new_multierror_dev_cases_have_independent_authored_spans():
    root = Path(__file__).parent / 'fixtures'
    payload = json.loads((root/'multierror_dev_v3.json').read_text(encoding='utf-8'))
    cases = payload['cases']
    assert payload['frozen_before_selection'] and len(cases)==20
    assert len({c['id'] for c in cases})==20
    assert len({c['document'] for c in cases})==20
    types=set()
    for case in cases:
        assert len(case['oracle_spans'])>=2
        previous=-1
        for span in case['oracle_spans']:
            assert previous < span['start'] <= span['end'] < len(case['answer'])
            assert case['answer'][span['start']:span['end']+1]==span['text']
            previous=span['end'];types.add(span['type'])
    assert {'number','entity','unsupported_addition','contradiction','scope'} <= types
