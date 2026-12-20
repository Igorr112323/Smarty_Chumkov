"""Multi-source calibration. The five development folds are never scored inside selection."""
from __future__ import annotations
import argparse,hashlib,itertools,json,time
from pathlib import Path
import numpy as np
from tools.scoreboard38 import *
from tools.corpus38 import get,signature
from tools.compare38 import priority
from tools.channels38 import subset,part_scores,Sweep
from tools.encode38 import load
from tools.portable38 import score
from spanver.grounds38 import scores
from spanver.pool38 import calibration,ordering,decisions,infer,evidence
from spanver.fact38 import checksum
from spanver.support38 import attach
from tools.guardvec38 import read as guard_read

# The fixed training corpus is kept separate from additional validation sources.
SOURCES={'val':.54,'authored':.16,'challenge':.30}
GATES=['whole','max','joint','union','local','stability','veto']


def partition(rows):
    owner={}
    parent=list(range(len(rows)))
    def leader(i):
        while parent[i]!=i:
            parent[i]=parent[parent[i]]
            i=parent[i]
        return i
    for i,x in enumerate(rows):
        keys=document_keys(x)|{signature(t)for t in x['document_text'].split('\n\n')if t.strip()}
        for key in sorted(keys):
            k=leader(owner.setdefault(key,i))
            j=leader(i)
            parent[max(k,j)]=min(k,j)
    groups={}
    for i in range(len(rows)):groups.setdefault(leader(i),[]).append(i)
    out=[[],[]]
    for g in sorted(groups.values(),key=lambda g:(-len(g),sha(str(g).encode()))):
        out[int(len(out[0])>len(out[1]))].extend(g)
    return [np.array(sorted(g))for g in out]


def get_groups(view,extras,experts,guard,need_domain):
    train,val,f,h=data()
    contents={}
    for group in ['gold']+extras:
        rows=train+val if group=='gold'else get(group)
        mat=load(group,[view],rows)
        more={k:score(k,group)for k in experts}
        other=guard_read(group,rows=rows)if guard else None
        for label,ix in ([('val',np.arange(len(train),len(rows))),('train',np.arange(len(train)))] if group=='gold' else [(group,np.arange(len(rows)))]):
            m=subset(mat,ix)
            cases=[rows[i]for i in ix]
            halves=h if label=='val'else (partition(cases)if label!='train'else None)
            def channels(data):
                v=scores(m,part_scores(data,mat,ix))
                if other is not None:attach(v,m,[other[i]for i in ix])
                return v
            contents[label]=cases,m,channels(more),halves
            if label=='train' and need_domain:
                by_source={k:score(k,group,'domain')for k in experts}
                contents['domain']=cases,m,channels(by_source),None
    return contents,f


def variants():
    yield dict(geometry='whole')
    yield dict(geometry='best')
    for band in (.10,.20,.31):
        yield dict(geometry='active',band=band,floor=.48)
    for gap in (.18,.30,.42,.55):
        yield dict(geometry='single',gap=gap)
        for band in (.14,.26):
            yield dict(geometry='auto',gap=gap,band=band,floor=.47)
            yield dict(geometry='balanced',gap=gap,band=band,floor=.44)
            yield dict(geometry='contiguous',gap=gap,band=band,floor=.48)


