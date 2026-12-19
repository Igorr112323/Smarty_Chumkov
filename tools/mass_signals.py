"""Frozen A-only experts from the original three experiments. No T outcomes used here."""
from tools.expert_study import (prepare,views,local_probabilities,train,overall_inputs,
                                fit_whole,whole_prob,nested_graph)
from tools.mass_source import BASE
import json,gzip

def main():
    rows,bundle,tables,sem=prepare(True)
    X,y=overall_inputs(sem)
    for chain in nested_graph(rows[:551])['chains']:
        k=chain['outer_fold']
        a=[i for i,r in enumerate(rows[:551]) if r['pair_id'] in set(chain['A_fit_ids'])]
        models,_=train(bundle,rows,chain)
        heads=fit_whole(X,y,a)
        for tag in ('c','v','t'):
            ids=[d['i'] for d in views(k,tag)]
            assert set(a).isdisjoint(ids)
            loc=local_probabilities(bundle,ids,models)
            z=whole_prob(heads,X[ids])
            info=[[i,sem[i],v.tolist(),loc[i]] for i,v in zip(ids,z,strict=True)]
            buf=json.dumps(info,separators=(',',':')).encode()
            (BASE/f'mass-signals-{k}-{tag}.gz').write_bytes(gzip.compress(buf,mtime=0))
        print(k,len(a),flush=True)
if __name__=='__main__':
    main()
