"""Frozen XGI-4215. A projection of the signed XGI parameters, no fitting."""
from spanver import xz64 as z,cuts64 as cuts
import math
xm=z.xm
xx=z.xx
RECIPE=(1,3,2,2,2,2,2)
ACTIVE=tuple(range(22))+tuple(range(40,87))
SILENT=tuple(range(22,40))+tuple(range(87,111))

def project(model):
    if tuple(model.get('recipe',RECIPE))!=RECIPE:raise ValueError('Expected the signed XGI-4215 parameter set')
    rank,heads=model['locator'][1]
    center,scale,_,minus=model['xz'][1]
    mean,inv,coef=model['joint']['3']
    assert len(center)==len(scale)==len(minus[0])-1==52
    assert len(mean)==len(inv)==len(coef)==111 and all(mean[j]==0 for j in SILENT)
    assert all(math.isfinite(v) for row in [center,scale,minus[0],mean,inv,coef] for v in row)
    out={key:model[key] for key in ('theta','conditional','hist','whole')}
    out['heads']={key:model['heads'][key] for key in xm.needed(12,0)}
    out['forest']={'W':model['forest']['W']}
    out['xx']=(rank,heads[1])
    out['drop']=(center,scale,minus[0])
    out['keep']=tuple(tuple(row[j] for j in ACTIVE) for row in [mean,inv,coef])
    return out

def _veto(g,w,coding,head):
    # XZ-2901 at g >= .70. Other arms have zero weight.
    x=z.vector(1,coding,(),g,w)
    mu,scale,coef=head
    values=tuple(z.mf.clip((v-u)*r,3.) for v,u,r in zip(x,mu,scale,strict=True))+(1.,)
    q=math.fsum(v*k for v,k in zip(values,coef,strict=True))
    return z.prior(g)[0]+.85*q>.05

def _features(pair,ref,rec,sample,h,g,w):
    b,words=pair
    parts=cuts.units(b);masks=[]
    for i,j in parts:
        segment=[cuts.key(words[p],p==i) for p in range(i,j)]
        masks.extend(cuts.evidence(segment,ref))
    avg=xx._average
    coords,raw=rec[:2];n=len(coords)
    assert len(words)==len(masks)==n
    frac=sum(int(t[0]) for t in raw)/n
    radius=min(.9,max(-.9,3.2*(g-.70)))
    root=z.width(coords,h)
    density=math.log1p(n)/5.
    def global_col(k):return avg([r[k] for r in raw])
    base=(1.,radius,abs(radius),sample[1]-.7,w,root,root-w,frac,density,len(parts)==1,
          math.log1p(len(parts))*.5,frac<=.25,frac*density,frac*root,
          *(global_col(i) for i in (1,4,5,6,7,8,12,13)))
    cols=list(zip(*masks,strict=True))
    means=[avg(c) for c in cols]
    mx=[max(c) for c in cols]
    gap=[max(avg(c[i:j]) for i,j in parts)-mean for c,mean in zip(cols,means,strict=True)]
    plus=(*means,*(mx[k] for k in (3,4,5,7,8,9,11,12,13,15)),
          *(gap[k] for k in (0,2,3,6,11,12,13)),
          *(means[k]*(1.-frac) for k in (4,5,7,8,9,11,12,13)),
          *(means[k]*(1.-density) for k in (0,5,7,8,11,12)))
    return tuple(round(v*4096) for v in base+plus),radius

def _keep(pair,ref,rec,sample,h,g,w,head):
    row,r=_features(pair,ref,rec,sample,h,g,w)
    mean,inv,coef=head
    y=math.fsum(max(-3.,min(3.,(v-m)*s))*u for v,m,s,u in zip(row,mean,inv,coef,strict=True))
    margin=round(abs(r)+round(.70*y,12)+.10,12)
    return margin>=-.25

def _run(doc,answer,model,want,counts=None):
    if not isinstance(doc,str) or not isinstance(answer,str):raise TypeError('Expected two strings')
    if len(doc)>65536 or len(answer)>4096:raise ValueError('Shared E2 long path required')
    blocks,op=xm.prep64(doc,answer)
    if op[0]=='clear' and not want:return ()
    out=[];channels=[]
    coding=source=support=None
    clear=op[0]=='clear'
    def count(key):
        if counts is not None:counts[key]+=1
    for pair,e in blocks:
        count('blocks')
        sample,ch=z.sample_channels(answer,pair,e,model)
        if want:channels.extend(ch)
        if clear:count('clear');continue
        g=z._r(sample,model,12)
        if g<.70:count('below');continue
        coords=pair[0]['coords']
        _,w,off,xp,possible,ae=z.observed(sample,coords,op,model)
        if not xp:count('empty');continue
        if possible:
            if coding is None:
                coding=z.code.evidence(doc,answer);count('code')
            if _veto(g,w,coding,model['drop']):count('veto');continue
        if support is None:
            support=xx._support(xm.clean_document(doc));count('xx_source')
        rec=xx.record(answer,pair,support)
        h=z.localize(sample,rec,model,xp)
        state=sample[0]
        if len(h)==1 and op[0]!='add' and not state[1][1] and not state[1][2]:
            if source is None:
                source=cuts.source(xm.clean_document(doc));count('cuts_source')
            count('structural')
            if not _keep(pair,source,rec,sample,h,g,w,model['keep']):count('drop');continue
        out.extend(h);count('retained')
    result=xm.sem_apply(tuple(out),op)
    return (result,tuple(channels)) if want else result
def infer64(doc,answer,model):
    return _run(doc,answer,model,False)
def infer_features64(doc,answer,model):
    return _run(doc,answer,model,True)
