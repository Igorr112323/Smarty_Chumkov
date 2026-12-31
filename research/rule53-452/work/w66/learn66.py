"""Frozen directions, common training and pure CPU forward pass."""
from control66 import *
import itertools,importlib.util
L=R/'learn'
PLAN='cf20b7cb80da6068c42893373c57dc4aa0e95dc606a1bec2c7c02728aaa78d8c'
LOCAL='a55cd3e55891f6a563eabe7cb1ddbd7c472c631b2e95f02e4158f4afaca30aa1'
CACHE='9881de5bad02ecfb5c42aaf61590f4b35f0944a5739bd3b269985e93b369e756'
REFMOD='e72b04a5275370b66f3fbeeaf7a5bb482672b211f17d349185f7b1e412560d2f'
RULE='fc9795b00d1b8f4a071ddc53768ca39fad5e8981c2abb6a3229527e0b7bc9d2a'
pin(L/'plan.md',PLAN);pin(L/'local66.py',LOCAL);pin(R/'features66.py',CACHE);pin(R/'rebase66.py',REFMOD)
pin(R/'judgment/claim66.py','9664615e80e29c1acf399ca903a8a2fcba2de8373bac67514f7e0738fc027c1d')
from learn import local66 as loc
import features66 as ft
import rebase66 as rb
from rebase66 import m,SC,CODE
import numpy as np
assert Path(loc.__file__)==L/'local66.py' and Path(loc.claim66.__file__)==R/'judgment/claim66.py'
spec=importlib.util.spec_from_file_location('literal_rule',pin(BASE/'spanver/rule53.py',RULE))
literal=importlib.util.module_from_spec(spec)
spec.loader.exec_module(literal)
ALPH='LDXY';LAM=(36,144);AN='OV';B=(0.,.25,.5);T=(.30,.36,.42,.48,.54);W=(.45,.65,.85);J=(0,1,2,3)
SOURCES=dict(zip(AN,CODE[1:]))
MENU=[('base',0,b,0.,0.,0.,0)for b in AN]+list(itertools.product(ALPH,LAM,AN,B,T,W,J))
N=len(MENU);assert N==2882 and len(set(MENU))==N
POOLS={'all':list(range(N)),'portable':[i for i,v in enumerate(MENU)if v[0]in('base','L','D')]}
for channel in ALPH:POOLS[channel]=[i for i,v in enumerate(MENU)if v[0]==channel]
def is_literal(pair):
    a,d=pair['model_output'],pair['document_text']
    if len(a)>2500 or len(d)>24000 or not a.strip():return False
    return literal.literal(literal.canon(a),literal.canon(d))
def features(g,marks):
    assert set(marks)=={'mini','mnli'}
    mn,xn=[ft.load_rows(k,g,marks[k])for k in ('mini','mnli')]
    assert len(mn)==len(xn)==len(g)==551
    for a,b in zip(mn,xn):
        assert [v[:3]for v in a]==[v[:3]for v in b]
    return list(zip(mn,xn))
def data(pair,chan):
    return pair[int(chan=='Y')]
def neural(chan):return chan in ('X','Y')
def soft(v):
    out=[]
    for net in v:
        x=loc.nli(net[3])
        out.append(min(x[j+2]+x[j+1]/2 for j in (0,5,10)))
    return sum(out)/len(out)
def sample(obj,rows,channel):
    a=obj['model_output'];spans=obj['spans']
    x=data(rows,channel)
    if not x:return None
    word=[]
    for match in re.finditer(r'\S+',a):
        l,h=match.start(),match.end()-1
        pos=any(s['start']<=l<=s['end'] or s['start']<=h<=s['end']for s in spans)
        word.append((l,h,int(pos)))
    assert word
    error=float(bool(spans));complete=float(all(y for _,_,y in word))
    ans,frags=loc.vector(x,neural(channel))
    sub=[soft(v)for v in zip(*rows)]if channel=='D' else None
    target=.8*error+.1*(sub[0]+max(sub[1:]))if sub else error
    out=[]
    for j,((l,r,f,net),v)in enumerate(zip(x[1:],frags),1):
        ys=[y for i,k,y in word if l<=i<=r or l<=k<=r]
        if not ys:continue
        y=sum(ys)/len(ys)
        if sub:y=.8*y+.2*sub[j]
        out.append((v,y,math.sqrt(len(ys))))
    return (ans,target,1.),(ans,complete,1.)if error else None,out
