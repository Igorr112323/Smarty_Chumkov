"""Immutable measurement: shared validation, folded aggregation, independent raw checks."""
from collections import Counter
import json,csv,hashlib,math
from pathlib import Path
from functools import lru_cache
from tools.swap_audit import rows,metrics,save,read,OUT,count
from spanver.swap_policy import overlap,details,options
from spanver.protocol_candidates import candidate_spans

def inputs(tag):
    for k,i,z,c,t,f,a in metrics(tag):
        f=list(map(tuple,f));a=list(map(tuple,a))
        details(z,c)
        yield (k,i,z,c,t,f,a,options(z,c,f))

def ratio(n,d):
    return n/d if d else 0.
def summarize(x):
    p=x[0]+x[1];g=x[0]+x[2]
    s=dict(raw=list(map(int,x)),P=int(p),need=int((g+p+3)//4))
    for j,name in ((0,'span'),(3,'token'),(7,'answer'),(11,'candidate')):
        s[name]=ratio(2*x[j],2*x[j]+x[j+1]+x[j+2])
        if j:
            s[name+'_fpr']=ratio(x[j+1],x[j+1]+x[j+3])
    s['valid']=bool(s['token_fpr']<=.35 and s['answer_fpr']<=.40 and s['candidate_fpr']<=.40 and
               min(s['token'],s['answer'])>=.5)
    return s

def utility(d):
    return (d['span'],-d['raw'][1],d['raw'][0],-d['token_fpr'])

class Meter:
    def __init__(self,samples):
        self.rows=samples
        self.cells={}
    @lru_cache(None)
    def one(self,i,edges):
        r=self.rows[i]
        v,pairs=count(r,edges)
        if i not in self.cells:
            g=[(s['start'],s['end']) for s in r['spans']]
            grid={(l,h) for l,h,_ in candidate_spans(r['model_output'])}
            self.cells[i]=(grid,{e for e in grid if any(overlap(e,y)>=.50 for y in g)})
        grid,pos=self.cells[i]
        live=set(edges)
        assert len(live)==len(edges)
        a=len(live&pos);b=len(live&grid)-a
        return tuple(v+[a,b,len(pos)-a,len(grid)-len(pos)-b,len(live-grid)]),pairs
    def measure(self,bags,pred,byfold=False):
        raw=[0]*16
        match=set()
        folds=[[0]*16 for k in range(5)]
        for (k,i,*_),out in zip(bags,pred,strict=True):
            costs,ids=self.one(i,tuple(map(tuple,out)))
            raw=[x+y for x,y in zip(raw,costs)]
            if byfold:
                folds[k]=[x+y for x,y in zip(folds[k],costs)]
            match.update((k,i,j) for j in ids)
        d=summarize(raw)
        if byfold:
            d['folds']=folds
        return d,match

def check(tag,bags,meter,fn):
    key=5 if fn=='f' else 6
    m,h=meter.measure(bags,[s[key] for s in bags],True)
    if tag=='t':
        control=read(OUT/('prec-sixth-final.json' if fn=='f' else 'prec-final.json'))['results'][
                           'cost-long' if fn=='f' else 'precision']
        assert [v[:15] for v in m['folds']]==control['folds']
        assert len({b[1] for b in bags})==551 and m['raw'][0]+m['raw'][2]==213
    return m,h

def compare(m,hit,base):
    d,h=base
    return dict(m,recovered=len(hit-h),lost=len(h-hit),delta_fp=m['raw'][1]-d['raw'][1],
                step=bool(m['raw'][0]>d['raw'][0] and m['raw'][1]<=d['raw'][1]))

def lockfile(name):
    return Path('tools/swap_'+name+'_lock.json')
def freeze(name,base,winners,chosen,log):
    lock=dict(control=base[0],chosen=chosen,validation=winners)
    lockfile(name).write_text(json.dumps(lock,indent=1,allow_nan=False)+'\n','utf8')
    with (OUT/f'21-{name}-search.csv').open('w',encoding='utf8',newline='') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(['method','cfg','span','token_fpr','eligible','recovered','lost','tp','fp','fn',
        't_tp','t_fp','t_fn','t_tn','a_tp','a_fp','a_fn','a_tn','c_tp','c_fp','c_fn','c_tn','outside'])
        for n,r in log:
            w.writerow([n,json.dumps(r['cfg'],separators=(',',':')),r['span'],r['token_fpr'],
                        int(r['valid']),r['recovered'],r['lost'],*r['raw']])
    print(name,chosen,len(log),len(winners),flush=True)

def final(name,bags,meter,apply):
    lock=read(lockfile(name))
    baseline=check('t',bags,meter,'f')
    check('t',bags,meter,'a')
    reports={};saved={}
    for n,entry in lock['validation'].items():
        output=apply(entry['cfg'])
        m,h=meter.measure(bags,output,True)
        v=compare(m,h,baseline)
        reports[n]=v
        saved[n]=[p for i,p in sorted((b[1],o) for b,o in zip(bags,output,strict=True))]
        print(n,*v['raw'][:3],round(v['span'],4),round(v['token_fpr'],4),flush=True)
    save(name+'-final',dict(hash=hashlib.sha256(lockfile(name).read_text('utf8').encode()).hexdigest(),
        baseline=baseline[0],chosen=lock['chosen'],results=reports))
    (OUT/('21-'+name+'-coords.json')).write_text(json.dumps(saved,separators=(',',':'))+'\n','utf8')
