"""Dual expert selection on val. All D1 scores are made by fold-specific A models."""
import json
import numpy as np
from pathlib import Path
from tools.recovery_study import prepare,views,tune,choose,summarize,local_probabilities,check
from tools.island_study import train,fit_model,prob
from tools.dev_local import learner
from spanver.v7_inputs import nested_graph
from spanver.expert_choice import dual,summary

def fit_whole(X,y,A):
    return (fit_model(X,(y>0).astype(int),A,c=.012),
            fit_model(X,(y==2).astype(int),A,c=.012), learner().fit(X[A],y[A]))

def whole_prob(models,X):
    act=prob(models[0],X)
    broad=prob(models[1],X)
    trees=models[2].predict_proba(X)
    return np.column_stack([.5*act+.5*(1.-trees[:,0]),.5*(broad+trees[:,2])])

def overall_inputs(sem):
    return np.column_stack([np.load('out/extent-design.npy',allow_pickle=False),
                            np.array([summary(t) for t in sem])]),np.load('out/extent-target.npy',allow_pickle=False)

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
        for name in ('repair','repair-soft','broad','wide','direct','plural','bridge','stable'):
            pred=[dual(rows[i]['model_output'],tables[i],d,sem[i],z,loc[i],name)
                  for i,d,z in zip(ids,c+v,values)]
            for cap in (.26,.31):
                cut=tune(rows,ids[:len(c)],pred[:len(c)],cap)
                stats=check(rows[551:],[choose(item,cut) for item in pred[len(c):]])
                summary_k[name+'-'+str(cap)]=dict(result=stats,cut=cut)
        log.append(summary_k)
    s=summarize(log)
    print(sorted(s.items(),key=lambda q:-q[1][0])[:5])
    Path('out/decision-expert.json').write_text(json.dumps(dict(log=log,summary=s),indent=1)+'\n','utf8')
if __name__=='__main__':
    main()
