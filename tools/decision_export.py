"""Release-only refit of the two heads. Never used for the 5-fold measurement."""
from pathlib import Path
import json
import numpy as np
from spanver.v7_inputs import partition
from spanver.compact_claims import probability
from spanver.island_rank import scored_vector,sigmoid
from tools.expert_study import prepare,train,overall_inputs,fit_whole,whole_prob
from tools.island_study import prob
from tools.export_extent import pack

def linear(model):
    sc,m=model
    return dict(mu=sc.mean_.tolist(),sd=sc.scale_.tolist(),w=m.coef_[0].tolist(),b=float(m.intercept_[0]))

def main():
    cfg=json.loads(Path('tools/decision_lock.json').read_text('utf8'))
    rows,bundle,tables,sem=prepare(True)
    X,y=overall_inputs(sem)
    ids,_,_=partition(rows[:551],3,'decision-full')
    seq=[dict(fit_gold_ids=[pid for pid,k in ids.items() if k!=j],
              predict_ids=[pid for pid,k in ids.items() if k==j]) for j in range(3)]
    chain=dict(A_fit_ids=sorted(ids),inner_OOF=seq)
    (_,hard,rank),diag=train(bundle,rows,chain)
    heads=fit_whole(X,y,np.arange(551))
    state=dict(schema='dual-1',mode=cfg['mode'],cut=float(np.median(cfg['cuts'])),
               hard=linear(hard),rank=linear(rank),any=linear(heads[0]),broad=linear(heads[1]),
               trees=pack(heads[2]))
    # Numerical round-trip against sklearn on external val, no labels.
    def p(x,key):
        return sigmoid(scored_vector(x,state[key]))
    out=[]
    for x in X[551:]:
        t=probability(x,state['trees'])
        out.append([.5*(p(x,'any')+1.-t[0]),.5*(p(x,'broad')+t[2])])
    np.testing.assert_allclose(out,whole_prob(heads,X[551:]),atol=1.e-10)
    x,_,B,O=bundle
    values=x[O>=551]
    for k,m,v in [('hard',hard,values),('rank',rank,values-values.mean(axis=0))]:
        np.testing.assert_allclose([p(row,k) for row in v],prob(m,v),atol=1.e-10)
    dst=Path('tools/decision_release.json')
    dst.write_text(json.dumps(state,allow_nan=False,separators=(',',':'))+'\n','utf8')
    print('export validated',dst.stat().st_size,len(out),len(values),diag)

if __name__=='__main__':
    main()
