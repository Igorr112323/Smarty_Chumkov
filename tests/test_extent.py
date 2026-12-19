import json
import pytest
from tools.extent_predict import DEFAULT, probability, apply_gate
from tools.dev_minimal import change, minimal

def test_boundary_and_arrays():
    x = {'spans': [dict(start=0, end=2, risk=.7, confidence=.55)], 'meta': {'n_spans': 1}, 'ai_share': .35}
    y = apply_gate(x, [.75,.125,.125], .25)
    assert y['answer_risk'] == .7 and y['spans'][0]['confidence'] == .55
    z = apply_gate(x, [.9,.05,.05], .25)
    assert z['answer_risk']==0 and z['meta']['n_spans']==0 and z['ai_share']==.35
    assert len(x['spans'])==1

def test_head():
    head=json.loads(DEFAULT.read_text('utf8'))
    assert head['schema']=='extent-attention-1'
    assert len(head['rounds'])==55
    x=[0.]*head['width']
    p=probability(x,head)
    assert len(p)==3 and sum(p)==pytest.approx(1)
    with pytest.raises(ValueError):
        probability(x[:-1],head)
    x[-1]=float('nan')
    with pytest.raises(ValueError):
        probability(x,head)

def test_exact_change():
    a = 'Цех доставил 28 деталей на склад.'
    d = 'Цех доставил 18 деталей на склад.'
    s=minimal(a,d)
    assert len(s)==1 and a[s[0]['start']:s[0]['end']+1]=='28'
    assert minimal(a,a)==[]
    assert minimal(a,a+' '+d)==[]
    assert change(d,'Школа доставила 39 книг на склад.') is None
