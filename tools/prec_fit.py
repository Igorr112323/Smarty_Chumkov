"""Fit quality-weighted candidate heads on A + admitted external pools.
C and T get features only. No outer labels are required for predictions.
"""
import json,time,argparse,hashlib
import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier
from tools.prec_inputs import OUT
from tools.window_data import data
from tools.claim_fit import folds
from tools.train_detector_ranker import export
from pathlib import Path

EXTRA={'old19':.035,'rag':.14,'rbr':.045,'tydi':.055,'own':.035,'anah':.10}
CONFIG={'original':[],'rag':['rag'],'rbr':['rbr'],'tydi':['tydi'],'own':['own'],
        'all':['rag','rbr','tydi','own'],'anah':['anah'],'complete':['rag','rbr','tydi','own','anah']}
def features(tag):
    with np.load(OUT/f'prec-{tag}.npz',allow_pickle=False) as r:
        return {k:r[k] for k in r.files}

def pack(x,scale,include=None):
    idx=x['idx']
    y=x['y']
    n=np.bincount(idx)
    positives=np.bincount(idx,weights=(y>=.5),minlength=len(n))
    # Matching many overlapping windows should not multiply the importance of one answer.
    weight=np.where(y>=.5, 2.35*(.45+y)/np.maximum(1.,positives[idx]),
                    1./np.sqrt(np.maximum(1.,n[idx]-positives[idx])))
    keep=np.ones(len(y),dtype=bool) if include is None else np.isin(idx,include)
    return x['x'][keep],(y[keep]>=.5).astype(int),weight[keep]*scale

def fit(parts):
    X,y,w=(np.concatenate(t) for t in zip(*parts))
    m=HistGradientBoostingClassifier(learning_rate=.112,max_iter=42,max_leaf_nodes=10,
         max_bins=45,l2_regularization=4.,min_samples_leaf=23,random_state=218,early_stopping=False)
    return m.fit(X,y,sample_weight=w)

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--release',nargs='+')
    p.add_argument('--only',nargs='+')
    p.add_argument('--wait',action='store_true')
    args=p.parse_args()
    rows=data()
    main=features('main')
    assert list(main['ids'])==[r['pair_id'] for r in rows]
    plans=list(folds(rows))
    if args.release:
        plans=[('all',list(range(551)),[],[],list(range(701,len(rows))))]
    extra={}
    def pool(tag):
        if tag not in extra:
            while args.wait and not (OUT/'prec-matrix.json').exists():
                time.sleep(2)
            while args.wait and tag!='anah' and tag not in json.loads((OUT/'prec-matrix.json').read_text('utf8')):
                time.sleep(2)
            extra[tag]=pack(features(tag),EXTRA[tag])
        return extra[tag]
    common={}
    for k,a,c,t,aux in plans:
        assert not set(a+aux)&set(c+t+list(range(551,701)))
        common[k]=[pack(main,1.,a),pack(main,.07,aux),pool('old19')]
    for name in (args.release or args.only or CONFIG):
        for k,a,c,t,aux in plans:
            start=time.time()
            clf=fit(common[k]+[pool(tag) for tag in CONFIG[name]])
            if args.release:
                state=export(clf)
                state['n_features']=main['x'].shape[1]
                Path(f'tools/prec-{name}.json').write_text(json.dumps(state,separators=(',',':')),'utf8')
            else:
                idx=main['idx']
                sel=np.isin(idx,c+t+list(range(551,701)))
                out=np.full(len(idx),-1.)
                out[sel]=clf.predict_proba(main['x'][sel])[:,1]
                assert not np.any(out[np.isin(idx,a)]>=0)
                assert np.isfinite(out).all()
                np.savez_compressed(OUT/f'prec-prob-{k}-{name}.npz',score=out,fit=a,cal=c,outer=t,aux=aux)
            print(name,k,round(time.time()-start,2),flush=True)
if __name__=='__main__':
    main()
