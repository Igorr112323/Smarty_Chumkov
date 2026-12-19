"""Train-only three-class error extent estimator and reranker. No evaluation data in fit()."""
import json
from pathlib import Path
import numpy as np
from tools.dev_local import feature_arrays, learner
from tools.check_ranks import read
from tools.dev_vote import utility
from spanver.module import verify
from spanver.measurement import measure, hit
from spanver.protocol_candidates import candidate_spans

def fit(train,tables):
    x,y,c,g,k,_=feature_arrays(train,tables)
    models={}
    # Remove neural columns for the cheap ablation (lexical/full + 66 aggregate).
    w=x.shape[1]-106
    assert w>0
    for name,mask in [('full',np.arange(x.shape[1])),('lex',np.r_[0:w,w+40:x.shape[1]]),('attention',np.r_[0:w+12,w+16:w+28,w+32:x.shape[1]])]:
        models[name]=(mask,learner().fit(x[:,mask],y))
    return models

def decide(row,reference,probs,policy):
    if not reference:
        return [],0.
    a=row['model_output']
    length=len(a)
    span=reference[0]
    q=(span['end']-span['start']+1)/length
    _,small,broad=probs
    strength=small+broad
    if policy=='presence':
        return reference,strength
    if policy.startswith('repair'):
        # If the posterior strongly favours a broad error, expand only a narrow alarm.
        odds=float(policy.split('_')[1])
        if q<.5 and broad>odds*small:
            pool=[(l,r) for l,r,s in candidate_spans(a) if (r-l+1)*2>=length and l<=span['start'] and r>=span['end']]
            if pool:
                l,r=max(pool,key=lambda p:p[1]-p[0])
                return [dict(start=l,end=r)],strength
        return reference,strength
    if policy=='consistent':
        return reference,small*(1-q)+broad*q
    if policy=='strict':
        return reference,small if q<.5 else broad
    if policy=='soft':
        return reference,strength*.5+.5*(small if q<.5 else broad)
    if policy=='confidence':
        return reference,strength*(.5+.5*span['risk'])
    raise ValueError(policy)

def run():
    train=[r for r in read('train') if r['source_dataset'] in ('gold_v3','mfava_train_v3')]
    val=read('val')
    tables=[json.loads(s) for s in Path('out/layers.jsonl').read_text('utf8').splitlines()]
    assert len(tables)==len(train)+len(val)
    models=fit(train,tables[:len(train)])
    x=feature_arrays(val,tables[len(train):])[0]
    preds=[verify(r['model_output'],r['document_text'])['spans'] for r in val]
    out={}
    for name,(mask,model) in models.items():
        probs=model.predict_proba(x[:,mask])
        if name=='lex':
            # Check that inference can use only raw lexical features.
            from tools.dev_rank_study import features
            design=[]
            for row in val:
                fv,items=features(row)
                v=np.array([p[:22] for _,p,_ in items])
                agg=np.r_[v.min(0),v.max(0),v.std(0)] if len(v) else np.zeros(66)
                design.append(np.r_[fv,agg])
            assert np.allclose(design,x[:,mask])
        for policy in ('presence','consistent','strict','soft','confidence','repair_2','repair_4'):
            candidates=[decide(r,base,p,policy) for r,base,p in zip(val,preds,probs)]
            grid={}
            for k in (5,7.5,10,12.5,15,17.5,20,25,30,35,40,45,50):
                selected=[s if v>=k/100 else [] for s,v in candidates]
                grid[str(k)]=measure(val,selected)
            best=max(grid,key=lambda k:utility(grid[k]))
            record=out[name+'_'+policy]=dict(threshold_percent=best,selected=grid[best],grid=grid)
            r=record['selected']['span']
            print(name,policy,best,r['tp'],r['fp'],round(r['f1'] or 0,4),flush=True)
    Path('out/filter.json').write_text(json.dumps(out,separators=(',',':'))+'\n','utf8',newline='\n')

if __name__=='__main__':
    run()
