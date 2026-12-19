"""Nonlinear contrastive utility for weak positives, learned from inner-A predictions."""
from pathlib import Path
import json,sys,time
import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier
from tools.cause_features import data,prepare_all,source,nested_graph
from tools.cause_dev import load_views,threshold,score,predict,evaluate,combine
from tools.recovery_study import choose,tune
from spanver.cause_gain import attributes,predict_gain,choose_gain,coords,overlap
from tools.export_extent import pack

def train(rows,groups):
    X,y,w,h=[],[],[],[]
    for i,g in groups.items():
        targets=rows[i]['spans']
        items=g['items']
        vectors=attributes(g)
        base={coords(p) for p in g['base']}
        accepted={j for z in items if z['stage']=='eligible' for j,s in enumerate(targets)
                  if overlap(z['lr'],coords(s))>=.5}
        for z,x in zip(items,vectors):
            lr=tuple(z['lr'])
            matches={j for j,s in enumerate(targets) if overlap(lr,coords(s))>=.5}
            hard=bool(matches-accepted) and z['stage']=='weak'
            false=not matches and lr in base
            X.append(x)
            y.append(int(bool(matches)))
            w.append(1./max(1.,len(items)/15.)**.5)
            h.append(2.4 if hard or false else 1.)
    heads=[]
    for leaves,weights in [(7,w),(12,h)]:
        model=HistGradientBoostingClassifier(max_iter=64,learning_rate=.075,l2_regularization=3.,
            max_leaf_nodes=leaves,min_samples_leaf=14,random_state=117812,early_stopping=False)
        model.fit(np.asarray(X),y,sample_weight=np.asarray(weights))
        head=pack(model)
        # Preserve binary log odds in the portable tree representation.
        heads.append(dict(base=head['base'],rounds=head['rounds']))
    return heads

def main():
    raw=data()
    rows=raw[0]
    if '--full' in sys.argv:
        groups={i:g for k in range(5) for i,g in load_views(k,'c').items()}
        assert set(groups)==set(range(551))
        result=train(rows,groups)
        Path('tools/cause_gain_release.json').write_text(json.dumps(result,separators=(',',':'))+'\n','utf8')
        return
    log={}
    for chain in nested_graph(rows[:551])['chains']:
        k=chain['outer_fold']
        f=Path(f'out/cause-heads-{k}.json')
        if '--wait' in sys.argv:
            while not f.exists():
                time.sleep(5)
        h=json.loads(f.read_text('utf8'))
        a=prepare_all(raw,source(k))
        assert {rows[i]['pair_id'] for i in a}==set(chain['A_fit_ids'])
        heads=train(rows,a)
        Path(f'out/cause-gain-{k}.json').write_text(json.dumps(heads,separators=(',',':'))+'\n','utf8')
        cal=load_views(k,'c')
        val=load_views(k,'v')
        for g in list(cal.values())+list(val.values()):
            score(g,h)
            predict_gain(g,heads)
        before=predict(val,threshold(cal,rows),{})
        for name in ('boost','conserve','union','target','multispan','protect'):
            cs=[choose_gain(g,name) for g in cal.values()]
            vs={i:choose_gain(g,name) for i,g in val.items()}
            for floor in (.12,.25):
                cut=max(floor,tune(rows,list(cal),cs,.29,.35))
                pred={i:choose(p,cut) for i,p in vs.items()}
                out=evaluate(rows,val,pred,before)
                out.update(cut=cut)
                log.setdefault(name+'-'+str(floor),[]).append(out)
        print('processed',k,flush=True)
    results={name:combine(values) for name,values in log.items()}
    print([(k,round(v['mean'],5),v['raw'][:3]) for k,v in results.items()])
    Path('out/cause-gain.json').write_text(json.dumps(dict(results=results,by_model=log),indent=1)+'\n','utf8')
if __name__=='__main__':
    main()
