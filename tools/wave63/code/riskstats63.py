"""Post-selection diagnostics from the single saved validation ledger. No inference, re-estimation or threshold change."""
from common63 import *
from continuity63 import source
from fractions import Fraction as F
import validation63,recount63
REG='2054a667f384cd8ee0be386ee35a7821c8871e14ca7a7cd5a158de70cca44343'
PATH=RUN/'publication/risk'
REPORT=PATH/'summary.json'
NAMES=['answer_risk','confidence_coverage','confidence_iou','confidence_iou_type']
def guard(event,args):
    if event.startswith('socket.') or event in ('subprocess.Popen','os.system','os.remove','os.rename','os.rmdir'):
        raise RuntimeError('offline')
    if event=='open':
        path,mode,flags=args
        if flags & (os.O_TRUNC|os.O_CREAT|os.O_WRONLY|os.O_RDWR|os.O_APPEND):
            assert Path(path).resolve()==REPORT and flags & os.O_EXCL
def bins(arr):
    output=[]
    for index in range(5):
        sub=[(p,y) for p,y in arr if min(4,int(p*5))==index]
        p=sum((r for r,y in sub),F())
        yy=sum(y for r,y in sub)
        pp=sum((r*r for r,y in sub),F())
        py=sum((r*y for r,y in sub),F())
        output.append(dict(k=index,n=len(sub),p=str(p),pp=str(pp),py=str(py),y=yy))
    assert sum(q['n'] for q in output)==len(arr)
    l=len(arr)
    mean=sum((q for q,y in arr),F())/l
    freq=F(sum(y for q,y in arr),l)
    diff=sum((q-y for q,y in arr),F())/l
    assert mean-freq==diff
    return dict(bins=output,n=l,offset=str(diff),rate=str(freq),average=str(mean),
                brier=str(sum(((q-y)**2 for q,y in arr),F())/l),flat=str(freq*(1-freq)),
                ece=str(sum((abs(F(t['p'])-t['y']) for t in output),F())/l))
def score(y):
    p=F(str(y))
    assert 0<=p<=1
    return p
def main():
    assert __debug__ and sha(PATH/'registration.json')==REG
    a=read(PATH/'registration.json')
    assert sha(PATH/'plan.md')==a['plan'] and a['frozen']==sha(RUN/'frozen.json') and a['slate']==sha(RUN/'slate.json')
    assert a['inputs']==sha(CODE/'continuity63.py') and a['registry']==sha(RUN/'audit/isolation.json')
    assert a['evaluation']==sha(ROOT/'spanver/evaluate.py') and a['formula']==sha(ROOT/'tools/rule39.py')
    assert a['recount']==sha(CODE/'recount63.py') and a['reader']==sha(CODE/'singlefixed63.py')
    assert read(RUN/'frozen.json')['primary']==a['model']=='Q-18651'
    _,v,_,_,_,_=source()
    sys.addaudithook(guard)
    it,=[x for x in read(RUN/'slate.json')['candidates'] if x['name']==a['model']]
    log=RUN/'validation/receipts'/a['model']
    assert sha(log/'verified.json')==a['open_receipt'] and sha(log/'answers.events')==a['events']
    old=read(log/'verified.json')
    outs,_,_=validation63.records(it)
    assert validation63.groups(outs)==old['measurements']
    spans=[r['spans'] for r in outs]
    m=evaluate(v,spans)
    assert jbytes(m)==jbytes(old['metrics'])
    coords=list(map(recount63.tos,spans))
    mx=recount63.matrix(v,coords)
    assert total25(m)==recount63.total(mx)==tuple(old['total']) and digest(mx)==a['matrix']
    assert digest(coords)==old['coords'] and recount63.type_correct(v,spans)==(9,15)
    groups={key:dict(answers=0,preds=0,gold=0,vector=[0]*25,multi_p=0,multi_g=0,correct_types=0) for key in ('TP','FP','FN','TN')}
    raw={q:[] for q in NAMES}
    for out,row,counters,p in zip(outs,v,mx,coords,strict=True):
        pred=out['spans']
        target=row.get('spans') or []
        g=recount63.tos(target)
        key=('TP' if g else 'FP') if p else ('FN' if g else 'TN')
        box=groups[key]
        box['answers']+=1;box['preds']+=len(p);box['gold']+=len(g)
        assert counters[16:20][['TP','FP','FN','TN'].index(key)]==1
        for j,x in enumerate(counters):box['vector'][j]+=int(x)
        match=dict(recount63.greedy(p,g,True))
        box['multi_p']+=sum(sum(recount63.covers(x,y) for y in g)>1 for x in p)
        box['multi_g']+=sum(sum(recount63.covers(x,y) for x in p)>1 for y in g)
        raw['answer_risk'].append((score(out['answer_risk']),int(bool(g))))
        for j,x in enumerate(p):
            right=j in match and pred[j].get('type')==target[match[j]].get('type')
            box['correct_types']+=int(right)
            flags=[any(recount63.covers(x,y) for y in g),j in match,right]
            for name,flag in zip(NAMES[1:],flags,strict=True):
                raw[name].append((score(pred[j]['confidence']),int(flag)))
    assert tuple(sum(t) for t in zip(*(v['vector'] for v in groups.values()),strict=True))==tuple(old['total'])
    assert [len(raw[n]) for n in NAMES]==[150,39,39,39]
    assert [sum(y for _,y in raw[n]) for n in NAMES]==[46,24,15,9]
    res=dict(utc=now(),registration=REG,program=sha(Path(__file__)),method=a['model'],groups=groups,
             signals={n:bins(raw[n]) for n in NAMES},predictor_calls=0,acceptance_calls=0)
    lock(REPORT,res)
    print('Saved open diagnostic',sha(REPORT),res['utc'])
    for key,vals in res['signals'].items():print(key,{n:s for n,s in vals.items() if n!='bins'})
    for key,r in groups.items():print(key,r)
if __name__=='__main__':main()
