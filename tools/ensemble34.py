"""Development-only diagnostics. The two existing roles are pooled for each input."""
import json
from pathlib import Path
from tools.replay34 import development, read, HISTORY, dump, summarize, short
from tools.score34 import risk
from tools.fusion34 import choose
from spanver.evidence34 import NOTICE, META, TURN, roots


def decide(a,d,old,more,scores,semantic,variant):
    n=len(a)
    p=sum(risk(s) for s in scores)/len(scores)
    base=choose(a,d,old,scores,0,'abstain')
    if variant=='strict' and (not all(old) and not all(more)):
        return []
    if variant=='both' and not any(more) and p<.4:
        return []
    if variant=='sufficient' and p<.36 and max(v for l,r,v in semantic)<.28:
        return []
    if variant=='intro' and NOTICE.search(a) and not TURN.search(a) and p<.36:
        return []
    if variant=='short' and p<.32 and n<110:
        return []
    if variant=='recovery' and not base and all(more) and p>=.42:
        base=choose(a,d,more,scores,0,'abstain')
    if variant=='strong' and not base and p>=.52:
        base=choose(a,d,more,scores,0,'abstain') or [dict(start=0,end=n-1)]
    if variant=='tight' and not base and all(more) and p>.36:
        base=choose(a,d,more,scores,0,'abstain')
    if not base:
        return []
    if variant in ['calibrated','tight','semantic']:
        left,right=base[0]['start'],base[0]['end']
        # Only prefer an overlapping sentence if the two independent channels concur.
        center=(left+right)/2
        weights={}
        for (_,whole,mass),items in scores:
            for l,r,v in items:
                weights[(l,r)]=weights.get((l,r),0.)+v/len(scores)
        for l,r,v in semantic:
            if (l,r) in weights and variant=='semantic':
                weights[(l,r)]+=.10*v
        if weights:
            l,r=max(weights,key=weights.get)
            if weights[(l,r)]>=.12 and l<=center<=r and (r-l+1)*2>=n:
                left,right=l,r
            if variant!='tight' and p>=.55 and (right-left+1)*2>=n:
                left,right=0,n-1
        return [dict(start=left,end=right)]
    return base


def main():
    rows,_,folds=development()
    archived=[read(HISTORY/(n+'-coords.json')) for n in ['23-final','32-inside']]
    model=[read(f'out/{n}-34.json') for n in ['compact','ground']]
    sem=[json.loads(line) for line in Path('out/ground-train.jsonl').read_text('utf-8').splitlines()]
    out={}
    for variant in ['strict','both','sufficient','intro','short','recovery','strong','tight','calibrated','semantic']:
        predictions=[]
        for i,(r,f) in enumerate(zip(rows,folds)):
            assert r['pair_id']==sem[i][0]
            signals=[m[k][i] for m in model for k in (f,(f-1)%5)]
            old,more=[[h[j][i] for j in 'tc'] for h in archived]
            predictions.append(decide(r['model_output'],r['document_text'],old,more,signals,sem[i][1],variant))
        out[variant]=summarize(rows,predictions,folds)
        print(variant,short(out[variant]['total']),flush=True)
    dump('ensemble.json',out)


if __name__=='__main__':
    main()
