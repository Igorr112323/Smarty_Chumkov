"""Diagnostic over already locked scores. Never returns a threshold or a prediction policy."""
from collections import defaultdict
import numpy as np
from tools.veto28_select import rows,cache,OUT,read,dump,Meter,Path,summarize
from tools import veto28_select,clean29_select,proof30_select

def make(m,data):
    bags,pp,rr=data
    raw=m.measure(bags,pp)[0]['raw']
    options=[];total=0
    for (_,i,_,z),p,s in zip(bags,pp,rr,strict=True):
        if not p:continue
        clean=not m.rows[i]['spans']
        if clean:total+=len(p)
        if not s:continue
        cur=m.one(i,tuple(map(tuple,p)))[0];empty=m.one(i,())[0]
        options.append((s,np.array(empty)-np.array(cur),len(p) if clean else 0))
    return np.asarray(raw),options,total
def diagnose(items,name):
    jumps=defaultdict(list)
    for k,(_,opts,_) in enumerate(items):
        for r,v,c in opts:jumps[r[name]].append((k,v,c))
    initial=np.stack([a for a,o,c in items])
    current=initial.copy();removed=[0,0]
    result={t:dict(clean0=0,clean5=0,net=0,net_tokens=0,possible=False,all_limits=False,
                   at_half_min_lost=None) for t in ('t','c')}
    passed=valid=0
    for step in sorted(jumps):
        for j,v,n in jumps[step]:
            current[j]+=v;removed[j]+=n
        ok=[];good=[]
        for k,t in enumerate(['t','c']):
            p=result[t];q=current[k];delta=initial[k]-q
            lost=int(delta[0])
            if not lost:p['clean0']=max(p['clean0'],removed[k])
            if lost<=5:p['clean5']=max(p['clean5'],removed[k])
            if 2*removed[k]>=items[k][2] and p['at_half_min_lost'] is None:p['at_half_min_lost']=lost
            p['net']=max(p['net'],int(delta[1]-3*delta[0]))
            p['net_tokens']=max(p['net_tokens'],int(delta[4]-3*delta[3]))
            z=summarize(q.tolist())
            ok.append(z['span']>=.5);good.append(ok[-1] and z['valid'])
            p['possible']|=ok[-1];p['all_limits']|=good[-1]
        passed+=int(all(ok));valid+=int(all(good))
    return dict(cuts=len(jumps),both_span=passed,both_all=valid,**result)
def main():
    ds=rows();meter=Meter(ds);prior=read(Path('tools/shape25_lock.json'))['prior']
    output={}
    base=read(OUT/'25-scores.json')
    for series,source in [(28,veto28_select),(29,clean29_select),(30,proof30_select)]:
        inputs=[make(meter,source.material(ds,t,prior)) for t in ['t','c']]
        assert all(d[0].tolist()==base[t]['raw'] for d,t in zip(inputs,['t','c']))
        assert [j[2] for j in inputs]==[111,113]
        for name in source.METHODS:
            output[str(series)+'-'+name]=diagnose(inputs,name)
    overall=dict(methods=len(output),cuts=sum(x['cuts'] for x in output.values()),
                 possible=sum(x['both_span']>0 for x in output.values()),
                 all_limits=sum(x['both_all']>0 for x in output.values()))
    for t in ('t','c'):
        ch=[x[t] for x in output.values()]
        overall[t]={k:max(y[k] for y in ch) for k in ['clean0','clean5','net','net_tokens']}
        overall[t].update(min_loss_half=min(y['at_half_min_lost'] for y in ch if y['at_half_min_lost'] is not None),
                         possible=sum(y['possible'] for y in ch),all_limits=sum(y['all_limits'] for y in ch))
    dump(OUT/'30-bounds.json',dict(summary=overall,diagnostic=output))
    print(overall,flush=True)
if __name__=='__main__':main()
