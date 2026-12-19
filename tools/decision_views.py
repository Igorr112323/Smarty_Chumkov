"""Generate held-free predictions of each four-ranker fit for its C, val and T.
The T block is input-only. Never use T for model selection or fitting."""
import json
from pathlib import Path
import numpy as np
from tools.decision_trace import caches,models_for,folds,data,learner,vote,blend,decide
from spanver.aligned_facts import align_facts
from spanver import multispan

def main():
    rows=data()
    tables=caches(rows)
    x=np.load('out/extent-design.npy',allow_pickle=False)
    y=np.load('out/extent-target.npy',allow_pickle=False)
    for k,a,c,t,aux in folds(rows):
        states=models_for(k,a,aux,rows,'mean')
        model=learner().fit(x[a],y[a])
        for tag,ids in [('c',c),('v',list(range(551,701))),('t',t)]:
            dest=Path(f'out/dec-{k}-{tag}.json')
            probs=model.predict_proba(x[ids])
            results=[]
            for i,p in zip(ids,probs):
                tab=tables[i]
                s=rows[i]['model_output']
                d=rows[i]['document_text']
                gates,risks=vote(s,d,tab,states)
                mixed=blend(s,tab,gates,risks)
                base,q=decide(s,mixed,p,'balanced')
                direct=align_facts(s,d)
                results.append(dict(i=i,p=p.tolist(),g=gates,v=risks,base=base,q=q,direct=direct,
                                  allowed=[[u['start'],u['end']] for u in mixed['rows']]))
            dest.write_text(json.dumps(results,separators=(',',':')),'utf8')
            print(k,tag,len(ids),flush=True)

if __name__=='__main__':
    main()
