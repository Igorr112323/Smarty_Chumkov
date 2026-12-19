"""Fitted decision policies. Outer T rows are not evaluated in this script."""
import json,sys
from pathlib import Path
import numpy as np
from spanver.v7_inputs import nested_graph
from spanver.recovery import alternatives
from tools.island_study import inputs,train,local_prob,examples,scores
from tools.decision_trace import caches
from tools.claim_study import check
from tools.extent_full5 import counts,metrics

def tune(rows,indices,proposals,cap=.30,neg=.36):
    # Scores only add intervals. Choose the lowest cutoff with both C bounds.
    empty=np.asarray([counts(rows[i],[]) for i in indices],dtype=int)
    cur=empty.copy()
    total=cur.sum(axis=0)
    eligible=[(v,n,s) for n,lst in enumerate(proposals) for s,v in lst if v>=.12]
    active=[[] for _ in indices]
    prev=1.000001
    for v,n,s in sorted(eligible,key=lambda z:-z[0]):
        active[n].append(s)
        updated=np.asarray(counts(rows[indices[n]],active[n]))
        total+=updated-cur[n]
        cur[n]=updated
        if total[4]>cap*(total[4]+total[6]) or total[8]>neg*(total[8]+total[10]):
            return float(np.nextafter(float(v),np.inf))
        prev=v
    return .12

def choose(proposals,cut):
    return [s for s,v in proposals if v>=cut]

def views(k,tag):
    return json.loads(Path(f'out/dec-{k}-{tag}.json').read_text('utf8'))

def prepare(semantic=False):
    rows=examples()
    bundle=inputs(rows,semantic)
    tables=caches(rows)
    sem=scores(rows[:551],'train')+scores(rows[551:],'val') if semantic else [None]*len(rows)
    return rows,bundle,tables,sem

def local_probabilities(bundle,indices,models):
    x,y,B,O=bundle
    local={}
    for i in indices:
        ids=np.flatnonzero(O==i)
        vals=local_prob(models,x[ids])[-1] if len(ids) else []
        local[i]=[(B[j],float(v)) for j,v in zip(ids,vals)]
    return local

def summarize(log):
    result={}
    for mode in log[0]:
        ms=[record[mode]['result'] for record in log]
        result[mode]=[round(float(np.mean([m[level][kind] for m in ms])),5)
                      for level,kind in [('span','F1'),('token','FPR'),('token','F1'),('answer','F1'),('answer','FPR')]]
        result[mode]+=[sum(m['span'][key] for m in ms) for key in ('TP','FP','FN')]
    return result

def main(semantic):
    rows,bundle,tables,sem=prepare(semantic)
    modes=['old','bypass','max','single','independent','context','unfiltered','mixed']
    if semantic:
        modes+=['selective','elastic','ground','evidence']
    log=[]
    for chain in nested_graph(rows[:551])['chains']:
        k=chain['outer_fold']
        models,_=train(bundle,rows,chain)
        cv,v=views(k,'c'),views(k,'v')
        ids=[d['i'] for d in cv+v]
        locals_=local_probabilities(bundle,ids,models)
        report={}
        for mode in modes:
            pred=[alternatives(rows[i]['model_output'],tables[i],d,sem[i],locals_[i],mode) for i,d in zip(ids,cv+v)]
            for cap in (.26,.31):
                cut=tune(rows,ids[:len(cv)],pred[:len(cv)],cap=cap)
                result=check(rows[551:],[choose(pr,cut) for pr in pred[len(cv):]])
                report[mode+'-'+str(cap)]=dict(cut=cut,result=result)
        log.append(report)
    summary=summarize(log)
    print(sorted(summary.items(),key=lambda z:-z[1][0])[:4])
    Path('out/recovery-'+str(int(semantic))+'.json').write_text(json.dumps(dict(summary=summary,log=log),indent=1)+'\n','utf8')
if __name__=='__main__':
    main('--semantic' in sys.argv)
