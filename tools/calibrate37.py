"""Choose the portable configuration on validation only, then save all five-fold predictions."""
from pathlib import Path
import math,json,re,statistics,hashlib
from functools import lru_cache
import numpy as np
from tools.experiment35 import splitval
from tools.replay34 import development, short, summarize
from tools.engine37 import combined37,box37,select_box37
from spanver.measurement import match,measure
from spanver.evidence34 import direct,aligned_spans,dense
D=Path('out/series37')
R=Path('docs/reports/release37')
def write(path,obj):
    path.write_text(json.dumps(obj,ensure_ascii=False,allow_nan=False,indent=1)+'\n','utf8',newline='\n')
def fixed(row):
    a,d=row['model_output'],row['document_text']
    if dense(a,d):
        return [] if a.strip() in d else aligned_spans(a,d)
    return direct(a,d)
def intervals(pred):
    return [(s['start'],s['end']) for s in pred]
def calibrate(r,v,f,logits):
    n=len(r)
    halves=[[i-n for i in p] for p in splitval(r,v)]
    truth=[intervals(row['spans']) for row in v]
    words=[[(m.start(),m.end()-1)for m in re.finditer(r'\S+',row['model_output'])] for row in v]
    special=[fixed(x)for x in v]
    @lru_cache(None)
    def counts(i,regions):
        gold=truth[i]
        def tokens(parts):
            return set(t for t,(l,h) in enumerate(words[i]) if any(l<=b and h>=a for a,b in parts))
        a,b=tokens(gold),tokens(regions)
        tp=len(match(regions,gold))
        return [tp,len(regions)-tp,len(gold)-tp,len(a&b),len(b-a),len(a-b),len(words[i])-len(a|b),
            int(bool(gold and regions)),int(not gold and bool(regions)),int(bool(gold) and not regions),int(not gold and not regions)]
    neg=np.array([counts(i,())for i in range(len(v))])
    masks=[np.array([i in h for i in range(len(v))])for h in halves]
    configs=[]
    def stats(c):
        t,p,g,a,b,d,e,u,v,w,x=c.tolist()
        return [2*t/max(1,2*t+p+g),2*a/max(1,2*a+b+d),2*u/max(1,2*u+v+w),b/max(1,b+e),v/max(1,v+x)]
    mixers=[(1,0,0),(0,1,0),(0,0,1),(.45,.35,.20),(.6,.25,.15),(.25,.25,.50),(.20,.10,.70),(.70,.10,.20),(.35,.55,.10),(.5,.5,0)]
    for w in mixers:
        scores=[combined37(s,w)for s in logits[-1][n:]]
        confidence=np.array([s[0]for s in scores])
        quantiles=[float(np.quantile([confidence[i] for i in ids if not truth[i]],.70)) for ids in halves]
        for mode in ['whole','local','hybrid','adaptive','context','token','clause','conditional']:
            pred=[tuple(intervals(s)) if s is not None else (select_box37(x['model_output'],score,mode),)
                    for s,x,score in zip(special,v,scores)]
            diff=np.array([counts(i,spans)for i,spans in enumerate(pred)])-neg
            for threshold in range(22,49):
                cuts=[round(.75*threshold/100+.25*q,6) for q in quantiles]
                variants=[];each=[]
                for k,c in enumerate(cuts):
                    active=(confidence>=c)|np.array([x is not None for x in special])
                    vector=neg+active[:,None]*diff
                    variants.append(stats(vector.sum(0)))
                    each.append(stats(vector[masks[1-k]].sum(0)))
                lower=np.min(variants,axis=0)
                upper=np.max(variants,axis=0)
                feasible=upper[3]<=.35 and upper[4]<=.35 and lower[1]>=.55 and lower[2]>=.65
                slack=max(0,upper[3]-.35)+max(0,upper[4]-.35)+max(0,.55-lower[1])+max(0,.65-lower[2])
                key=[int(feasible),round(float(lower[0]-slack),9),float(min(q[0] for q in each)),float(lower[1]),float(lower[2]),-abs(cuts[1]-cuts[0])]
                configs.append(dict(weights=w,anchor=threshold/100,cuts=cuts,rule=mode,metrics=variants,cross=each,key=key))
    configs.sort(key=lambda c:c['key'],reverse=True)
    win=configs[0]
    write(D/'grid.json',configs)
    report={}
    for title,pick in [('trees',lambda x:x['weights'][0]==1),('bags',lambda x:x['weights'][1]==1),('style',lambda x:x['weights'][2]==1),
                      ('whole',lambda x:x['rule']=='whole'),('best',lambda x:True)]:
        cfg=next(c for c in configs if pick(c))
        report[title]={'config':cfg,'validation':[]}
        for cut in cfg['cuts']:
            preds=[s if s is not None else box37(row['model_output'],combined37(h,cfg['weights']),cut,cfg['rule'])
                   for s,row,h in zip(special,v,logits[-1][n:])]
            report[title]['validation'].append(measure(v,preds))
        print(title,cfg['weights'],cfg['rule'],cfg['cuts'],short(report[title]['validation'][0]),short(report[title]['validation'][1]),flush=True)
    write(R/'calibration.json',report)
    return win
def main():
    D.mkdir(exist_ok=True);R.mkdir(parents=True,exist_ok=True)
    r,v,f=development()
    probs=json.loads((D/'opinion.json').read_bytes())
    cfg=calibrate(r,v,f,probs)
    payload=json.loads((D/'train.json').read_bytes())
    payload.update(dict(weights=cfg['weights'],rule=cfg['rule'],threshold=sum(cfg['cuts'])/2,
                        schema='portable-37',cuts=cfg['cuts']))
    blob=json.dumps(payload,separators=(',',':'),allow_nan=False).encode()
    (D/'compact37.json').write_bytes(blob)
    print('Locked',hashlib.sha256(blob).hexdigest(),flush=True)
    results={}
    specials=[fixed(x)for x in r]
    for k,cut in enumerate(cfg['cuts']):
        pred=[]
        for i,(row,fold,s)in enumerate(zip(r,f,specials)):
            opinion=probs[(fold-k)%5][i]
            assert opinion is not None
            pred.append(s if s is not None else box37(row['model_output'],combined37(opinion,cfg['weights']),cut,cfg['rule']))
        results['TC'[k]]=summarize(r,pred,f)
        print('portable',k,short(results['TC'[k]]['total']))
    write(R/'portable-oof.json',results)
    val=[s if s is not None else box37(x['model_output'],combined37(p,cfg['weights']),payload['threshold'],cfg['rule'])for x,p,s in zip(v,probs[-1][len(r):],map(fixed,v))]
    write(D/'portable-val.json',val)
    print('deployed val',short(measure(v,val)))
if __name__=='__main__':main()
