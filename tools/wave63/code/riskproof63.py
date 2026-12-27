"""Exact decoding of saved open risk diagnostics. No source text or model needed."""
from pathlib import Path
import sys
from fractions import Fraction as F
sys.path.insert(0,str(Path(__file__).resolve().parent))
from proofkit63 import filehash,read,ensure,sat,csvbytes
REG='2054a667f384cd8ee0be386ee35a7821c8871e14ca7a7cd5a158de70cca44343'
RESULT='c0b7e6fb31f48e8a930c41429e1b91f2d0be423a526396cb53fe0374490a011c'
SCORES=['answer_risk','confidence_coverage','confidence_iou','confidence_iou_type']
LEVELS=['coverage','one','iou','tokens','answers','audit']
TAGS=['TP','FP','FN','TN']
def ratio(u,v):return str(F(u)/v) if v else ''
def verify_risk(ev,src):
    root=ev/'risk'
    m=ensure(root/'registration.json',REG)
    d=ensure(root/'summary.json',RESULT)
    item=ensure(ev/'validation/receipts/Q-18651/verified.json',m['open_receipt'])
    assert d['registration']==REG and d['program']==filehash(src/'code/riskstats63.py')
    assert d['predictor_calls']==d['acceptance_calls']==0
    assert m['plan']==filehash(root/'plan.md')
    assert d['method']==m['model']==item['name']=='Q-18651' and read(ev/'frozen.json')['primary']==m['model']
    assert m['frozen']==filehash(ev/'frozen.json') and m['slate']==filehash(ev/'slate.json')
    assert m['matrix']==item['matrix'] and m['events']==item['events']
    open_receipt=read(ev/'audit/open.json')
    assert m['registry']==open_receipt['receipt_file']
    assert m['evaluation']==open_receipt['approved']['spanver/evaluate.py']
    assert m['formula']==open_receipt['approved']['tools/rule39.py']
    for field,name in [('inputs','continuity'),('recount','recount'),('reader','singlefixed')]:
        assert m[field]==filehash(src/'code'/(name+'63.py'))
    sat([item['utc'],read(ev/'frozen.json')['utc'],m['utc'],d['utc']])
    v=item['total']
    groups=d['groups']
    assert len(v)==25 and set(groups)==set(TAGS)
    assert [sum(g['vector'][i] for g in groups.values()) for i in range(25)]==v
    assert sum(g['correct_types'] for g in groups.values())==item['metrics']['type_correct']==9
    detail=[];outcomes={}
    for j,t in enumerate(TAGS):
        g=groups[t]
        u=g['vector']
        assert len(u)==25 and all(type(x) is int and x>=0 for x in u)
        assert g['answers']==v[16+j]==u[16+j]==sum(u[16:20])
        assert u[0]+u[2]==u[4]+u[6]==u[8]+u[10]==g['gold']
        assert u[4]+u[5]==u[8]+u[9]==g['preds']==u[20]+u[21]+u[24]
        assert not any(u[k] for k in (3,7,11))
        assert 0<=g['correct_types']<=u[8] and 0<=g['multi_p']<=g['preds'] and 0<=g['multi_g']<=g['gold']
        if t in ('FP','TN'):assert g['gold']==0
        if t in ('FN','TN'):assert g['preds']==0
        for i,name in enumerate(LEVELS):
            a,b,c,z=u[4*i:4*i+4]
            detail.append(dict(outcome=t,pairs=g['answers'],predictions=g['preds'],gold=g['gold'],
              level=name,TP=a,FP=b,FN=c,TN=z if i>=3 else None,outside=u[24] if i==5 else None,
              predictions_covering_several=g['multi_p'] if i==0 else None,gold_covered_by_several=g['multi_g'] if i==0 else None,
              type_correct=g['correct_types'] if i==2 else None,origin='risk/summary.json'))
    predictions=v[4]+v[5]
    target=[v[16]+v[18],predictions-v[1],v[8],item['metrics']['type_correct']]
    assert set(SCORES)==set(d['signals'])
    rows=[];scores=[]
    for j,name in enumerate(SCORES):
        stats=d['signals'][name]
        n0=150 if j==0 else predictions
        assert stats['n']==n0 and len(stats['bins'])==5
        P=PP=PY=Y=n=abs_sum=0
        for i,band in enumerate(stats['bins']):
            assert band['k']==i
            l=band['n']; y=band['y']; p,pp,py=(F(band[q]) for q in ('p','pp','py'))
            lo=F(i,5);hi=F(i+1,5)
            assert 0<=y<=l and l*lo<=p<=l*hi and p*p<=pp*l and pp<=p and 0<=py<=min(y,p)
            assert lo*y<=py<=hi*y and lo*(l-y)<=p-py<=hi*(l-y)
            if i!=4 and l:assert p<l*hi
            assert pp-2*py+y>=0
            rows.append(dict(score=name,band=i,left=str(lo),right=str(hi),closed_right=i==4,n=l,
                     events=y,score_sum=str(p),square_sum=str(pp),positive_score_sum=str(py),
                     score_average=ratio(p,l),observed=ratio(y,l),bias=ratio(p-y,l),
                     source='risk/summary.json'))
            P+=p;PP+=pp;PY+=py;Y+=y;n+=l;abs_sum+=abs(p-y)
        assert n==n0 and Y==target[j]
        values=dict(average=ratio(P,n),rate=ratio(Y,n),offset=ratio(P-Y,n),brier=ratio(PP-2*PY+Y,n),
                    flat=ratio(Y*(n-Y),n*n),ece=ratio(abs_sum,n))
        assert all(stats[k]==val for k,val in values.items())
        assert 0<=F(values['brier'])<=1 and abs(F(values['offset']))<=F(values['ece'])<=1
        scores.append(dict(score=name,n=n,events=Y,**values,
            excess_brier=str(F(values['brier'])-F(values['flat'])),source='risk/summary.json'))
    for j in [2,3]:
        assert all(rows[5+j0][key]==rows[5*j+j0][key] for j0 in range(5) for key in ('n','score_sum','square_sum'))
    return {'decomposition.csv':detail,'confidence.csv':scores,'confidence-bins.csv':rows}
def publish():
    from collect63 import w,k,ev,copy,put
    for n in ('registration.json','plan.md','summary.json'):copy(w/'publication/risk'/n,ev/'risk'/n)
    for name,rows in verify_risk(ev,w).items():
        put(k/'tables'/name,csvbytes(rows));print(name,len(rows))
    copy(w/'code/riskproof63.py',k/'tools/riskproof63.py')
if __name__=='__main__':
    assert __debug__
    publish()
