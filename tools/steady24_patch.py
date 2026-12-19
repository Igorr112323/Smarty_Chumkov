"""Evaluate boundary operations against unchanged parent decisions on development only."""
from tools.steady24_select import development,Search,validate,cache,store,dump,OUT,show,compare,read,summarize
from tools.steady24_blend import GROUPS
from spanver.steady24_patch import features,emit
from collections import defaultdict
import numpy as np
def optimize(search,seq,parent,method):
    n=search.n
    raw=np.asarray([search.cost(j,x['start']) for j,x in enumerate(seq)])
    total=np.stack((raw[:n].sum(0),raw[n:].sum(0)))
    streams=defaultdict(list)
    for j,z in enumerate(seq):
        for op,value in z['changes'].items():
            diff=np.asarray(search.cost(j,value['target']))-raw[j]
            for signal,rating in value['scores'].items():
                streams[op,signal].append((float(rating),j,diff))
    for (op,signal),records in streams.items():
        records.sort(key=lambda x:-x[0])
        step=total.copy()
        for j,(cut,ix,delta) in enumerate(records):
            step[ix//n]+=delta
            if j+1<len(records) and records[j+1][0]==cut:continue
            search.count+=1
            a,b=map(summarize,step)
            cfg=dict(method=method,source=parent['source'],parent=parent,action=op,score=signal,cut=cut)
            search.proposal(['winner','action-'+op,'score-'+signal],cfg,a,b)
def main():
    m,inputs=development();search=Search(m,inputs)
    parent=read(OUT/'24-blend.json')['plans']['winner']['cfg']
    source=parent['source'];base=cache('24-blend-'+source)
    group=[cache('24-val-'+n) for n in GROUPS[source]];seq=[]
    for j,(k,i,u,z) in enumerate(inputs):
        item=m.rows[i]
        seq.append(features(item['model_output'],item['document_text'],base[j],[v[j] for v in group],parent))
    optimize(search,seq,parent,'patch')
    validate(m,inputs,{source:seq},emit,search.plans)
    dump(OUT/'24-patch.json',dict(trials=search.count,plans=search.plans))
    for name,z in search.plans.items():
        if name=='winner' or name.startswith('action-'):show(name,z)
if __name__=='__main__':main()
