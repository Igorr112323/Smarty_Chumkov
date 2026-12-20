"""Fixed before scoring train. Cross-half calibration on validation only."""
import argparse,time,itertools
from tools.worlds38 import groups
from tools.blend38 import tune
from tools.scoreboard38 import *
from tools.channels38 import Sweep
from spanver.statement38 import gates,parts,select,run,local
from spanver.fact38 import checksum

CUTS=np.arange(.30,.801,.0125).round(6)
MODES=['raw','assertion','agree','relative','specific','language','counter']

def variants():
    yield dict(group='whole',floor=.5,slack=.0)
    for kind in ('none','clear','several','thick','passages','any'):
        for location,slack in [(.40,.40),(.48,.30),(.54,.18),(.59,.22),(.65,.12),(.70,.16)]:
            for fallback in ('soft','default','cohesive','abstain'):
                if kind=='none'and (location!=.40 or fallback!='soft'):continue
                if kind=='any'and fallback=='default':continue
                yield dict(group=kind,floor=location,slack=slack,fallback=fallback)

def curves(world,sw,keys,alternatives,mode):
    rows,mat,channels,h=world
    g=gates(mat,channels)
    positive=np.stack([(g[k][None,:]>=CUTS[:,None])for k in keys]).astype('f8')
    idx=parts(mat,channels)
    y=local(channels[1],mode)
    delta=np.stack([sw.at(select(idx,y,opt))-sw.clean for opt in alternatives],axis=1)
    cube=[]
    for ids in sw.halves:
        updated=positive[:,:,ids]@delta[ids].reshape(len(ids),-1).astype('f8')
        updated=updated.reshape(len(keys),len(CUTS),len(alternatives),17)+sw.clean[ids].sum(0)
        cube.append(updated)
    return np.stack(cube).transpose(0,1,3,2,4).astype('i4')

def score(tag,extra,worlds,f,heads=None,modes=MODES,context=None):
    start=time.monotonic()
    records={}
    axes=list(variants())
    channels=list(gates(*worlds['val'][1:3]))
    studies={'base':{'val':1.},
          'broad':{'val':.46,'authored':.13,'challenge':.18,'contrast':.23},
          'evidence':{'val':.25,'authored':.22,'challenge':.21,'contrast':.32}}
    use=['val']+extra
    cache={k:Sweep(worlds[k][0],worlds[k][3])for k in use}
    weights={}
    for label,coefs in studies.items():
        total=sum(coefs.get(k,0.)for k in use)
        weights[label]={k:v/total for k,v in coefs.items()if k in use}
    checked=set()
    for mode in modes:
        all_curves={k:curves(worlds[k],cache[k],channels,axes,mode)for k in use}
        for label,w in weights.items():
            q,g,t,cuts,summary=tune({k:all_curves[k]for k in w},w,CUTS)
            policy=dict(mode=mode,shape=axes[t],gate=channels[g],threshold=cuts[2])
            records[label+'-'+mode]=dict(fitness=q,selection=summary,policy=policy,cuts=cuts)
        print(mode,round(time.monotonic()-start,1),flush=True)
    chosen={k:max([s for s in records if s.startswith(k+'-')],key=lambda s:records[s]['fitness'])for k in weights}
    lock=export(REPORT/(tag+'-selection.json'),dict(tag=tag,calibration=weights,selected=chosen,
       axes=axes,modes=modes,cuts=CUTS.tolist(),gates=channels,policies=records,heads=heads,context=context,
       code={k:checksum(k)for k in ('tools/statetest38.py','spanver/statement38.py','tools/worlds38.py','spanver/meaning38.py','tools/blend38.py')}))
    print('selected',chosen,lock,flush=True)
    results={}
    for name,obj in records.items():
        selected=name in chosen.values()
        if selected:print(name,obj['policy'],flush=True)
        levels={}
        for key,(rows,mat,z,_)in worlds.items():
            if not selected and key not in ('train','val'):continue
            scores,spans=run(mat,z,{**obj['policy'],'threshold':0.})
            level={}
            for letter,t in zip('TCM',obj['cuts']):
                if letter!='M' and (key!='train'or not selected):continue
                boxes=[b if p>=t else [] for p,b in zip(scores,spans)]
                stats=report(rows,boxes,f if key=='train'and selected else None,
                    domains=key in ('train','domain')and selected,check=selected)
                if key in obj['selection']:assert stats['total']==obj['selection'][key][letter]
                level[letter]=stats
            levels[key]=level
        results[name]=levels
        if selected:
            print(name,concise(levels['train']['M']['total']),[round(levels[k]['M']['total']['span']['f1'],4)for k in worlds if k!='train'],flush=True)
    export(REPORT/(tag+'.json'),dict(tag=tag,selection=lock,chosen=chosen,results=results))
    print('done',tag,round(time.monotonic()-start,1),flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('tag')
    p.add_argument('--extra',nargs='*',choices=['challenge','contrast','authored'],default=['authored','challenge'])
    a=p.parse_args()
    score(a.tag,a.extra,*groups(a.extra))
