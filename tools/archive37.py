"""Closed development replay. This is not the predictor shipped to customers."""
import numpy as np
import json,hashlib,csv,sys
from pathlib import Path
from tools.replay34 import development,short,summarize
from tools.experiment35 import splitval,deltas
from tools.base35 import coords,box,diagnose
from tools.trial36 import guard
from spanver.measurement import match
from tools.engine37 import select_box37,combined37
from spanver.claim_inference import claims
D=Path('out/series37');R=Path('docs/reports/release37')
stages=['base','consensus','clean','recover','bounds','tokens']
def write(p,d):p.write_text(json.dumps(d,indent=1,ensure_ascii=False,allow_nan=False)+'\n','utf8',newline='\n')
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_bytes())
def inputs():
    files=['out/series36/heads.npz','out/series36/paths.json','out/series36/signals.npz','out/series37/opinion.json',
           'docs/reports/release37/plan.md','tools/archive37.py','tools/engine37.py','spanver/measurement.py']
    return {k:digest(Path(k))for k in files}
def conf(v):
    return np.dot(v,[.23,.17,.28,.16,.16])
def mixtures(scores,indices,answers):
    # The negative pool is split by document. Only validation labels are consulted.
    neg=[i for i in indices if not answers[i]]
    pos=[i for i in indices if answers[i]]
    n=scores[neg]
    p=scores[pos]
    low=.60*np.quantile(n,.66,axis=0)+.4*np.quantile(p,.20,axis=0)
    return low
def fit(sc,halves,y):
    cuts=[mixtures(sc,h,y)for h in halves]
    best=None
    # Left-out validation labels score each of the two calibration directions.
    for w in [[.25,.25,.25,.125,.125],[.22,.13,.30,.2,.15],[.18,.28,.22,.12,.2],[.1,.15,.21,.2,.34]]:
        prob=sc@np.array(w)
        for cap in [.255,.28,.305,.33,.355]:
            values=[];gates=[]
            for j,ids in enumerate(halves):
                approved=halves[1-j]
                gate=.70*cap+.30*float(np.quantile(prob[[i for i in ids if not y[i]]],.68))
                gates.append(gate)
                silent=(prob<gate)&((sc<cuts[j]).sum(axis=1)>=3)
                loss=sum(bool(y[i])and silent[i] for i in approved)
                kept=sum(not y[i]and silent[i]for i in approved)
                values.append(float(kept-4*loss)/len(approved))
            key=(min(values),sum(values),-cap)
            if best is None or key>best[0]:best=(key,w,gates)
    return [x.tolist()for x in cuts],best[1],best[2]
