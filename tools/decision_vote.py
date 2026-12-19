"""External validation only. Shared A fits and identical C splits."""
from tools.expert_study import (prepare,views,local_probabilities,train,overall_inputs,
                                fit_whole,whole_prob,nested_graph,tune,check,choose,summarize)
from spanver.decision_refine import proposals
import json
from pathlib import Path

def main():
    rows,bundle,tables,sem=prepare(True)
    X,y=overall_inputs(sem)
    log=[]
    for chain in nested_graph(rows[:551])['chains']:
        k=chain['outer_fold']
        a=[i for i,r in enumerate(rows[:551]) if r['pair_id'] in set(chain['A_fit_ids'])]
        models,_=train(bundle,rows,chain)
        c,v=views(k,'c'),views(k,'v')
        ids=[d['i'] for d in c+v]
        loc=local_probabilities(bundle,ids,models)
        heads=fit_whole(X,y,a)
        values=whole_prob(heads,X[ids])
        summary_k={}
        for name in ('repair','consensus','independent','sentence'):
            pred=[proposals(rows[i]['model_output'],tables[i],d,sem[i],z,loc[i],name)
                  for i,d,z in zip(ids,c+v,values)]
            for cap,floor in ((.31,.12),(.30,.25),(.30,.35),(.31,.4)):
                cut=max(floor,tune(rows,ids[:len(c)],pred[:len(c)],cap))
                stats=check(rows[551:],[choose(item,cut) for item in pred[len(c):]])
                summary_k[name+'-'+str(cap)+'-'+str(floor)]=dict(result=stats,cut=cut)
        log.append(summary_k)
    s=summarize(log)
    print(sorted(s.items(),key=lambda q:-q[1][0])[:5])
    Path('out/decision-vote.json').write_text(json.dumps(dict(log=log,summary=s),indent=1)+'\n','utf8')
if __name__=='__main__':
    main()
