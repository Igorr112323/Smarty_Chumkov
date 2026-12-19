"""Explore the full line segment and threshold sweeps. External curves are read-only diagnostics."""
import argparse,csv,gzip,json
from collections import defaultdict
from tools.swap_eval import (Meter,rows,inputs,compare,utility,freeze,check,final,OUT,
                             summarize,save,read,lockfile)
from spanver.swap_curve import proposal,decode
from spanver.swap_guard import decorate
MODES=('mix','length','clean','unanimous','evidence','budget','corroborate')
def bags_for(meter,part):
    bags=list(inputs(part))
    for k,i,z,c,*_ in bags:
        decorate(meter.rows[i]['model_output'],c)
    return bags

def props(bags,mode,w):
    return [proposal(z,c,f,o,mode,w) for k,i,z,c,t,f,a,o in bags]

def emit(bags,scores,cut):
    return [decode(b[5],s,cut[b[0]] if isinstance(cut,list) else cut)
            for b,s in zip(bags,scores,strict=True)]

def steps(meter,bags,scores):
    """Exact score ties move together. Invariant: a cut equal to score accepts the entire tie."""
    base=[0]*16
    blocks=defaultdict(lambda:[0]*16)
    for b,s in zip(bags,scores,strict=True):
        ix=b[1]
        old=meter.one(ix,tuple(b[5]) if s is None else ())[0]
        for j,n in enumerate(old):
            base[j]+=n
        if s is not None:
            v=meter.one(ix,(s[1],))[0]
            event=blocks[s[0]]
            for j in range(16):
                event[j]+=v[j]-old[j]
    yield 10.,summarize(base)
    for t,d in sorted(blocks.items(),reverse=True):
        base=[u+v for u,v in zip(base,d)]
        yield t,summarize(base)

def points(cells):
    # Exact breakpoints of each pair of affine rankings and all acceptance margins.
    points={0.,1.}
    def one(left,right):
        if left!=right:
            x=left/(left-right)
            if 0.<x<1.:
                points.add(x)
    for j,r in enumerate(cells):
        one(r['margin'],r['other'])
        for s in cells[:j]:
            one(r['rank0']-s['rank0'],r['other']-s['other'])
    return sorted(points)
def continuous(meter,bags):
    """Visit both equality and open intervals. Retain changes, discard constant repeats."""
    events=defaultdict(lambda:[0]*16)
    events[(0.,0)];events[(1.,0)]
    for b in bags:
        k,i,z,c,t,f,a,o=b
        prev=None
        prev_raw=[0]*16
        xs=points(c) if z['direct'] is None else [0.,1.]
        for j,left in enumerate(xs):
            for side in ([0,1] if j<len(xs)-1 else [0]):
                w=left if side==0 else .5*(xs[j+1]+left)
                out=decode(f,proposal(z,c,f,o,'mix',w),0.)
                if out==prev:
                    continue
                cost=meter.one(i,tuple(out))[0]
                d=events[(left,side)]
                for idx in range(16):
                    d[idx]+=cost[idx]-prev_raw[idx]
                prev=out;prev_raw=cost
    points_sorted=sorted(events)
    raw=[0]*16
    for j,(x,s) in enumerate(points_sorted):
        raw=[v+u for v,u in zip(raw,events[(x,s)])]
        w=x if s==0 else .5*(points_sorted[j+1][0]+x)
        yield x,s,w,summarize(raw)

HEAD='mode lambda threshold edge side span_F1 token_FPR token_F1 answer_F1 answer_FPR candidate_FPR valid TP FP FN tTP tFP tFN tTN aTP aFP aFN aTN cTP cFP cFN cTN outside'.split()
def numbers(mode,w,t,m,left='',side=''):
    return [mode,w,t,left,side,*[m[k] for k in ('span','token_fpr','token','answer','answer_fpr',
          'candidate_fpr')],int(m['valid']),*m['raw']]

def study(meter,bags,tag):
    dev=tag=='v'
    base=check(tag,bags,meter,'f')
    ending=check(tag,bags,meter,'a')
    best={};sizes=defaultdict(int);front={}
    def capture(n,cfg,m):
        sizes[n]+=1
        key=int(m['raw'][4])
        if key not in front or utility(m)>utility(front[key][1]):
            front[key]=(cfg,m)
        if not m['valid']:
            return
        for name in [n,'overall']+(['strict'] if m['raw'][0]>base[0]['raw'][0] and m['raw'][1]<=base[0]['raw'][1] else [])+(
              ['stable'] if m['token_fpr']<=.235 else []):
            if name not in best or utility(m)>utility(best[name]):
                best[name]=dict(m,cfg=cfg)
    with (OUT/f'21-line-{tag}.csv').open('w',encoding='utf8',newline='') as fh:
        f=csv.writer(fh,lineterminator='\n');f.writerow(HEAD)
        for x,s,w,m in continuous(meter,bags):
            if w==0.:
                assert m['raw']==base[0]['raw']
            if w==1.:
                assert m['raw']==ending[0]['raw']
            capture('line',dict(method='mix',w=w,t=0.),m)
            f.writerow(numbers('line',w,0.,m,x,s))
    with gzip.open(OUT/f'21-curve-{tag}.csv.gz','wt',compresslevel=2,encoding='utf8',newline='') as fh:
        f=csv.writer(fh,lineterminator='\n');f.writerow(HEAD)
        for mode in MODES:
            for w in ([i/40 for i in range(41)] if mode=='mix' else [i/10 for i in range(11)]):
                values=props(bags,mode,w)
                for t,m in steps(meter,bags,values):
                    capture(mode,dict(method=mode,w=w,t=t),m)
                    f.writerow(numbers(mode,w,t,m))
            print(mode,sizes[mode],flush=True)
    with (OUT/f'21-pareto-{tag}.csv').open('w',encoding='utf8',newline='') as fh:
        f=csv.writer(fh,lineterminator='\n');f.writerow(HEAD)
        previous=-1.
        for key,(cfg,m) in sorted(front.items()):
            if m['span']>previous:
                f.writerow(numbers(cfg['method'],cfg['w'],cfg['t'],m))
                previous=m['span']
    for key,r in list(best.items()):
        cfg=r['cfg']
        pred=emit(bags,props(bags,cfg['method'],cfg['w']),cfg['t'])
        mm,ids=meter.measure(bags,pred)
        assert mm['raw']==r['raw'], (key,cfg,mm['raw'],r['raw'])
        best[key]=dict(compare(mm,ids,base),cfg=cfg)
    if dev:
        freeze('curve',base,best,'overall',list(best.items()))
        save('val-grid',dict(sizes=sizes))
    else:
        save('diagnostic-only',dict(sizes=sizes,descriptive_maxima=best))

def run(outer):
    meter=Meter(rows())
    tag='t' if outer else 'v'
    bags=bags_for(meter,tag)
    if outer:
        def apply(cfg):
            return emit(bags,props(bags,cfg['method'],cfg['w']),cfg['t'])
        final('curve',bags,meter,apply)
    study(meter,bags,tag)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--final',action='store_true')
    run(p.parse_args().final)
