"""Rebuild XO models in a new subdirectory. No search, tuning or replacement of recorded weights."""
from pathlib import Path
import sys,os,re,hashlib
D=Path(__file__).resolve().parent
W=D.parent
assert __debug__ and D==Path('F:/Smarty_Chumkov_work/work/w64/xo')
sys.path[:0]=[str(D),str(W)]
from audit_xo import verify
from fit_xo import (environment,source_train,fit,rt,role,data_keys,read,write_json,lock,
                   digest,jbytes,sha,now,MENU,scores_block,summary,np)

def valid_path(tag):
    if not re.fullmatch(r'[a-zA-Z0-9_][a-zA-Z0-9_-]{0,39}',tag):raise ValueError('Unexpected run name')
    location=D/'replays'/tag
    assert location.resolve()==location and D==location.parent.parent
    location.mkdir(parents=True,exist_ok=False)
    return location

def replay_models(folder,mode):
    locked,results,logs,full,done=verify()
    assert environment()['git']==read(D/'start.json')['definition']['git']
    assert digest(MENU)==digest(read(D/'menu.json')['menu'])
    g,_,_,splits,groups,receipt=source_train()
    assert receipt['schemes']==logs['splits']
    weights={i:1./len(group) for group in groups for i in group}
    ids={i:j for j,group in enumerate(groups) for i in group}
    keys=[data_keys(r) for r in g]
    prep=[rt.prep64(r['document_text'],r['model_output']) for r in g]
    assert all(len(entry[0])==1 for entry in prep)
    hashes={};matrices={};coords={}
    def checked(tag,rows,part,reference):
        m,r=fit(rows,g,part,weights,prep,ids,keys)
        again,r2=fit(rows,g,part,weights,prep,ids,keys)
        assert jbytes([m,r])==jbytes([again,r2])
        assert digest(rows)==reference['fit_rows']
        assert digest(r)==digest(reference['details'])
        file='models/'+tag+'.json'
        h=write_json(folder/file,m)
        assert h==sha(D/file)==reference['sha256']
        hashes[tag]=h
        print('Rebuilt XO',tag,h,now(),flush=True)
        return m
    if mode=='all':
        witness=read(D/'local/coords.json')
        for scheme,part in splits.items():
            curves=[]
            target={side:{j:[None]*len(g) for j in witness[scheme+'.'+side]} for side in ('C','T')}
            for k in range(5):
                tag=scheme+str(k)
                tr,cal,test=role(part,k)
                log=logs['folds'][tag]
                model=checked(tag,tr,part,log)
                projections={i:summary(model,prep[i],g[i]['model_output']) for i in cal+test}
                assert digest(projections)==log['projection']
                curves.append(scores_block(g,projections,cal))
                for side,ix in [('C',cal),('T',test)]:
                    for j,dest in target[side].items():
                        index=locked['nested'][j[-1]][scheme][k] if j.startswith('nested_') else int(j)
                        for i in ix:
                            assert dest[i] is None
                            p,op=projections[i]
                            dest[i]=rt.decide64(p,op,MENU[index])
            block=np.asarray(curves).astype('<i4',copy=False).tobytes('C')
            matrices[scheme]=hashlib.sha256(block).hexdigest()
            assert matrices[scheme]==locked['grid'][scheme]==sha(D/'local'/('C_'+scheme+'.i4'))
            for side,preds in target.items():
                label=scheme+'.'+side
                assert digest(preds)==digest(witness[label])
                assert all(digest(p)==results['metrics'][label][j]['coords'] for j,p in preds.items())
                coords[label]=digest(preds)
    m=checked('full',list(range(len(g))),splits['v7'],full['complete_train'])
    for j in locked['frozen']:
        key='XO-'+str(j);file='models/'+key+'.json'
        h=write_json(folder/file,rt.active_model(m,MENU[j]))
        assert h==full['models'][key]==sha(D/file)
        hashes[key]=h
    assert set(full['models'])=={'XO-'+str(j) for j in locked['frozen']}
    lock(folder/'verified.json',dict(utc=now(),mode=mode,program=sha(Path(__file__)),
        start=sha(D/'start.json'),complete=sha(D/'complete.json'),hashes=hashes,
        grid=matrices,coordinates=coords,verified=True,refits_per_model=2))
    print('Replay verified',len(hashes),sha(folder/'verified.json'),now(),flush=True)

if __name__=='__main__':
    if len(sys.argv)!=3 or sys.argv[1] not in ('all','full'):
        raise ValueError('usage: replay_xm.py all|full NEW_NAME')
    root=valid_path(sys.argv[2])
    replay_models(root,sys.argv[1])
