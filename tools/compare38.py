"""Predeclare candidates on validation; follow with recorded document OOF checks."""
import argparse,itertools,time
from collections import Counter
import numpy as np
from tools.scoreboard38 import *
from tools.encode38 import load
from spanver.choose38 import choose
from spanver.fact38 import checksum
from tools.corpus38 import get


def read_scores(tag,kind,blend):
    path=ROOT/('scores-'+tag+'.npz')
    reg=json.loads((ROOT/('fit-'+tag+'.json')).read_bytes())
    if checksum(path)!=reg['sha']:raise ValueError(tag)
    scores=np.load(path)
    return tuple(sum(w*scores[model+'_'+kind+'_'+c]for model,w in blend.items())for c in ('x','u'))


def variants():
    yield dict(policy='whole')
    yield dict(policy='unit')
    for t in (.7,1.,1.25,1.6):
        yield dict(policy='minimal',scale=t,weight=.4)
        yield dict(policy='auto',scale=t,weight=.65)
    for t in (.5,.65,.8):
        yield dict(policy='concentrated',scale=t,weight=.4)
    for t in (.65,1.,1.5):
        for q in (.16,.245,.36):
            yield dict(policy='multispan',scale=t,gate=q,weight=.5)


def priority(v):
    """Dev quality and constraint slack, with strongest preference for localization."""
    ss,tk,an,ft,fa,fc=np.moveaxis(v,-1,0)
    short=lambda x:np.maximum(0,x)
    penalty=1.35*short(.50-tk)+1.10*short(.50-an)+1.55*(short(ft-.38)+short(fa-.38)+short(fc-.38))
    desired=.24*short(.55-tk)+.15*short(.65-an)+.40*(short(ft-.345)+short(fa-.345))
    return ss+.22*tk+.08*an-penalty-desired


def pool_key(v):
    q=priority(v)
    return .57*np.min(q,axis=0)+.43*np.mean(q,axis=0)


class Validation:
    def __init__(self,rows,halves):
        self.obs=[CounterRow(r)for r in rows]
        self.clean=np.array([r.counts([])for r in self.obs],dtype=np.int64)
        self.halves=halves
        self.store={}

    def difference(self,boxes):
        def one(i,b):
            k=i,tuple(tuple(a)for a in b)
            if k not in self.store:self.store[k]=self.obs[i].counts(b)
            return self.store[k]
        return np.array([one(i,b) for i,b in enumerate(boxes)])-self.clean

    def curve(self,s,boxes,grid):
        delta=self.difference(boxes)
        activate=(s[None,:]>=np.array(grid)[:,None]).astype(np.int64)
        raw=self.clean.sum(0)+activate@delta
        halves=np.stack([self.clean[h].sum(0)+activate[:,h]@delta[h]for h in self.halves])
        return raw,halves

    def tune(self,s,boxes,grid):
        raw,halves=self.curve(s,boxes,grid)
        # Calibrate on each half separately. Avoid selecting a point from a
        # single crossing by smoothing the objective on three adjacent cuts.
        perf=rates(halves)
        quality=priority(perf)
        qpad=np.pad(quality,[(0,0),(1,1)],mode='edge')
        smoothed=.25*qpad[:,:-2]+.50*qpad[:,1:-1]+.25*qpad[:,2:]
        chosen=np.argmax(smoothed,axis=1)
        holdout=np.array([halves[1-k,i]for k,i in enumerate(chosen)])
        center=np.argmin(np.abs(np.asarray(grid)-np.mean([grid[c]for c in chosen])))
        summary=rates(raw[chosen])
        score=.78*pool_key(summary)+.22*priority(rates(holdout.sum(0)))
        return dict(cuts=[float(grid[c]) for c in chosen],value=float(grid[center]),
            tune=[totals(r)for r in raw[chosen]],cross=totals(holdout.sum(0)),
            combined=totals(raw[center]),score=float(score))


def bundles(mat,pred,ids):
    x,u=pred
    slices=np.r_[0,np.cumsum(np.bincount(mat['I']))]
    return [(x[i],u[slices[i]:slices[i+1]],tuple(mat['F'][i]),list(map(tuple,mat['B'][slices[i]:slices[i+1]]))) for i in ids]


def execute(inputs,policy):
    pairs=[choose(*z,**policy)for z in inputs]
    return np.array([q[0]for q in pairs]),[q[1] for q in pairs]


def final(inputs,policy,cut):
    scores,boxes=execute(inputs,policy)
    return [b if s>=cut else []for s,b in zip(scores,boxes)]


def ensembles(models):
    for name in models:
        yield name,{name:1.}
    if len(models)>1:yield "average",{k:1/len(models)for k in models}
    if set(('rf','linear','extra')).issubset(models):
        yield "balanced",{'rf':.25,'linear':.20,'extra':.55}
        yield "smooth",{'linear':.55,'extra':.45}


def main(tag):
    r,v,f,h=data()
    reg=json.loads((ROOT/('fit-'+tag+'.json')).read_bytes())
    views=reg['views'] if reg.get('style',tag.split('-')[1])!='lex' else ['top-224']
    gold=reg['group']=='gold'
    m=load('gold',views,r+v)
    validator=Validation(v,h)
    grid=np.arange(.075,.731,.0125).round(6).tolist()
    chosen={}
    all_val={}
    for code,w in ensembles(reg['families']):
        pred=read_scores(tag,'standard' if gold else 'gold',w)
        b=bundles(m,pred,range(len(r),len(r)+len(v)))
        val=[]
        for j,policy in enumerate(variants()):
            s,boxes=execute(b,policy)
            score=validator.tune(s,boxes,grid)
            val.append(dict(w=w,policy=policy,**score))
        best=max(val,key=lambda z:z['score'])
        all_val[code]=val
        chosen[code]=best
        if code=='extra':chosen['whole-extra']=val[0]
    pick=max(chosen,key=lambda name:chosen[name]['score'])
    lock=dict(tag=tag,fits=reg['sha'],pick=pick,policies=chosen,source={k:checksum(k)for k in
          ('tools/scoreboard38.py','tools/compare38.py','spanver/choose38.py','spanver/levels38.py')})
    key=export(REPORT/('selection-'+tag+'.json'),lock)
    export(ROOT/('grid-'+tag+'.json'),all_val)
    print('validation-lock',key,pick,flush=True)
    result={}
    for name,best in chosen.items():
        record={}
        for kind in (['standard','domain']if gold else ['gold']):
            idx=range(len(r))
            q=bundles(m,read_scores(tag,kind,best['w']),idx)
            views_out={}
            for label,cut in zip(('T','C','M'),best['cuts']+[best['value']]):
                pred=final(q,best['policy'],cut)
                views_out[label]=report(r,pred,f if kind!='domain' else None)
            record[kind]=views_out
        item=record['standard' if gold else 'gold']
        print(name,best['policy']['policy'],best['cuts'],concise(item['M']['total']),'min',
              round(min(item[k]['total']['span']['f1']for k in 'TC'),4),flush=True)
        if name==pick and 'challenge'in reg['test']:
            aux=get('challenge')
            source=load('challenge',reg['views'],aux)
            q=bundles(source,read_scores(tag,'challenge',best['w']),range(len(aux)))
            record['challenge']=report(aux,final(q,best['policy'],best['value']))
        result[name]=record
    export(REPORT/('study-'+tag+'.json'),dict(lock=key,pick=pick,arms=result))


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('tag')
    main(**vars(parser.parse_args()))
