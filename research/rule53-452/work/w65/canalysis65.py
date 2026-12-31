"""Unchanged original rule53. Aggregate development analysis. Never emit per-pair data."""
from series65 import *
from collections import defaultdict
from itertools import chain
def bucket(x,limits):
    return next(('<'+str(y) for y in limits if x<y),'>='+str(limits[-1]))
def size(x):
    return bucket(x,[.1,.25,.50,.67,.9,.99])
def one(g,f,s):
    data=raw_inputs(g,f,s,'C')
    a0=defaultdict(lambda:np.zeros(31,np.int64))
    for pair,row in zip(g,data,strict=True):
        a=pair['model_output'];d=pair['document_text'];p=row['spans'];n=len(a)
        with lexical_session():
            h=support.Support(a,d)
            before,op=fix.annotated(p,a,d,0,score=h)
            out=fix.rule53.merge_adjacent(before,1,None)
            assert out==rule53.transform(p,a,d)
            vals=independent.evidence(pair)(independent.tos(out))
            gold=pair['spans']
            goldw=[(x['end']-x['start']+1)/n for x in gold]
            goldc=[sum(x<.25 for x in goldw),sum(x>=.5 for x in goldw),sum(x>=.99 for x in goldw)]
            pub=[(x['end']-x['start']+1)/n for x in out]
            box=np.array([*vals,1,len(gold),*goldc,len(out)],np.int64)
            direct=bool(p) and all(float(x['risk']) in (.94,.95,.96,.98) for x in p)
            wu=h.wu(a)
            numerals=fix.corrected(a)
            n_missing=numerals-fix.corrected(d)
            risk=row['answer_risk']
            group=dict(action=op,head=row['method'],sentences=min(len(h.sentences),5),length=bucket(n,[50,100,200,320,500,1000]),
                predictor=('direct' if direct else 'raw' if p else 'none'),risk=bucket(risk,[.01,.2,.3,.4,.5,.6,.7,.8,.94,.99]),
                missing='no num' if not numerals else 'none' if not n_missing else 'all' if n_missing==numerals else 'some',
                height=size(max(pub)) if pub else 'none',num_raw=min(len(p),3),num_pred=min(len(out),3),
                wu=bucket(wu,[.1,.2,.3,.4,.5,.6,.7,.8,.9]),doc_len=bucket(len(d),[400,1000,2000,4000,8000,16000]),
                num_sent_raw=bucket(len(h.sentences),[2,3,4,5]) if p else 'none',
                overall='all')
            group.update(**{'action_'+k:op+'_'+str(group[k]) for k in ('risk','missing','wu','sentences','length','head','predictor')})
            for key,x in group.items():
                a0[(key,str(x))]+=box
    result=read(rp.LANE/'complete.json')['methods']['ref61-rule53'][s+'.C']
    assert a0['overall','all'][:25].tolist()==result['total']
    rows=[]
    for (grp,label),arr in sorted(a0.items()):
        N,ng,lo,large,full,ns=map(int,arr[25:])
        if N<5:continue
        rows.append(dict(scheme=s,category=grp,band=label,pairs=N,gold=ng,gold_short=lo,gold_majority=large,gold_entire=full,spans=ns,
                     covered=arr[0],one=arr[4],iou=arr[8],interior_fn=arr[10]-arr[2],
                     ttp=arr[12],tfp=arr[13],tfn=arr[14],ttn=arr[15],atp=arr[16],afp=arr[17],afn=arr[18],atn=arr[19]))
    return rows
if __name__=='__main__':
    f0=U/'canalysis'
    assert sha(f0/'registration.json')=='02006b4d34346f6af149f23f095f444325af74b64e698074f8a7275058b8f1db'
    assert sha(f0/'plan.md')==read(f0/'registration.json')['plan']
    assert sha(rp.LANE/'complete.json')==PROOF
    start=once(f0/'a1/start.json',dict(utc=now(),script=sha(Path(__file__)),reference=PROOF,select=False,calibration_only=True))
    g,t,f,groups,meta=train_only()
    rows=list(chain.from_iterable(one(g,f,s) for s in SCHEMES))
    h=save_bytes(O/'canalysis.csv',as_csv(rows))
    print('Done',len(rows),h,once(f0/'a1/complete.json',dict(utc=now(),analysis=start,aggregate=h)))
