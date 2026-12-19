"""Input-only arbitration of previously published predictions on known folds.

These are exploratory estimates from stored predictions, not new release weights.
Both threshold directions are consulted for each document. No labels for arbitration.
"""
from tools.replay34 import development,read,HISTORY,dump,summarize,short
from tools.score34 import risk
from spanver.evidence34 import NOTICE,META,TURN,roots
from spanver.support_windows import _HEADER


def choose(a,d,proposals,metrics,orientation,mode):
    agreed=all(proposals)
    p=sum(map(risk,metrics))/len(metrics)
    if not any(proposals):
        return []
    if not agreed and p < (.20 if mode=='open' else .27):
        return []
    if mode in ('abstain','support') and p<.20:
        return []
    if mode=='support' and a.strip() in d:
        return []
    majority={}
    for pred in metrics:
        (reply,whole,mass),items=pred
        for start,end,confidence in items:
            majority[(start,end)]=majority.get((start,end),0)+confidence/len(metrics)
    def score(box):
        left,right=box
        signal=sum(conf*max(0,min(right,v)-max(left,u)+1)/(v-u+1)
                   for (u,v),conf in majority.items())
        return signal
    options=[x[0] for x in proposals if x]
    if orientation:
        options.reverse()
    best=options[0]
    for option in options[1:]:
        if score(option) > score(best)+.01:
            best=option
    left,right=best
    if mode=='support':
        document=set(roots(_HEADER.sub('',d)))
        seq=roots(a[left:right+1])
        if p<.31 and len(seq)>=5 and all(x in document for x in seq):
            return []
    return [dict(start=left,end=right)]


if __name__=='__main__':
    rows,val,folds=development()
    history=read(HISTORY/'23-final-coords.json')
    data=[read(f'out/{m}-34.json') for m in ('compact','ground')]
    out={}
    for name in ['open','balanced','abstain','support']:
        for orientation in (0,1):
            preds=[]
            for i,(r,f) in enumerate(zip(rows,folds)):
                scores=[d[k][i] for d in data for k in (f,(f-1)%5)]
                preds.append(choose(r['model_output'],r['document_text'],
                                    [history[t][i] for t in 'tc'],scores,orientation,name))
            key=name+'-'+'tc'[orientation]
            out[key]=summarize(rows,preds,folds)
            print(key,short(out[key]['total']),flush=True)
    dump('fusion.json',out)