def designs(experts,guard,normalized):
    modes=['soft','rank']if normalized else ['raw']
    def offer(p,u,credit=.25,force=.0):
        return dict(pair=p,claim=u,support=credit,contradiction=force)
    items={
       'semantic':offer({'semantic':1},{'semantic':1}),
       'evidence':offer({'grounded':1},{'grounded':1},0.),
       'local':offer({'grounded':5,'minority':2,'gap':2,'scope':1},
                     {'transfer':3,'semantic':2,'novelty':3,'scope':2},.45,.65),
    }
    for k in experts:items[k]=offer({k:1},{k:1})
    if guard:
        items.update(guard=offer({'guard':1},{'guard':1}),
            zero=offer({'guard':4,'grounded':4,'semantic':2},{'guard':5,'semantic':3,'grounded':2},.36,.68),
            agree=offer({'consensus':6,'grounded':4},{'consensus':6,'grounded':4},.28,.58),
            verify=offer({'verify':1},{'verify':1},.0,.55))
    if {'origin','edit','document'}<=set(experts):
        items.update(
          origin_vote=offer({'origin':6,'document':2,'edit':2},{'origin':3,'edit':3,'document':4}),
          external=offer({'document':3,'edit':3,'grounded':4},{'document':3,'edit':3,'grounded':4}),
          confirmation=offer({'origin':6,'grounded':2,'edit':2},{'edit':3,'grounded':4,'semantic':3},.50,.64),
          cohere=offer({'origin':5,'document':2,'edit':1,'grounded':2},
                       {'semantic':2,'grounded':3,'edit':2,'document':3},.45,.68))
        other=next((e for e in experts if e.startswith('unit')),None)
        if other:
            items['outbound']=offer({'origin':4,'document':3,'grounded':3},
                 {other:5,'grounded':2,'semantic':2,'edit':1},.34,.64)
            items['align']=offer({'origin':6,'grounded':4},
                 {other:3,'grounded':2,'semantic':1,'edit':2,'origin':2},.50,.48)
        if guard:
            items['strict']=offer({'origin':4,'guard':3,'grounded':3},
                {'guard':5,'grounded':2,'semantic':2,'edit':1},.42,.64)
            items['balanced']=offer({'origin':4,'document':2,'grounded':2,'guard':2},
                {'guard':3,'semantic':2,'document':2,'edit':1,'grounded':2},.40,.58)
            items['neutral']=offer({'origin':2,'edit':3,'guard':3,'semantic':2},
                {'guard':3,'edit':2,'document':2,'semantic':3},.52,.76)
            if other:
                items['dual']=offer({'origin':3,'grounded':3,'guard':3,other:1},
                    {other:3,'guard':3,'semantic':2,'grounded':2},.46,.68)
    return {name+'_'+mode:{'normalization':mode,**details}
            for name,details in items.items()for mode in modes}


def make_curves(sweep,signals,mat,policies,gates,grid):
    activation=np.stack([(ordering(signals,gate)[None,:]>=grid[:,None]).astype(np.float64)for gate in gates])
    delta=[]
    for geom in policies:
        boxes=decisions(mat,signals,geom)
        delta.append(sweep.at(boxes)-sweep.clean)
    m=np.stack(delta,axis=1).reshape(len(sweep.clean),-1)
    steps=[]
    for mask in sweep.halves:
        change=activation[:,:,mask]@m[mask].astype(np.float64)
        steps.append(change.reshape(len(gates),len(grid),len(policies),17)+sweep.clean[mask].sum(0))
    return np.stack(steps).transpose(0,1,3,2,4).astype(np.int32)


def quality(cubes,weights):
    score=0.
    for name,cube in cubes.items():
        f=rates(cube)
        # All targets are enforced using unrounded counts for acceptance.
        # Here secondary corpora penalize false alarms yet have different
        # base rates and annotation granularities. Do not pool raw F1.
        s,t,a,u,v,w=np.moveaxis(f,-1,0)
        if name=='val':q=.68*priority(f)+.32*(s+.30*t+.17*a)
        else:
            excess=lambda z:np.maximum(z-.36,0.)
            q=1.28*s+.36*t+.13*a-1.8*(excess(u)+excess(v)+excess(w))
        score=score+weights[name]*q
    return score


