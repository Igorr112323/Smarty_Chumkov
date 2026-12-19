"""Cache per-pair features, labels and bounded per-source samples for training."""
import numpy as np
import json,hashlib
from collections import Counter,defaultdict
from tools.prec_inputs import lines,OUT,norm,digest
from tools.window_data import data
from spanver.prec_context import inputs
from spanver.claim_policy import overlap

def sample(tag,used):
    source=list(lines(OUT/('mass-train.jsonl' if tag=='old19' else f'prec-{tag}.jsonl.gz')))
    groups=Counter()
    selected=[]
    per_doc=Counter()
    cap={'rag':(2450,2450),'rbr':(2250,1500)}.get(tag,(99999,99999))
    order=sorted(source,key=lambda r:(not bool(r['spans']),digest(r['pair_id'])))
    for r in order:
        yes=bool(r['spans'])
        if groups[yes]>=cap[yes]:
            continue
        doc=digest(norm(r['document_text']))
        v=digest(norm(r['model_output']))
        if v in used or per_doc[doc]>=4:
            continue
        groups[yes]+=1
        used.add(v)
        per_doc[doc]+=1
        selected.append(r)
    return selected

def build(tag,rows):
    xx=[]; yy=[]; oo=[]; coords=[]
    skipped=0
    counts=Counter()
    for i,r in enumerate(rows):
        a,d=r['model_output'],r['document_text']
        table=inputs(a,d)
        target=[(s['start'],s['end']) for s in r['spans']]
        hit=[max((overlap(c,t) for t in target),default=0) for c,_ in table]
        # Never turn positive auxiliary examples with no usable candidate into negatives.
        if tag!='main' and (not table or (target and max(hit)<.5)):
            skipped+=1
            continue
        counts['positive' if target else 'clean']+=1
        if tag!='main' and len(table)>22:
            # Keep positives, the whole interval and a reproducible sample of negatives.
            keep={j for j,b in enumerate(hit) if b>=.5}
            keep.update(j for j,(lr,_) in enumerate(table) if lr==(0,len(a)-1))
            rest=[j for j in range(len(table)) if j not in keep]
            more=np.random.default_rng(i+103).permutation(rest)[:max(0,22-len(keep))]
            keep.update(more.tolist())
        else:
            keep=range(len(table))
        vec=[j for j in sorted(keep)]
        for j in vec:
            coords.append(table[j][0])
            xx.append(np.asarray(table[j][1],dtype=np.float32))
            yy.append(hit[j])
            oo.append(i)
        if i and i%1000==0:
            print(tag,i,flush=True)
    np.savez_compressed(OUT/f'prec-{tag}.npz',x=np.asarray(xx),y=np.asarray(yy),idx=np.asarray(oo),
            coords=np.asarray(coords),ids=np.asarray([r['pair_id'] for r in rows]))
    entry=dict(source_pairs=len(rows),skipped=skipped,used=counts,grid=len(xx),positive=int(np.sum(np.asarray(yy)>=.5)))
    print(tag,entry,flush=True)
    return entry

def main():
    rows=data()
    used={digest(norm(x['model_output'])) for x in rows}
    stats={}
    stats['main']=build('main',rows)
    for tag in ('old19','rag','rbr','tydi','own'):
        stats[tag]=build(tag,sample(tag,used))
        (OUT/'prec-matrix.json').write_text(json.dumps(stats,indent=1)+'\n','utf8')
if __name__=='__main__':
    main()