def sig(x):return float(format(x,'.7g'))
def estimate(rows,lam):
    x,y,w=map(lambda v:np.asarray(v,np.float64),zip(*rows))
    assert x.ndim==2 and np.isfinite(x).all()and (w>0).all()and np.logical_and(y>=0,y<=1).all()
    w=w/w.mean();mu=x.mean(axis=0);scale=np.maximum(.1,x.std(axis=0))
    z=np.column_stack([np.clip((x-mu)/scale,-5.,5.),np.ones(len(y))])
    penalty=np.full(z.shape[1],float(lam));penalty[-1]=0
    theta=np.zeros(z.shape[1])
    def loss(t):
        u=z@t
        return float(np.sum(w*(np.logaddexp(0.,u)-u*y))+.5*np.dot(t,t*penalty))
    prev=loss(theta)
    for it in range(32):
        p=1./(1.+np.exp(-np.clip(z@theta,-60.,60.)))
        grad=z.T@((p-y)*w)+penalty*theta
        hessian=(z.T*(w*p*(1.-p)))@z+np.diag(penalty)
        step=np.linalg.solve(hessian,grad)
        for j in range(43):
            adj=step*2.**(-j);new=theta-adj
            nl=loss(new)
            if nl<=prev+1.e-12:break
        else:raise ArithmeticError('loss did not descend')
        theta,prev=new,nl
        if np.max(np.abs(adj))<1.e-8:break
    assert np.isfinite(theta).all()and np.max(np.abs(adj))<1.e-8
    model=[list(map(sig,mu)),list(map(sig,scale)),list(map(sig,theta[:-1])),sig(theta[-1])]
    return model,dict(n=len(y),dim=int(x.shape[1]),steps=it+1)
def model_key(c,l):return c+str(l)
def train(g,source_pairs,ids):
    models={};aud={}
    for c in ALPH:
        head,cond,local=[],[],[]
        for i in ids:
            ex=sample(g[i],source_pairs[i],c)
            if ex is None:continue
            head.append(ex[0])
            if ex[1]:cond.append(ex[1])
            local.extend(ex[2])
        for l in LAM:
            fits=[estimate(y,l)for y in (head,cond,local)]
            name=model_key(c,l)
            models[name]=[t for t,_ in fits]
            aud[name]=[q for _,q in fits]
    return models,aud
def prepare(g,folds,groups,s,k):
    a,c,t=init.role(folds[s],k)if s!='full'else(list(range(len(g))),[],[])
    for role in (a,c,t):assert len(role)==len(set(role))
    assert sorted(a+c+t)==list(range(len(g))) and all(len({folds[f][i]for i in j})==1 for f in SC for j in groups)
    docs=[set().union(*(init.keys(g[i])for i in sub))for sub in (a,c,t)]
    assert not(docs[0]&docs[1] or docs[1]&docs[2] or docs[2]&docs[0])
    return a,dict(s=s,k=k,sizes=list(map(len,(a,c,t))),roles=H(encode([a,c,t])),intersections=0,A=H(encode(a)))
def piece(rows,reference,exact,params,heads):
    ch,lam,src,b,t,h,j=params
    base=reference[src]
    if ch=='base':return base
    return loc.run(data(rows,ch),base,exact,heads[model_key(ch,lam)],b,t,h,j,neural(ch))
def portable_check(pair,reference,params,heads,expected):
    ch,lam,src,b,t,h,j=params
    assert ch in ('base','L','D')
    base=reference[src]
    if ch=='base':actual=base
    else:actual=loc.portable(pair['model_output'],pair['document_text'],base,is_literal(pair),heads[model_key(ch,lam)],b,t,h,j)
    assert encode(actual)==encode(expected)
def safe_idx(s,k):return s+str(k)
def records(rows,known,i):
    return {b:known[SOURCES[b]][i]for b in AN}
def idx(fold,part):return (fold-int(part=='C'))%5
