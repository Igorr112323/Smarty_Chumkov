"""Exact bounded within-request reuse; no data, model fit or product timing."""
import pytest
from spanver import ensemble, precision


def test_score_reuse_preserves_every_row_and_does_not_cross_requests(monkeypatch):
    calls=[]
    def score(vector, head):
        calls.append(tuple(vector))
        return sum(vector)/10.
    monkeypatch.setattr(ensemble,'model_risk',score)
    table={'gate_probability':.7,'rows':[{'start':i,'end':i,'risk':i/10.,'head_vector':list(v)}
                                     for i,v in enumerate(((1.,2.),(2.,3.),(1.,2.),(0.,0.),(0.,0.)))]}
    expected=dict(table,rows=[dict(r,lexical_risk=r['risk'],model_risk=sum(r['head_vector'])/10.,
                 risk=.9*r['risk']+.1*(sum(r['head_vector'])/10.))for r in table['rows']])
    assert ensemble.score_table(table,{},.1)==expected
    assert len(calls)==3
    assert ensemble.score_table(table,{},.1)==expected
    assert len(calls)==6  # never reuse another request's vectors/results
    monkeypatch.setattr(ensemble,'SCORE_CACHE_LIMIT',1)
    assert ensemble.score_table(table,{},.1)==expected
    assert len(calls)==10  # exact fallback after cache is full, no dropped rows


def test_word_memoizer_is_bounded_exact_and_discarded_per_context():
    calls=[]
    def pure(value):
        calls.append(value)
        return value.lower()
    cached=precision._request_word(pure)
    assert cached('Учебный')==cached('Учебный')=='учебный'
    assert len(calls)==1
    other=precision._request_word(pure)
    assert other('Учебный')=='учебный' and len(calls)==2
    for i in range(520):cached(str(i))
    before=len(calls)
    assert cached('519')==cached('519')=='519'
    assert len(calls)==before+2  # filled cache always falls back to exact function
    assert cached('X'*4097)==cached('X'*4097)=='x'*4097
    assert len(calls)==before+4


@pytest.mark.parametrize('answer,document',[
    ('Учебный насос исправен. Новый объект создан.','Учебный насос исправен.'),
    ('На заводе выпущено 74 детали, на складе 31.','На заводе выпущено 47 деталей, на складе 13.'),
    ('Охлаждение вызвало нагрев; нагрев вызвал охлаждение.','Нагрев вызвал охлаждение.'),
    ('Только новый насос запрещён. Старый насос разрешён.','Новый насос разрешён. Старый насос запрещён.'),
    ('ООО «Вектор» выпустило Ё-образный насос.','ООО «Вектор» выпустило насос.'),
    ('ΟΣ ΣΟΣ A\u200bB ﬃ. Учебный текст не отсутствует.','ΟΣ ΣΟΣ AB ffi. Учебный текст отсутствует.'),
])
def test_precision_evidence_full_row_equality_with_and_without_reuse(monkeypatch,answer,document):
    options=dict(precision.config().get('parameters',{}),logical_evidence=True)
    # Mechanically compare all overlapping character ranges, not labels/scores.
    rows=[{'text':answer[left:stop],'start':left,'end':stop-1}
          for left in range(0,len(answer),5)for stop in range(left+1,len(answer)+1,7)]
    fast=precision.Context(answer,document,options)
    actual=[fast.analyse(row)for row in rows]
    monkeypatch.setattr(precision,'_request_word',lambda function:function)
    reference=precision.Context(answer,document,options)
    assert actual==[reference.analyse(row)for row in rows]
