"""Exploratory grouped C diagnostics, trained scores and intervals from width-347 only."""
from head65 import *
from width import widen65 as t
from collections import defaultdict
DIR=U/'decompose'
PIN='c20fdcd6b939523a1a7790af2a9b1144b7de48b0d5b39e62981524a5233f443c'
def strata(g,folds,scheme):
    points=raw_inputs(g,folds,scheme,'C')
    fast=validated_fast(scheme,folds)
    bucket=defaultdict(lambda:np.zeros(35,np.int64))
    for z,p,k in zip(g,points,folds[scheme],strict=True):
        a=z['model_output'];d=z['document_text'];n=len(a)
        x=p['spans']
        with lexical_session():
            st=t.dual.Paired(x,a,d,fast[(k-1)%5])
            pred=t.output(st,(0.,.48,0,.60,0))
            assert pred==t.restore(x,a,d,t.menu()[347],fast=fast[(k-1)%5])
            gold=z['spans']
            base=st.pipe.base(0) if st.pipe.first is None else st.pipe.first
            stat=independent.evidence(z)(independent.tos(pred))
            positive=bool(pred)
            on='+' if positive else '-'
            op='early' if st.stop else 'raw' if x and st.pred else 'quiet_raw' if x else 'number' if base else 'recover' if st.pred else 'absent'
            size=sum((j['end']-j['start']+1) for j in pred)/n
            full=sum((j['end']-j['start']+1)*2>=n for j in gold)
            exact=sum((j['end']-j['start']+1)*100>=99*n for j in gold)
            v=st.pipe.score().wu(a)
            sent=min(6,len(st.pipe.score().sentences))
            cut=lambda i:round(int(i*10)*.1,1)
            modern=bool(t.ev.NOTICE.search(a));turn=bool(t.ev.TURN.search(a));intro=bool(t.ev.META.search(a))
            diag=dict(origin=op,method=p['method'],support=cut(v),width=cut(size),length=min(9,n//100),sentences=sent,
                  original=bool(x),alerts=str(int(modern))+str(int(turn))+str(int(intro)),rawrisk=cut(p['answer_risk']),
                  copies=any(t.dual.gate.sup.normalized(s) in st.pipe.score().doc for i,j,s in st.pipe.score().sentences),total='all')
            if not st.stop:
                diag.update(gate=cut(st.v[3]),p=cut(st.p),w=cut(st.w),m=cut(st.m),ratio=cut(st.w/st.p),local=cut(st.best[2]),
                   pos=min(4,5*st.best[0]//n),peak=cut(st.pipe.peak()[0]),asym=cut(st.p-v),path=op+'_v'+str(cut(st.v[3])))
            hist=np.array([*stat,1,len(gold),full,exact,len(pred),stat[13] if not gold else 0,
                stat[14] if positive else 0,int(bool(gold and pred and not stat[8])),int(bool(gold and pred and not stat[0])),
                int(bool(gold and pred and not full))],np.int64)
            for cat,h in diag.items():bucket[cat,on,str(h)]+=hist
    refs=read(U/'width/a1/complete.json')['methods']['rule53-width-347'][scheme+'.C']
    assert (bucket['total','+','all']+bucket['total','-','all'])[:25].tolist()==refs['total']
    rows=[]
    for (name,decision,group),v in sorted(bucket.items()):
        if v[25]<5:continue
        extra=['n','gold','major','entire','pred','fp_clean','fn_local','ans_wrong_iou','ans_wrong_cov','ans_small']
        rows.append(dict(scheme=scheme,key=name,decision=decision,band=group,**dict(zip(extra,v[25:])),cover=v[0],
            strict=v[8],atp=v[16],afp=v[17],afn=v[18],atn=v[19],ttp=v[12],tfp=v[13],tfn=v[14],ttn=v[15]))
    print(scheme,'aggregate C confirmed',len(rows),now(),flush=True)
    return rows
if __name__=='__main__':
    assert sha(DIR/'registration.json')==PIN
    plan=read(DIR/'registration.json')
    assert sha(DIR/'plan.md')==plan['plan'] and sha(U/'width/a1/complete.json')==plan['width']
    begin=once(DIR/'a1/start.json',dict(utc=now(),source=plan['width'],registration=PIN,script=sha(Path(__file__))))
    g,_,folds,_,_=train_only()
    results=list(chain.from_iterable(strata(g,folds,s)for s in SCHEMES))
    h=save_bytes(O/'decompose-C.csv',as_csv(results))
    print('Development only',h,once(DIR/'a1/complete.json',dict(utc=now(),begin=begin,aggregate=h,rows=len(results))))
