"""Compare tagger decoders on external validation. No T predictions or labels."""
from pathlib import Path
import json
import numpy as np
from spanver.protocol_candidates import candidate_spans
from spanver.compact_claims import span
from tools.claim_study import examples,check
from tools.recovery_study import views,tune,choose,summarize
from spanver.v7_inputs import nested_graph

def proposals(a,d,p,parts,mode):
    if d['direct'] is not None:
        return [(s,1.) for s in d['direct']]
    if not parts:
        return []
    u=np.asarray(parts)
    left,right,word,local=u.T
    n=len(a)
    wide=.5*p[2]+.5*word.mean()
    whole=(0,n-1)
    if mode=='prior':
        wide=.5*wide+.25*d['p'][2]+.25*d['q']
    options=[]
    for l,r,_ in candidate_spans(a):
        if (l,r)==whole or r-l+1>.70*n:
            continue
        mask=(left<=r)&(right>=l)
        if not mask.any() or mask.all():
            continue
        peak=local[mask].mean()
        gap=peak-local[~mask].mean()
        focus=word[mask].mean()-word[~mask].mean()
        score=.24*p[1]+.39*peak+.20*gap+.17*focus
        if mode=='prior':
            score=.7*score+.3*d['p'][1]
        options.append((float(score),l,r))
    best,l,r=max(options,default=(0.,0,0))
    if mode=='correct':
        if best>.26 and best>wide:
            return [(span(l,r,best),.56*best+.44*max(d['q'],best))]
        return [(s,.8*d['q']+.2*float(wide)) for s in d['base']]
    if mode=='mask':
        # Shortest interval with the largest accumulated evidence above the answer mean.
        running=maximum=0.
        first=0
        for j,w in enumerate(local):
            running+=w-max(local.mean(),.16)
            if running>maximum:
                maximum=running
                l,r=int(left[first]),int(right[j])
            if running<0.:
                running=0.
                first=j+1
    if best>wide:
        return [(span(l,r,best),best)]
    return [(span(*whole,float(wide)),float(wide))]

def main():
    rows=examples()
    log=[]
    for chain in nested_graph(rows[:551])['chains']:
        k=chain['outer_fold']
        c,v=views(k,'c'),views(k,'v')
        ids=[d['i'] for d in c+v]
        data=json.loads(Path(f'out/tagger-{k}.json').read_text('utf8'))
        rec={}
        for epoch,items in data.items():
            assert [i for i,p,parts in items]==ids
            for mode in ('token','prior','mask','correct'):
                pr=[proposals(rows[i]['model_output'],d,p,parts,mode)
                    for d,(i,p,parts) in zip(c+v,items,strict=True)]
                cut=tune(rows,ids[:len(c)],pr[:len(c)],.30)
                metric=check(rows[551:],[choose(s,cut) for s in pr[len(c):]])
                rec[mode+'-'+epoch]=dict(cut=cut,result=metric)
        log.append(rec)
    s=summarize(log)
    print(s)
    Path('out/decision-tagger.json').write_text(json.dumps(dict(log=log,summary=s),indent=1)+'\n','utf8')
if __name__=='__main__':
    main()