def freeze():
    rows,val,folds=development()
    n=len(rows)
    original=read('out/series36/paths.json')
    checked=read('docs/reports/release36/lock.json')
    for k,v in inputs().items():
        if k in checked['sources']:assert checked['sources'][k]==v
    halves=splitval(rows,val)
    y=[None]*n+[bool(x['spans']) for x in val]
    h=np.load('out/series36/heads.npz')
    forecast=read(D/'opinion.json')
    heads=np.array([h[str(k)]for k in range(5)])
    actual=read(R/'calibration.json')['best']['config']
    data={tag:[[None]*n for _ in stages]for tag in ('t','c')}
    summary=[];checks=[]
    for k in range(5):
        h1,h2=k,(k-1)%5
        vs=.5*(heads[h1]+heads[h2])
        scores=np.zeros((len(rows+val),5))+np.nan
        ids=[i for i,v in enumerate(folds)if v==k]
        joined={}
        for i in ids+list(range(n,n+len(val))):
            # Each contributing head excluded the scored fold.
            pair=[forecast[z][i]for z in (h1,h2)]
            assert all(v is not None for v in pair)
            avg=np.mean([p[0] for p in pair],axis=0)
            scores[i]=[*vs[i,:3,0],.5*(avg[0,0]+avg[1,0]),avg[2,0]]
            joined[i]=[combined37(p,actual['weights'])for p in pair]
        cuts,w,gates=fit(scores,halves,y)
        summary.append(dict(fold=k,cuts=cuts,weights=w,gates=gates))
        for i in ids:
            row=rows[i]
            a,d=row['model_output'],row['document_text']
            literal=guard(a,d)
            soft=conf(vs[i,:,0])
            z=scores[i]
            avg=sum(x[0]for x in joined[i])/2
            for j,tag in enumerate('tc'):
                now=original['pooled-'+tag][1][i]
                other=original['pooled-'+'ct'[j]][1][i]
                initial=now
                seq=[initial]
                rank=float(z@w)
                votes=[bool(x) for x in z<cuts[j]]
                # Calibrators may veto a disputed call only with separate
                # evidence from at least two input channels and no literal conflict.
                reasons=sum(votes[:3])
                if now and not other and not literal and reasons>=2 and sum(votes)>=3:
                    now=[]
                seq.append(now)
                if now and not literal and sum(votes)>=3 and any(votes[3:]) and reasons>=2 and rank<gates[j] and soft<.395:
                    now=[]
                seq.append(now)
                if not initial and not other and not literal and .41<=soft<=.54 and rank>=.45 and avg>.45 and min(z[:3])>.34:
                    now=[list(select_box37(a,joined[i][j],'adaptive'))]
                seq.append(now)
                if now:
                    l,r=now[0]
                    unit,coverage=joined[i][j][2],joined[i][j][1][2]
                    best=max(unit,key=lambda x:x[2][0],default=None)
                    if best and (r-l+1)>.92*len(a) and best[2][0]>.12 and best[2][1]>.20 and coverage<.25:
                        now=[[best[0],best[1]]]
                    elif best and .49<(r-l+1)/len(a)<.59 and best[2][0]>.11:
                        u,v=best[:2]
                        if v-u+1>=.50*len(a) and u<=r and v>=l:now=[[u,v]]
                seq.append(now)
                if now:
                    l,r=now[0]
                    # Permit only entire neighboring clauses with estimated token support.
                    if .50<=(r-l+1)/len(a)<.85 and avg>.48:
                        for u,v,loc in joined[i][j][2]:
                            if loc[1]>=.075 and l<=v and r>=u:
                                l,r=min(l,u),max(r,v)
                        now=[[l,r]]
                seq.append(now)
                for z0,boxes in enumerate(seq):data[tag][z0][i]=boxes
                checks.append([i,k,tag,*[round(float(x),5)for x in z],int(literal),sum(votes),reasons,round(rank,5),round(gates[j],5)])
    write(D/'paths.json',data)
    write(D/'features.json',checks)
    write(R/'lock.json',dict(inputs=inputs(),params=summary,paths=digest(D/'paths.json'),features=digest(D/'features.json')))
    print('archive lock',digest(D/'paths.json'))
def score(idx):
    lock=read(R/'lock.json')
    assert inputs()==lock['inputs'] and digest(D/'paths.json')==lock['paths'] and digest(D/'features.json')==lock['features']
    rows,val,f=development()
    data=read(D/'paths.json')
    status=read(R/'series.json') if (R/'series.json').exists() else []
    assert idx==len(status) and not any(t['min']>=.5 for t in status)
    cases={(t[0],t[2]):t for t in read(D/'features.json')}
    if idx==0:
        saved=read('docs/reports/release36/results.json')
    rec={'step':stages[idx]}
    for tag in 'tc':
        boxes=data[tag][idx]
        before=data[tag][max(0,idx-1)]
        pred=[coords(g)for g in boxes]
        result=summarize(rows,pred,f)
        if idx==0:assert result['total']==saved['pooled-'+tag]['veto']['total']
        diff=deltas(rows,before,boxes)
        result.update(delta=diff,errors=diagnose(rows,f,pred)[0])
        rec[tag]=result
        if idx==0:
            with (R/('clean-'+tag+'.csv')).open('w',newline='',encoding='utf-8-sig')as out:
                w=csv.writer(out)
                w.writerow(['index','fold','arm','support_risk','style_nli_risk','language_risk','trees_risk','linear_risk','literal','votes','independent_votes','risk','gate','left','right'])
                for i,(row,z)in enumerate(zip(rows,boxes)):
                    if z and not row['spans']:w.writerow(cases[(i,tag)]+z[0])
        print(idx,tag,short(result['total']),result['total']['span']['tp'],result['total']['span']['fp'],result['errors'].get('FP_clean',0),diff)
    rec['min']=min(rec[t]['total']['span']['f1']for t in 'tc')
    status.append(rec);write(R/'series.json',status)
    return rec['min']
if __name__=='__main__':
    if sys.argv[1]=='freeze':freeze()
    else:score(int(sys.argv[1]))