def tune(cubes,weights,grid):
    q=quality(cubes,weights)
    pads=[(0,0)]*(q.ndim-1)+[(2,2)]
    smooth=np.pad(q,pads,mode='edge')
    local=sum(w*smooth[...,i:i+len(grid)]for i,w in enumerate([.12,.22,.32,.22,.12]))
    idx=local.argmax(-1)
    def take(cube,j):
        return np.take_along_axis(cube,j[...,None,None],axis=-2)[...,0,:]
    merged={arg:m.sum(0)for arg,m in cubes.items()}
    cross={arg:take(m[0],idx[1])+take(m[1],idx[0])for arg,m in cubes.items()}
    paired=[quality({name:take(m,j)for name,m in merged.items()},weights)for j in idx]
    center=((idx[0]+idx[1])//2)
    middle=quality({name:take(m,center)for name,m in merged.items()},weights)
    score=.42*np.minimum(*paired)+.22*middle+.36*quality(cross,weights)-.12*abs(grid[idx[0]]-grid[idx[1]])
    best=np.unravel_index(np.argmax(score),score.shape)
    cuts=np.array([idx[k][best]for k in range(2)]+[center[best]])
    chosen={name:{k:totals(m[best][j]) for k,j in zip('TCM',cuts)}for name,m in merged.items()}
    for name,c in cross.items():chosen[name]['cross']=totals(c[best])
    return float(score[best]),int(best[0]),int(best[1]),grid[cuts].tolist(),chosen


def main(view,extras,experts,guard=False,normalized=False,tag='study',balanced=True):
    started=time.monotonic()
    worlds,f=get_groups(view,extras,experts,guard,True)
    weights={k:v for k,v in SOURCES.items()if k in worlds and (balanced or k=='val')}
    weights={k:v/sum(weights.values())for k,v in weights.items()}
    matrix={name:Sweep(worlds[name][0],worlds[name][3])for name in weights}
    table=calibration([worlds[name][2]for name in weights])
    rules=designs(experts,guard,normalized)
    policies=list(variants())
    grid=np.arange(.12,.961,.02).round(4)
    results={}
    for label,design in rules.items():
        cubes={}
        for name,sw in matrix.items():
            rows,mat,channels,_=worlds[name]
            signals=evidence(mat,channels,table,design)
            cubes[name]=make_curves(sw,signals,mat,policies,GATES,grid)
        fitness,g,j,cuts,current=tune(cubes,weights,grid)
        choice=dict(policy=policies[j],gate=GATES[g],design=design,threshold=cuts[2])
        results[label]=dict(params=choice,cuts=cuts,objective=fitness,counts=current)
        print('val',label,round(fitness,4),GATES[g],policies[j]['geometry'],cuts,
            [round(current[k]['M']['span']['f1'],3)for k in weights],flush=True)
    name=max(results,key=lambda k:results[k]['objective'])
    meta=dict(view=view,guard=guard,experts=experts,extras=extras,tag=tag,name=name,calibration=table,
        weights=weights,selected=results,grid=grid.tolist(),policies=policies,gates=GATES,
        halves={k:[len(ix)for ix in sw.halves]for k,sw in matrix.items()},
        sources={p:checksum(p)for p in ['spanver/pool38.py','spanver/grounds38.py','tools/blend38.py','tools/scoreboard38.py']})
    lock=export(REPORT/('pool-'+tag+'-selection.json'),meta)
    print('LOCK',name,lock,'time',round(time.monotonic()-started,2),flush=True)
    output={}
    cache={k:Sweep(rows)for k,(rows,m,c,h)in worlds.items()if k not in matrix}
    cache.update(matrix)
    for label,row in results.items():
        config={**row['params'],'calibration':table}
        grouped={}
        for k,(rows,m,c,h) in worlds.items():
            measures={}
            cuts=row['cuts']if k=='train'else [row['cuts'][-1]]
            for slot,t in zip(('T','C','M')if k=='train'else ('M',),cuts):
                prob,boxes,local=infer(m,c,config,t)
                rr=cache[k].at(boxes)
                overall=totals(rr.sum(0))
                if label==name or k=='train' and slot=='M':
                    assert overall==native(rows,boxes)
                if k in weights:assert overall==row['counts'][k]['M']
                obj=dict(total=overall)
                if k=='train':obj['folds']=[totals(rr[f==j].sum(0))for j in range(5)]
                if k=='domain' or (label==name and k=='train'):
                    dom=np.array([x['domain']for x in rows])
                    obj['domains']={d:totals(rr[dom==d].sum(0))for d in sorted(set(dom))}
                measures[slot]=obj
            grouped[k]=measures
        output[label]=grouped
        print('result',label,concise(grouped['train']['M']['total']),
                round(grouped['domain']['M']['total']['span']['f1'],3),flush=True)
    export(REPORT/('pool-'+tag+'.json'),dict(tag=tag,selection=lock,pick=name,report=output))
    print('selected',name,concise(output[name]['train']['M']['total']),'seconds',round(time.monotonic()-started,1),flush=True)


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('tag')
    ap.add_argument('--view',default='top-224')
    ap.add_argument('--extras',nargs='*',default=['authored','challenge'])
    ap.add_argument('--experts',nargs='*',default=['origin','document','edit','unit8'])
    ap.add_argument('--guard',action='store_true')
    ap.add_argument('--normalized',action='store_true')
    ap.add_argument('--val-only',action='store_false',dest='balanced')
    main(**vars(ap.parse_args()))
