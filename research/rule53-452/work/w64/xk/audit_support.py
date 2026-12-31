"""Check edited training-document identities against only the corresponding training-core C and T."""
import sys,os,collections,re
from pathlib import Path
D=Path(__file__).resolve().parent
W=Path(os.environ['WORK64'])
sys.path[:0]=[str(D),str(W)]
from flow64 import *
from fit_xk import _prep,_label,_synthesis,_features,rt,git_info
OUT=D/'support'
def representations(d):
    raw=' '.join(rt._XHEAD.sub('\n',d).casefold().replace('ё','е').split())
    terms=tuple(re.findall(r'[^\W_]+',raw,re.U))
    return (d,raw,terms)
def main():
    reg=read(OUT/'registration.json')
    assert sha(OUT/'plan.md')==reg['plan'] and reg['base']==sha(W/'plan.md')
    assert sha(W/'registration.json')==reg['registration'] and reg['loader']==sha(W/'data64.py')
    assert sha(D/'plan.md')==read(D/'registration.json')['plan']
    first=read(D/'start.json')
    assert git_info()==first['definition']['git']
    if D==W/'xk':
        for name,h in first['inputs'].items():assert sha(W/name)==h
    lock(OUT/'start.json',dict(utc=now(),plan=reg['plan'],registration=sha(OUT/'registration.json'),
          code=sha(Path(__file__)),complete=sha(D/'complete.json'),training=sha(D/'training.json')))
    g,none,_,splits,groups,proof=source_train()
    assert not none and len(g)==551 and len(groups)==533 and all(r['split']=='train' for r in g)
    initial=digest(g)
    real=[representations(r['document_text']) for r in g]
    base=[_prep(r['document_text'],r['model_output']) for r in g]
    training=read(D/'training.json')['folds']
    total=collections.Counter();collisions=collections.Counter();folds={}
    transform=('raw','clean','words')
    for s,f in splits.items():
        for k in range(5):
            a,c,t=role(f,k);tag=s+str(k)
            allowed=set(a);blocked=set(c+t)
            assert len(allowed&blocked)==0 and len(allowed|blocked)==len(g)
            expected=training[tag]
            assert expected['indices']==digest(a)
            model=D/'models'/(tag+'.json')
            assert sha(model)==expected['sha256']
            theta=read(model)['theta']
            assert digest(theta)==expected['theta']
            compare={'C':[set(real[i][j] for i in c) for j in range(3)],'T':[set(real[i][j] for i in t) for j in range(3)]}
            checks=collections.Counter();hits=collections.Counter();types=collections.Counter();events=[]
            def examine(kind,examples):
                for name,sets in compare.items():
                    for j,key in enumerate(transform):
                        study=kind+'_'+name+'_'+key
                        checks[study]+=1
                        hits[study]+=int(examples[j] in sets[j])
            for i in a:
                assert i in allowed and i not in blocked
                examine('original',real[i])
                pair=base[i];ob=pair[0]
                top,fraction=_label(g[i],ob)
                d=g[i]['document_text'];answer=g[i]['model_output']
                original=_features(pair,theta)
                for edit,j,doc,out in _synthesis(d,answer,ob,top,fraction):
                    variant=_prep(doc,out)
                    if variant[0][1]!=ob[1]:continue
                    if _features(variant,theta)==original:continue
                    events.append([i,edit,j,digest([doc,out])])
                    types[edit]+=1
                    examine('modified',representations(doc))
            assert digest(events)==expected['events'] and dict(types)==expected['counts']
            assert len({p[0] for p in events})==expected['parents']
            assert all(0<=hits[key]<=n for key,n in checks.items())
            total.update(checks);collisions.update(hits)
            folds[tag]=dict(checked=dict(checks),hits=dict(hits),events=digest(events),edited=len(events),parents=expected['parents'])
            print('XK isolation',tag,len(a),len(events),'coincidence count across all comparisons',sum(hits.values()),now(),flush=True)
    assert digest(g)==initial
    lock(OUT/'receipt.json',dict(utc=now(),start=sha(OUT/'start.json'),loaded='train only',pairs=551,
           groups=533,folds=folds,checked=dict(total),hits=dict(collisions),all_unique_across_roles=not any(collisions.values()),
           scope='Exact, cleaned and word-normalized whole document identities only within each fold of the open training core.'))
    print('XK detailed comparisons',dict(total),dict(collisions),sha(OUT/'receipt.json'),flush=True)
if __name__=='__main__':main()
