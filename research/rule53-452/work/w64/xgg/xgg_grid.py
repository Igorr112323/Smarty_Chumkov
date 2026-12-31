"""Compute the registered calibration menu with fixed evaluator contributions."""
import math
import itertools
from fractions import Fraction as F
import numpy as np
from flow64 import table
from xggcore import xgg64 as rt

MENU=rt.menu64()
assert len(MENU)==7231
assert MENU[11]==(0,0,0,-1,1,2,0,1) and MENU[31]==(0,0,0,0,0,0,0,0)
assert MENU[-1]==(4,1,1,2,3,4,2,1)

def grid(seq,op,code,inspect=False):
    assert len(seq)==1
    ctrl,base,possible,margins,ev,choices=seq[0]
    def encode(spans):return code(rt.xm.sem_apply(spans,op))
    common=np.array([encode(a) for a in ctrl],np.int32)
    empty=encode(())
    options=np.array([[[encode(v) for v in mode] for mode in layers] for layers in choices],np.int32)
    old=np.array(base,dtype=bool)
    only=np.where(old[None,:],options[:,:,1],empty)
    margin=np.asarray(margins)[None,:,None,None,None]
    signal=np.array(ev)
    beta=np.asarray(rt.BETA)[None,None,None,:,None]
    gamma=np.asarray(rt.GAMMA)[None,None,:,None,None]
    bias=np.asarray(rt.BIAS)[None,None,None,None,:]
    offset=gamma*(signal[:,0,None,None,None,None]+beta*signal[:,1,None,None,None,None])+bias
    value=margin+offset
    original=old[None,:,None,None,None]
    take=np.where(value==0,original,value>0) if possible else np.broadcast_to(original,value.shape)
    flags=np.stack((take,original|take,original&take),axis=-1)
    ids=np.where(flags[...,None],options[:,:,None,None,None,None,:],empty)
    assert ids.shape==(10,2,3,4,5,3,2)
    out=np.concatenate((common,only.ravel(),ids.ravel()))
    assert len(out)==len(MENU)
    check=range(len(MENU)) if inspect else itertools.chain(range(rt.FIRST),range(rt.FIRST,len(MENU),131),[len(MENU)-1])
    for i in check:assert out[i]==code(rt.decide64(seq,op,MENU[i])),('decision mismatch',i)
    return out

def calc_grid(g,views,indices):
    a=np.zeros((len(MENU),25),dtype=np.int32)
    for i in indices:
        code,matrix=table(g[i])
        decisions=grid(*views[i],code)
        a+=matrix()[decisions]
    return a

def diagnostics(grids):
    names=['xz'+str(i) for i in rt.BASE]+['xga159','xgd523','xga2281']
    diag={tag:[j] for j,tag in enumerate(names)}
    diag['width_only']=list(range(rt.NCTRL,rt.FIRST))
    new=list(range(rt.FIRST,len(MENU)))
    diag['new']=new
    for name,axis,count in [('cost',0,5),('ridge',1,2),('anchor',2,2),('direction',6,3),('width',7,2)]:
        for k in range(count):diag[name+str(k)]=[i for i in new if MENU[i][axis]==k]
    diag['external']=[i for i in new if MENU[i][0]>=2]
    diag['local']=[i for i in new if MENU[i][0]<2]
    totals=[a.sum(axis=0,dtype=np.int64).tolist() for a in grids.values()]
    def f1(v,j):return F(2*v[j],2*v[j]+v[j+1]+v[j+2])
    def response(v):return f1(v,16)
    def strict(v):return f1(v,8)
    def fpr(v,j):return F(v[j+1],v[j+1]+v[j+3])
    def improves(i,t):
        old=t[8+MENU[i][2]];v=t[i]
        return (response(v)>response(old) and strict(v)>strict(old)
                and all(fpr(v,j)<=fpr(old,j) for j in (12,16,20)))
    ok=[i for i in new if all(fpr(t[i],16)<=F(3,10) for t in totals)]
    scores={i:min(response(t[i]) for t in totals) for i in ok}
    both=[i for i in ok if scores[i]>=F(13,20)]
    improved=[i for i in new if all(improves(i,t) for t in totals)]
    if both:diag['M3_M5']=both
    if improved:diag['strict_answer_control']=improved
    if ok:
        highest=max(scores.values())
        diag['answer_max']=[i for i in ok if scores[i]==highest]
    stats=dict(target_joint=len(both),strict_and_answer_count=len(improved),under_answer_fpr=len(ok),
               max_worst_answer_f1=str(highest) if ok else None)
    return diag,stats

def verify_grid():
    count=0
    for initial,sub,possible in itertools.product((True,False),repeat=3):
        cases=[(0.,0.),(.6,-.7),(-.625,.2),(1.5,1.5),(-1.5,-1.5)]*2
        pos=[((((),((0,0),)),(((1,1),),((1,2),)))) for _ in cases]
        profile=[(((),)*11,(initial,sub),possible,(0.,-.06),cases,pos)]
        for op in [('keep',),('clear',),('add',2,4)]:
            seen={}
            grid(profile,op,lambda p:seen.setdefault(p,len(seen)),inspect=True)
            count+=len(MENU)
    return count
