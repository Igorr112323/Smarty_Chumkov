"""Helpers for locked val comparisons and external recalculation."""
import hashlib,json,math
from pathlib import Path
from tools.pivot_prepare import rows,cache,dump,read,OUT,Meter
from tools.swap_eval import utility
def path(name):
    return Path('tools/pivot_'+name+'_lock.json')
def view(tag):
    ds=rows(); raw=cache(tag); features=cache('features')
    return Meter(ds),[(k,i,p,*features[i]) for k,i,p in raw]
def metric(m,rows,out,folds=False):
    return m.measure(rows,out,folds)
def pair(m,bags,outer):
    base=[b[2]['base'] for b in bags]
    d,h=metric(m,bags,base,outer)
    assert d['raw'][:3]==([83,105,130] if outer else [81,108,164])
    return d,h
def evaluate(m,bags,ref,output,outer=False):
    d,h=metric(m,bags,output,outer)
    a,y=ref
    return dict(d,back=len(h-y),lost=len(y-h),tp_delta=d['raw'][0]-a['raw'][0],
                fp_delta=d['raw'][1]-a['raw'][1],strict=bool(d['valid'] and d['raw'][0]>=a['raw'][0] and d['raw'][1]<=a['raw'][1]))
def freeze(name,ref,plans,chosen):
    lock=dict(base=ref[0],plans=plans,chosen=chosen)
    dump(path(name),lock)
    print('validation',name,chosen,len(plans),flush=True)
    for key,p in plans.items():
        print(key,p['raw'][:3],round(p['span'],4),round(p['token_fpr'],4),flush=True)
def finish(name,m,bags,ref,apply):
    lock=read(path(name))
    results={};coords={}
    for label,q in lock['plans'].items():
        output=apply(q['cfg'])
        d=evaluate(m,bags,ref,output,True)
        coords[label]=[p for _,p in sorted((b[1],pp) for b,pp in zip(bags,output,strict=True))]
        assert len(coords[label])==551 and len({z[1] for z in bags})==551
        results[label]=d
        print(label,*d['raw'][:3],round(d['span'],5),round(d['token'],4),round(d['token_fpr'],4),d['valid'],flush=True)
    dump(OUT/f'22-{name}.json',dict(base=ref[0],results=results,chosen=lock['chosen'],
         lock=hashlib.sha256(path(name).read_text('utf8').encode()).hexdigest()))
    (OUT/f'22-{name}-coords.json').write_text(json.dumps(coords,separators=(',',':'))+'\n','utf8')
def best(store,keys,d,cfg):
    for key in keys:
        if key not in store or utility(d)>utility(store[key]):
            store[key]=dict(d,cfg=cfg)
