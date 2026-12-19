"""Prepare five independent A-only D1 fits. No outer or calibration predictions here."""
from pathlib import Path
import json
from tools.extent_full5 import fit_d1
from tools.window_data import data, isolation
from spanver.v7_inputs import nested_graph

def folds(rows):
    keys = isolation(rows)
    val = set().union(*keys[551:701])
    for chain in nested_graph(rows[:551])['chains']:
        def group(field):
            members = set(chain[field])
            return [i for i,r in enumerate(rows[:551]) if r['pair_id'] in members]
        a,c,t = map(group,('A_fit_ids','C_calibration_ids','outer_target_ids'))
        assert len(set(a+c+t))==len(a+c+t)==551
        forbidden = val.union(*(keys[i] for i in c+t))
        assert not any(keys[i]&forbidden for i in a)
        aux = [i for i in range(701,len(rows)) if not keys[i]&forbidden]
        yield chain['outer_fold'],a,c,t,aux

def main():
    rows = data()
    config = json.loads(Path('spanver/ranker_weights.json').read_text('utf8'))
    cache = {}
    totals = []
    for fold,a,c,t,aux in folds(rows):
        print('fit',fold,len(a),len(aux),flush=True)
        state,n = fit_d1([rows[i] for i in a+aux],config,cache)
        target = Path('out/claim-d1-'+str(fold)+'.json')
        record = dict(fold=fold,training=[rows[i]['pair_id'] for i in a+aux],
                      provenance=dict(human=len(a),aux=len(aux),derived=n,C=len(c),T=len(t)),state=state)
        target.write_text(json.dumps(record,separators=(',',':')),'utf8')
        totals.append(record['provenance'])
        print('saved',fold,n,flush=True)
    Path('out/claim-fit.json').write_text(json.dumps(totals,indent=2)+'\n','utf8')
if __name__=='__main__':
    main()
