"""Select by the lower of two val scores. Both calibrations see only non-target labels."""
import sys,numpy as np
from tools.cross23_meter import data,cache,storelock,measure,read,OUT,store
from tools.swap_eval import summarize
from spanver.cross23_place import build,emit
def collect(tag,m,bags):
    original='v' if tag=='mirror' else tag
    posts=cache('post23-'+original)
    if tag=='mirror':
        assert [(k,i) for k,i,p in bags]==[(k,i) for k,i,p in cache('cross23-v')]
    seq={}
    for name,src in [('natural','plain'),('augmented','all')]:
        aligned=cache('align23-'+name)
        built=[]
        for j,(k,i,p) in enumerate(bags):
            kk=k if tag not in ('c','mirror') else (k+1)%5
            rec=aligned[str((kk,i))]
            built.append(build(m.rows[i]['model_output'],p,posts[src][j],rec))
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
        sample=next(x for x in items if not x['force'])
        ratings={k:np.array([z['ratings'][k] if not z['force'] else -np.inf for z in items]) for k in sample['ratings']}
        order={k:np.argsort(-v,kind='stable') for k,v in ratings.items()}
        for key in sample['edges']:
            new=np.array([cost(j,x['force'] or [x['edges'][key]]) for j,x in enumerate(items)])
            delta=np.zeros((2*n,2,16),int)
            delta[:n,0]=new[:n]-rest[:n];delta[n:,1]=new[n:]-rest[n:]
            for signal,ix in order.items():
                vals=ratings[signal][ix]
                ties=(np.r_[vals[1:],-np.inf]!=vals)&np.isfinite(vals)
                raw=base+np.cumsum(delta[ix],axis=0)
                tp,fp,fn,t,u,v,w,a,b,c,d,e,f,g,h,out=raw.transpose(2,0,1)
                ok=ties&((2*t>=u+v)&(u<=.35*(u+w))&(2*a>=b+c)&(b<=.4*(b+d))&(f<=.4*(f+h))).all(1)
                span=(2*tp/(2*tp+fp+fn)).min(1)
                reserve=((u<=.26*(u+w))&(2*t>=.52*(2*t+u+v))).all(1)
                for tags,mask in [(['overall','source-'+source,'edge-'+key,'ranking-'+signal],ok),
                       (['reserve','reserve-'+source],ok&reserve),
                       (['balanced','balanced-'+source],ok&((u<=.285*(u+w))&(2*t>=.545*(2*t+u+v))).all(1)),
                       (['noextra'],ok&(fp<=151).all(1)),(['budget'],ok&(tp+fp<=266).all(1))]:
                    if not mask.any():continue
                    j=int(np.argmax(np.where(mask,span,-1)))
                    x,y=map(summarize,raw[j]);assert x['valid'] and y['valid']
                    add(tags,x,y,dict(source=source,edge=key,signal=signal,cut=float(vals[j])))
    chosen=next(k for k in ('balanced','reserve','overall') if k in plans)
    ref=plans[chosen]['cfg']
    for source in left:
        for edge in dict.fromkeys([ref['edge'],'original','protect','flex','shift','partial']):
            if edge not in sample['edges']:continue
            cfg=dict(ref,source=source,edge=edge)
            plans['match-'+source+'-'+edge]=dict(cfg=cfg)
    for key,p in plans.items():
        for field,z,bb in [('val',left,bags),('mirror',right,paired)]:
            observed=m.measure(bb,predict(z,p['cfg']),True)[0]
            if field in p:assert observed['raw']==p[field]['raw'],key
            p[field]=observed
    storelock(name,plans,chosen)
if __name__=='__main__':
    if '--final' in sys.argv:measure('place',producer)
    else:select('place',collect,predict)
