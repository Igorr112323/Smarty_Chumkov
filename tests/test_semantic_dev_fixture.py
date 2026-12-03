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
