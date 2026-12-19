"""Identifiability audit, separate from selection. Real questions only in the diagnostic arm."""
from collections import Counter,defaultdict
from pathlib import Path
import json,re
import numpy as np
from tools.claim_study import examples
from tools.cause_fit import fit_head
from spanver.cause_rank import omission,bag,cover,FIELDS,claims,words,_HEADER
from spanver.cause_choose import prob
from spanver.v7_inputs import nested_graph

def label(r):
    return int(any(z.get('type_src') in ('Missing','Partial') for z in r['spans']))

def collisions(rows):
    grouped=defaultdict(list)
    for i,r in enumerate(rows):
        grouped[r['document_text'],r['model_output']].append(i)
    binary=0
    incompatible=0
    for ids in grouped.values():
        count=sum(label(rows[i]) for i in ids)
        binary+=min(count,len(ids)-count)
        labels=Counter(tuple(sorted((s['start'],s['end']) for s in rows[i]['spans']
                             if s.get('type_src') in ('Missing','Partial'))) for i in ids)
        incompatible+=len(ids)-max(labels.values())
    return dict(pairs=len(rows),unique=len(grouped),duplicates=len(rows)-len(grouped),
                forced_binary_errors=binary,forced_exact_sets=incompatible,
                has_question=sum(bool(r.get('query_text')) for r in rows),
                positives=sum(map(label,rows)))

def explicit(r):
    q=r.get('query_text') or ''
    a,d=r['model_output'],_HEADER.sub('',r['document_text'])
    Q,A,D=map(bag,(q,a,d))
    candidate=[bag(s) for _,_,s in claims(d)]
    anchor=max(candidate,key=lambda b:cover(Q,b),default=set())
    return [len(Q),len(words(q)),len(q),cover(Q,D),cover(Q,A),cover(A,Q),
            cover(Q,anchor),cover(anchor-Q,A),cover(A-Q,anchor),len(Q-A),len(A-Q),
            int(' и ' in q),int(' или ' in q),q.count('?'),
            *[int(q.lower().startswith(w)) for w in ('кто','что','где','как','почему','како','сколько','чем','когда')],
            *[int(bool(re.search(src,q,re.I)) and not re.search(dst,a,re.I)) for src,dst in FIELDS]]

def measure(y,p):
    tp,fp,fn,tn=[int(np.sum((y==j)&(p==u))) for j,u in ((1,1),(0,1),(1,0),(0,0))]
    return dict(TP=tp,FP=fp,FN=fn,TN=tn,F1=2*tp/max(1,2*tp+fp+fn),FPR=fp/max(1,fp+tn))

def main():
    rows=examples()
    x=np.array([omission(r['model_output'],r['document_text']) for r in rows])
    z=np.column_stack([x,np.array([explicit(r) for r in rows])])
    y=np.array(list(map(label,rows)))
    # The control features are not provided to the real verifier.
    records=defaultdict(list)
    for chain in nested_graph(rows[:551])['chains']:
        a=[i for i,r in enumerate(rows[:551]) if r['pair_id'] in set(chain['A_fit_ids'])]
        for name,u in [('implicit',x),('diagnostic_query',z)]:
            h=fit_head(u[a],y[a],c=.035)
            records[name].append(prob(u[551:],h))
    val={name:measure(y[551:],np.mean(s,axis=0)>=.20) for name,s in records.items()}
    for name,index in [('reference',0),('missing_field',9),('list',10),('question_marker',2),('dangling',24)]:
        val[name]=measure(y[551:],x[551:,index]>0)
    report=dict(train=collisions(rows[:551]),validation=collisions(rows[551:]),binary_val=val,
                control='common fixed .20, probability mean across A models. No spans. No deployment of query control.')
    Path('out/cause-missing.json').write_text(json.dumps(report,indent=1)+'\n','utf8')
    print(report)
if __name__=='__main__':
    main()
