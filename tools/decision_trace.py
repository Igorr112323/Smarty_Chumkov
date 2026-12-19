"""Exact reproduction of locked OOF decisions. Diagnostics only, never a fit input."""
import json
from collections import Counter,defaultdict
from pathlib import Path
import numpy as np
from spanver import multispan,precision
from spanver.claim_decision import vote,blend,decide
from spanver.aligned_facts import align_facts
from tools.claim_evaluate import models_for,folds,data,counts,p4_iou
from tools.dev_local import learner
from tools.extent_full5 import metrics

def caches(rows):
    with Path('out/decision-cache.jsonl').open(encoding='utf8') as f:
        tables=[]
        for r,line in zip(rows[:701],f,strict=True):
            pid,t=json.loads(line)
            assert pid==r['pair_id']
            tables.append(t)
        return tables

def coords(s):
    return s['start'],s['end']

def assign(pred,gold):
    matched={}
    for j,s in enumerate(pred):
        best=max(((p4_iou(coords(s),coords(g)),-i) for i,g in enumerate(gold)
                  if i not in matched),default=(0,0))
        if best[0]>=.5:
            matched[-best[1]]=j
    return matched

def summarize(x):
    return {k:[round(float(s),5) for s in np.quantile(v,[.25,.5,.75])] for k,v in x.items() if v}

def main():
    rows=data()
    cache=caches(rows)
    ref=json.loads(Path('out/claim-outer.json').read_text('utf8'))
    X=np.load('out/extent-design.npy',allow_pickle=False)
    Y=np.load('out/extent-target.npy',allow_pickle=False)
    policy=multispan.lexical_config()['policy']
    stats=defaultdict(Counter)
    dist=defaultdict(lambda:defaultdict(list))
    details=[]
    for k,a,c,t,aux in folds(rows):
        rule=ref['folds'][k]
        cut=rule['cut']
        states=models_for(k,a,aux,rows,'mean')
        probs=learner().fit(X[a],Y[a]).predict_proba(X[t])
        total=np.zeros(11,dtype=int)
        for i,p in zip(t,probs,strict=True):
            r=rows[i]
            ans=r['model_output']
            direct=align_facts(ans,r['document_text'])
            g=r['spans']
            raw=cache[i]
            gates,votes=vote(ans,r['document_text'],raw,states)
            pool=[dict(z,risk=sum(v)/len(v)) for z,v in zip(raw['rows'],zip(*votes))]
            table=blend(ans,raw,gates,votes)
            filtered=table['rows']
            allowed=[z for z in filtered if multispan.evidence_allowed(z,policy)]
            elig=[z for z in allowed if z['risk']>=policy['thresholds'][z['precision_type']]+policy['margin']]
            ordered=sorted(elig,key=lambda z:(z['risk']*(z['end']-z['start']+1)**policy['primary_length_power'],z['risk'],-z['start'],-z['end']),reverse=True)
            base=multispan.decode(table,policy)
            before,q=decide(ans,table,p,'balanced')
            final=direct if direct is not None else before if q>=cut else []
            total+=counts(r,final)
            for name,current in [('01_raw',pool),('02_filter',filtered),('03_support',allowed),('04_eligible',elig),
                                 ('05_rank',base),('06_widen',before),('07_final',final)]:
                stats['matched'][name]+=len(assign(current,g))
                stats['attempted'][name]+=len(current)
            fm=assign(final,g)
            for j,s in enumerate(final):
                if j not in fm.values():
                    stats['FP']['boundary' if g else 'clean']+=1
                    dist['FP']['score'].append(q)
                    dist['FP']['excess'].append(q-cut)
            for j,z in enumerate(g):
                def ok(s):
                    return p4_iou(coords(s),coords(z))>=.5
                hit=[s for s in pool if ok(s)]
                rank=next((n for n,v in enumerate(ordered,1) if ok(v)),None)
                cause=('accepted' if j in fm else 'alignment' if direct is not None else
                       'no_raw' if not hit else 'filtered' if not any(map(ok,filtered)) else
                       'support' if not any(map(ok,allowed)) else 'risk' if not rank else
                       'pair_gate' if table['gate_probability']<policy['gate'] else
                       'final_cut' if j in assign(before,g) else 'widened' if j in assign(base,g) else
                       'collision' if any(map(ok,before)) else 'rank')
                tag='TP' if j in fm else 'FN'
                width='wide' if 2*(z['end']-z['start']+1)>=len(ans) else 'local'
                stats['stage'][cause]+=1
                stats[width][cause]+=1
                stats['types_'+tag][z.get('type_src',z['type'])]+=1
                stats['rank_'+tag][str(rank) if rank and rank<=3 else '4+' if rank else 'none']+=1
                if tag=='FN':
                    stats['competitive']['other_emitted' if final else 'empty']+=1
                    stats['competitive']['other_proposed' if before else 'nothing_proposed']+=1
                    stats['recall_at_rank'][str(rank) if rank else 'none']+=1
                mx=max((s['risk'] for s in hit),default=0)
                alternative=max((s['risk'] for s in pool if not ok(s)),default=0)
                for group in set([tag,cause]):
                    d=dist[group]
                    for key,value in [('max_hit',mx),('competitor',alternative),('gap',mx-alternative),
                                     ('extent',1-p[0]),('score',q),('excess',q-cut),('width',(z['end']+1-z['start'])/len(ans))]:
                        d[key].append(value)
                details.append([k,i,j,cause,rank,round(mx,6),round(alternative,6),round(1-float(p[0]),6),round(q,6),cut])
        if total.tolist()!=rule['counts']:
            raise RuntimeError((k,total.tolist(),rule['counts']))
        print('reproduced',k,total[:3],flush=True)
    report=dict(counts=stats,quartiles={k:summarize(v) for k,v in dist.items()},
                fields='fold, TRAIN index, gold index, stage, eligible rank, best correct risk, best other risk, non-clean probability, decision score, threshold',
                audit_only=details)
    print(dict(stats['stage']),flush=True)
    Path('out/decision-trace.json').write_text(json.dumps(report,indent=2)+'\n','utf8')
if __name__=='__main__':
    main()
