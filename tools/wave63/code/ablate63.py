"""Prespecified fixed comparisons, full evaluator, no threshold tuning or model selection."""
from common63 import *
from continuity63 import source
from fitS63 import prepare,DIAG,MENU,PLAN,FOLDER,load
import ground63 as base,scope63 as sc,lean63 as lean,resolve63 as res,memory63 as mem,stack63 as rt
from scipy.stats import rankdata
LAYER=RUN/'S/ablation'
FIELDS=('entropy','doc_mass','cosine','surprisal','posterior')
MASK=('intact',)+FIELDS+('all',)
KEY=[MENU[j] for j in DIAG[::3]]

def activation(rows,docs,idx,theta):
    result={}
    for i in idx:
        vals=[mem.channels(b['lm'],theta) for a,b,w,e in docs[i]]
        assert len(vals)==len(docs[i])
        result[i]=vals
    return result
def mean(ch):
    x=np.asarray([t for items in ch.values() for block in items for t in block],float)
    return x.mean(0).tolist()
def influence(g,docs,records):
    v=[]
    y=[]
    for i,sample in sorted(records.items()):
        indicators=[(p['start'],p['end']) for p in g[i]['spans']]
        for (a,b,words,events),ch in zip(docs[i],sample,strict=True):
            for (l,r),vec in zip(b['coords'],ch,strict=True):
                label=int(any(x<=l<=d or x<=r<=d for x,d in indicators))
                y.append(label);v.append(vec)
    x=np.asarray(v,dtype=float)
    y=np.asarray(y,dtype=np.int64)
    n=int(y.sum())
    m=len(y)-n
    h,d,c,z,p=x.T
    raw=(h,1-d,1-c,np.minimum(1.,z/14.),1-p)
    signals=raw+(np.sum(np.asarray(raw).T*np.array([.18,.10,.26,.16,.3]),axis=1),)
    out={}
    for t,name in zip(signals,(*FIELDS,'combined'),strict=True):
        rank=rankdata(t,method='average')
        wins=int(2*rank[y==1].sum())-n*(n+1)
        auc=wins/(2*n*m) if n*m else None
        brier=float(np.sum((t-y)**2))
        out[name]=dict(auc=auc,auc_numerator=wins,auc_denominator=2*n*m,
            brier_sum=brier,brier_mean=brier/len(y),mean=float(t.mean()))
    return dict(token_positives=n,token_negatives=m,nll_sum=float(z.sum()),nll_mean=float(z.mean()),channels=out)

def fixed(q,values,avg,j):
    if j==0:return values
    if j==6:return [tuple(avg)]*len(values)
    t=j-1
    return [x[:t]+(avg[t],)+x[t+1:] for x in values]

def predictions(doc,vals,avg,recipe,include=True):
    outputs={name:() for name in MASK[int(not include):]}
    for (a,b,w,e),ch in zip(doc,vals,strict=True):
        for j,name in enumerate(MASK):
            if name not in outputs:continue
            edited=fixed(doc,ch,avg,j)
            pred=rt.features(a,b,w,e,edited)
            outputs[name]+=rt.decide(pred,recipe)
    return outputs
def check():
    assert PLAN==plan('S') and sha(RUN/'S/lock.json')==read(RUN/'S/results.json')['lock']
    assert read(FOLDER/'ready.json')['start']==sha(FOLDER/'start.json')
    pins=read(RUN/'S/start.json')['files']
    assert all(sha(CODE/n)==h for n,h in pins.items())
    assert KEY==[(i,0,2,.7,.25,3) for i in (1,2,3)]

def run():
    check()
    lock(LAYER/'start.json',dict(utc=now(),code=sha(Path(__file__)),plan=PLAN,weights=sha(FOLDER/'ready.json'),
        open_results=sha(RUN/'S/results.json'),recipe=KEY,mask=MASK))
    g,v,t,splits,groups,rec=source()
    docs=prepare(g)
    ref=read(RUN/'S/results.json')['metrics']
    out={}
    for s,part in splits.items():
        for h in range(3):
            pred={side:{j:[None]*len(g) for j in MASK} for side in 'CT'}
            scores={side:{} for side in 'CT'}
            training=[]
            for k in range(5):
                info=load(s+str(k))
                ix,c,t=role(part,k)
                assert digest(ix)==info['index']
                theta=info['theta'][:10+h]
                avg=mean(activation(g,docs,ix,theta))
                training.append(dict(k=k,fit=info['index'],means=avg,theta=digest(theta)))
                for side,ids in [('C',c),('T',t)]:
                    batch=activation(g,docs,ids,theta)
                    scores[side].update(batch)
                    for i in ids:
                        result=predictions(docs[i],batch[i],avg,KEY[h])
                        for j in MASK:pred[side][j][i]=result[j]
            for side in 'CT':
                assignment=[(k-int(side=='C'))%5 for k in part]
                name=s+'.'+side
                joined={key:slim(test_set(g,items,assignment)) for key,items in pred[side].items()}
                diag=ref[name][str(DIAG[3*h])]
                assert jbytes(joined['intact'])==jbytes(diag)
                audit=dict(total=influence(g,docs,scores[side]),folds=[influence(g,docs,
                    {i:scores[side][i] for i in range(len(g)) if assignment[i]==k}) for k in range(5)])
                assert audit['total']['token_positives']==7498 and audit['total']['token_negatives']==13338
                record=dict(fit=training,counters=joined,attention=audit)
                out[name+'.'+str(h+1)]=record
                if side=='T':
                    print('open ablation',name,h+1,round(audit['total']['nll_mean'],6),
                          [round(v['auc'],5) for v in audit['total']['channels'].values()],now(),flush=True)
    means=[mean(activation(g,docs,list(range(len(g))),load('full')['theta'][:n])) for n in (10,11,12)]
    lock(LAYER/'results.json',dict(utc=now(),start=sha(LAYER/'start.json'),full_means=means,metrics=out))
    print('ablation complete',sha(LAYER/'results.json'),now(),flush=True)

def development(g,v,commit):
    # Only for a subsequent single, immutable list of validation candidates.
    check()
    anchor=RUN/'slate.json'
    assert anchor.exists() and sha(anchor)==commit
    evidence=read(LAYER/'results.json')
    assert sha(Path(__file__))==read(LAYER/'start.json')['code']
    path=LAYER/'validation.json'
    if path.exists():raise FileExistsError(path)
    docs=[]
    for r in v:
        a=r['model_output'];d=r['document_text']
        ev=sc.statements(a,d)
        blocks=list(lean.prepare(a,d))
        parts=res.slices(ev,[b['bounds'] for b,_ in blocks])
        docs.append([(a,b,words,q) for (b,words),q in zip(blocks,parts,strict=True)])
    values=[]
    for h in range(3):
        idx=list(range(len(v)))
        batch=activation(v,docs,idx,load('full')['theta'][:10+h])
        avg=evidence['full_means'][h]
        preds=[predictions(doc,batch[i],avg,KEY[h],False) for i,doc in enumerate(docs)]
        table={}
        for j in MASK[1:]:
            z=[p[j] for p in preds]
            table[j]=dict(total=total25(evaluate(v,list(map(mockup,z)))),coords=digest(z))
        values.append(dict(counters=table,attention=influence(v,docs,batch),reference='S-'+str(DIAG[3*h])))
    return lock(path,dict(utc=now(),slate=commit,start=sha(LAYER/'start.json'),definition=sha(LAYER/'results.json'),metrics=values))

if __name__=='__main__':run()
