"""One shared development rule. This module never evaluates either historical test fold."""
from tools.cross23_meter import rows,OUT,read,dump,cache,store
from tools.swap_eval import Meter,summarize
from spanver.steady24_policy import previous
from spanver.steady24_vote import evidence,emit
from pathlib import Path
from functools import lru_cache
import json,sys,numpy as np
def serialize(cfg):
    return json.dumps(cfg,separators=(',',':'),sort_keys=True)
def criterion(a,b,cfg):
    assert a['valid'] and b['valid']
    reserve=min(a['token'],b['token'])>=.535 and max(a['token_fpr'],b['token_fpr'])<=.245
    return (-int(reserve),-min(a['span'],b['span']),-a['span']-b['span'],-min(a['token'],b['token']),
            a['raw'][1]+b['raw'][1],serialize(cfg))
def development():
    ds=rows();m=Meter(ds)
    val=cache('24-state-v');alternate=cache('24-state-mirror')
    assert len(val)==len(alternate)==750
    for group in val,alternate:
        assert sorted((k,i) for k,i,_,_ in group)==[(k,i) for k in range(5) for i in range(551,701)]
    return m,val+alternate
def calculate(m,inputs,pred):
    n=len(inputs)//2
    return [m.measure(inputs[i:i+n],pred[i:i+n],True)[0] for i in [0,n]]
def compare(m,inputs,pred,cfg):
    a,b=calculate(m,inputs,pred)
    return dict(cfg=cfg,val=a,mirror=b)
def show(name,z):
    def per(x):
        return [x['raw'][:3]]+[round(x[k],5) for k in ('span','token','token_fpr')]
    print(name,per(z['val']),per(z['mirror']),z['cfg'],flush=True)
def old(m,inputs):
    book=read(Path('tools/cross23_snap_lock.json'))
    cfg=book['plans'][book['chosen']]['cfg']
    z=compare(m,inputs,[previous(s,cfg) for k,i,u,s in inputs],dict(method='previous',**cfg))
    for key in ['val','mirror']:
        assert z[key]['raw']==book['plans'][book['chosen']][key]['raw']
    return z
def construct(ds,inputs,source):
    pred=cache('24-pred-'+source)
    off=cache('24-offsets')
    out=[]
    for k,i,u,x in inputs:
        y=ds[i];q=pred[str((u,i))]
        out.append(evidence(y['model_output'],y['document_text'],x,[*q,off[i]]))
    return out
class Search:
    def __init__(self,m,inputs):
        self.m=m;self.inputs=inputs;self.plans={};self.best={};self.count=0
        self.n=len(inputs)//2
    def proposal(self,labels,cfg,a,b):
        if not a['valid'] or not b['valid']:return
        key=criterion(a,b,cfg)
        for label in labels:
            if label not in self.best or self.best[label]>key:
                self.best[label]=key;self.plans[label]=dict(cfg=cfg,val=a,mirror=b)
    def cost(self,j,coords):return self.m.one(self.inputs[j][1],tuple(map(tuple,coords)))[0]
    def sweep(self,source,cases,method='vote',vetoes=('none','identical','denial')):
        n=self.n
        sample=next(z for z in cases if not z['force'])
        left=np.asarray([self.cost(j,x['force'] or []) for j,x in enumerate(cases)])
        base=np.stack((left[:n].sum(0),left[n:].sum(0)))
        streams={}
        for veto in vetoes:
            for name in sample['ratings']:
                rating=np.array([x['ratings'][name] if not x['force'] and not
                    (veto=='identical' and x['identical'] or veto=='denial' and x['pure']) else -np.inf for x in cases])
                ix=np.argsort(-rating,kind='stable')
                vals=rating[ix]
                mask=np.isfinite(vals)&(np.r_[vals[1:],-np.inf]!=vals)
                streams[name,veto]=ix,vals,mask
        for edge in sample['edges']:
            right=np.asarray([self.cost(j,x['force'] or [x['edges'][edge]]) for j,x in enumerate(cases)])
            delta=np.zeros((2*n,2,16),np.int32)
            delta[:n,0]=right[:n]-left[:n];delta[n:,1]=right[n:]-left[n:]
            for (name,veto),(ix,vals,mask) in streams.items():
                raw=base+np.cumsum(delta[ix],axis=0)
                tp,fp,fn,t,u,v,w,a,b,c,d,e,f,g,h,out=raw.transpose(2,0,1)
                ok=mask&((2*t>=u+v)&(u<=.35*(u+w))&(2*a>=b+c)&(b<=.40*(b+d))&(f<=.40*(f+h))).all(1)
                good=ok&((u<=.245*(u+w))&(2*t>=.535*(2*t+u+v))).all(1)
                self.count+=int(mask.sum())
                if not ok.any():continue
                take=good if good.any() else ok
                span=2*tp/(2*tp+fp+fn)
                eligible=np.flatnonzero(take)
                for value in [span.min(1),span.sum(1),(2*t/(2*t+u+v)).min(1),-fp.sum(1)]:
                    eligible=eligible[value[eligible]==value[eligible].max()]
                    if len(eligible)==1:break
                for j in eligible:
                    cfg=dict(method=method,source=source,signal=name,cut=float(vals[j]),edge=edge,veto=veto)
                    self.proposal(['winner','source-'+source,'signal-'+name,'edge-'+edge],
                               cfg,summarize(raw[j,0]),summarize(raw[j,1]))
def validate(m,inputs,records,fn,plans):
    for label,z in list(plans.items()):
        cfg=z['cfg']
        pred=[fn(x,cfg) for x in records[cfg['source']]]
        item=compare(m,inputs,pred,cfg)
        for k in ('val','mirror'):
            if k in z:assert item[k]['raw']==z[k]['raw'],(label,k)
        plans[label]=item
def run(sources):
    m,inputs=development();search=Search(m,inputs)
    control=old(m,inputs)
    show('reference',control)
    records={}
    for src in sources:
        vals=construct(m.rows,inputs,src)
        store('24-val-'+src,vals)
        records[src]=vals
        search.sweep(src,vals)
        show(src,search.plans['source-'+src])
    ref=search.plans['source-base']['cfg']
    for src in sources:
        search.plans['same-'+src]=dict(cfg=dict(ref,source=src))
    validate(m,inputs,records,emit,search.plans)
    search.plans['control']=control
    dump(OUT/'24-vote.json',dict(trials=search.count,plans=search.plans))
    show('vote',search.plans['winner'])
if __name__=='__main__':run(sys.argv[1:] or ['base','rbr','tydi','both'])
