"""Robustness to synthetic overrepresentation. Fit A-only alternatives before opening T."""
import json
from pathlib import Path
import numpy as np
from tools.window_data import data
from tools.claim_fit import folds
from tools import train_detector_ranker as tr

def train_pool(rows,indices,cache):
    x,y,w,groups = [],[],[],[]
    for i in indices:
        r = rows[i]
        if i not in cache:
            vec,label,weight,_,g = tr.train_rows([r])
            cache[i] = vec,label,weight,g[0][2]
        vec,label,weight,coords = cache[i]
        groups.append((r,len(x),coords))
        x.extend(vec)
        y.extend(label)
        w.extend(np.array(weight)*(1 if i<551 else .18))
    return np.asarray(x),np.asarray(y),np.asarray(w),groups

def train(rows,ix,cache,config):
    x,y,w,groups = train_pool(rows,ix,cache)
    states = []
    for leaves,l2,it in [(8,5.,75),(16,3.,95),(31,8.,125)]:
        params = dict(config['training']['parameters'],max_leaf_nodes=leaves,
                      l2_regularization=l2,max_iter=it)
        clf = tr.fit(x,y,w,params)
        pair,_ = tr.fit_pair(clf,x,groups)
        state = {k:config[k] for k in ('schema','features','config','pair_features')}
        states.append(dict(state,candidate=tr.export(clf),pair=pair))
    return states

if __name__=='__main__':
    rows = data()
    config = json.loads(Path('spanver/ranker_weights.json').read_text('utf8'))
    cache = {}
    for i,a,c,t,aux in folds(rows):
        print('alternative fits',i,len(a),len(aux),flush=True)
        states = train(rows,a+aux,cache,config)
        dest = Path('out/claim-bag-'+str(i)+'.json')
        dest.write_text(json.dumps(dict(training=[rows[j]['pair_id'] for j in a+aux],
                            states=states),separators=(',',':')),'utf8')
        print('saved',i,flush=True)
