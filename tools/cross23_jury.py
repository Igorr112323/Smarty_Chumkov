"""Select by the lower of two val scores. Both calibrations see only non-target labels."""
import sys,numpy as np
from tools.cross23_meter import data,cache,storelock,measure,read,OUT,store
from tools.swap_eval import summarize
from spanver.cross23_cost import emit
from spanver.cross23_jury import build as profile,thresholds
from pathlib import Path
GATE=read(Path("tools/cross23_consensus_lock.json"))["plans"]["balanced"]["cfg"]
assert GATE["source"]=="natural" and GATE["signal"]=="count" and GATE["edge"]=="short"
def collect(tag,m,bags):
    original='v' if tag=='mirror' else tag
    posts=cache('post23-'+original)
    if tag=='mirror':
        assert [(k,i) for k,i,p in bags]==[(k,i) for k,i,p in cache('cross23-v')]
    rules=thresholds(read(Path("tools/cross23_guard_lock.json"))["plans"])
    seq={};stats=cache('cond23')
    for name,src in [('natural','plain')]:
        aligned=cache('align23-'+name)
        built=[]
        for j,(k,i,p) in enumerate(bags):
            kk=k if tag not in ('c','mirror') else (k+1)%5
            rec=aligned[str((kk,i))]
            built.append(profile(m.rows[i]['model_output'],p,posts[src][j],stats[str((kk,i))],rec,GATE['cut'],rules))
        seq[name]=built
        print(tag,name,len(built),flush=True)
    return seq

def predict(records,cfg):
    return [emit(z,cfg) for z in records[cfg['source']]]
def producer(tag,m,bags):
    records=collect(tag,m,bags)
    return lambda cfg:predict(records,cfg)

def select(name,collect,predict):
    m,bags=data('v');paired=cache('cross23-mirror')
    plans={};ranks={}
    left=collect('v',m,bags);right=collect('mirror',m,paired)
    def add(keys,x,y,cfg):
        quality=(min(x['span'],y['span']),x['span']+y['span'],-x['raw'][1]-y['raw'][1])
        for k in keys:
            if k not in ranks or quality>ranks[k]:
                ranks[k]=quality
                plans[k]=dict(cfg=cfg,val=x,mirror=y)
    for source in left:
        items=left[source]+right[source]
        total=bags+paired
        n=len(bags)
        def cost(j,coords):return m.one(total[j][1],tuple(map(tuple,coords)))[0]
        rest=np.array([cost(j,x['force'] or []) for j,x in enumerate(items)])
        base=np.stack((rest[:n].sum(0),rest[n:].sum(0)))
        sample=next(x for x in items if not x['force'] and x['selected'])
        ratings={k:np.array([z['ratings'][k] if not z['force'] and z['selected'] else -np.inf for z in items]) for k in sample['ratings']}
        order={k:np.argsort(-v,kind='stable') for k,v in ratings.items()}
        for key in sample['edges']:
            new=np.array([cost(j,x['force'] or ([x['edges'][key]] if x['selected'] else [])) for j,x in enumerate(items)])
            delta=np.zeros((2*n,2,16),int)
            delta[:n,0]=new[:n]-rest[:n];delta[n:,1]=new[n:]-rest[n:]
            for signal,ix in order.items():
                vals=ratings[signal][ix]
                ties=(np.r_[vals[1:],-np.inf]!=vals)&np.isfinite(vals)
                raw=base+np.cumsum(delta[ix],axis=0)
                tp,fp,fn,t,u,v,w,a,b,c,d,e,f,g,h,out=raw.transpose(2,0,1)
                ok=ties&((2*t>=u+v)&(u<=.35*(u+w))&(2*a>=b+c)&(b<=.4*(b+d))&(f<=.4*(f+h))).all(1)
                span=(2*tp/(2*tp+fp+fn)).min(1)
                def limit(p,q):
                    return ok&((u<=p*(u+w))&(2*t>=q*(2*t+u+v))).all(1)
                for tags,mask in [(['overall'],ok),
                       (['strict','edge-'+key,'rank-'+signal],limit(.24,.525)),
                       (['quality'],limit(.25,.54)),(['cushion'],limit(.22,.53)),
                       (['middle'],limit(.25,.525)),(['relaxed'],limit(.26,.52)),
                       (['lean'],limit(.23,.51)),(['safety'],limit(.21,.50)),
                       (['stability'],limit(.245,.54)&(fp<=165).all(1)),
                       (['narrow-'+key],limit(.245,.535))]:
                    if not mask.any():continue
                    j=int(np.argmax(np.where(mask,span,-1)))
                    x,y=map(summarize,raw[j]);assert x['valid'] and y['valid']
                    add(tags,x,y,dict(source=source,edge=key,signal=signal,cut=float(vals[j])))
    chosen=next(k for k in ('stability','quality','strict','middle','overall') if k in plans)
    ref=plans[chosen]['cfg']
    for edge in sample['edges']:
        for phase,ct in [('same',ref['cut'])]:
            plans['fixed-'+phase+'-'+edge]=dict(cfg=dict(ref,edge=edge,cut=ct))
    for key,p in plans.items():
        for field,z,bb in [('val',left,bags),('mirror',right,paired)]:
            observed=m.measure(bb,predict(z,p['cfg']),True)[0]
            if field in p:assert observed['raw']==p[field]['raw'],key
            p[field]=observed
    storelock(name,plans,chosen)
if __name__=='__main__':
    if '--final' in sys.argv:measure('jury',producer)
    else:select('jury',collect,predict)
