"""Val-only admission of fixed, ordered changes. Exactly one policy is exposed to T and C."""
import argparse,json,hashlib
from pathlib import Path
from tools.cross23_meter import rows,read,dump,OUT,cache,Meter
from tools.steady24_measure import audit,FIELDS,fingerprint
from spanver.anchor26_policy import STEPS,describe,apply
LOCK=Path('tools/anchor26_lock.json')
def profiles(ds,bags,prior):
    scores=cache('25-shape')
    cov=cache('24-coverage')
    return [describe(ds[i]['model_output'],ds[i]['document_text'],z,scores[str((u,i))],cov[str((u,i))],prior)
            for k,i,u,z in bags]
def execute(ds,bags,cfg):
    return [apply(v,cfg['steps']) for v in profiles(ds,bags,cfg['prior'])]
def dev():
    lock=read(Path('tools/shape25_lock.json'))
    ds=rows();meter=Meter(ds)
    bags=[cache('24-state-'+t) for t in ['v','mirror']]
    assert all(sorted((k,i) for k,i,u,z in b)==[(k,i) for k in range(5) for i in range(551,701)] for b in bags)
    inputs=[profiles(ds,b,lock['prior']) for b in bags]
    log=[];steps=[]
    for key in [None,*STEPS]:
        trial=steps+([key] if key else [])
        ab=[meter.measure(b,[apply(v,trial) for v in seq])[0] for b,seq in zip(bags,inputs)]
        enough=all(t['valid'] and t['token']>=.53 and t['token_fpr']<=.245 for t in ab)
        current=min(t['span'] for t in ab)
        if not key:start=current
        ok=not key or enough and current>best and all(t['span']>=p['span'] for t,p in zip(ab,prev))
        if ok:best=current;prev=ab;steps=trial
        print(key,ok,[(d['raw'][:3],round(d['span'],4),round(d['token'],4),round(d['token_fpr'],4)) for d in ab],flush=True)
        log.append(dict(step=key,steps=trial,accepted=ok,val=ab[0],mirror=ab[1]))
    approved=best-start>=.01 and bool(steps)
    for p in ['spanver/anchor26_policy.py','tools/anchor26_measure.py']:
        lock['inputs'][p]=fingerprint(p)
    dump(OUT/'26-val.json',dict(history=log,admitted=approved,steps=steps))
    dump(LOCK,dict(version=26,protocol='5644687d766d86d8a09f8d04c4d30079eb9780d6',inputs=lock['inputs'],
           cfg=dict(prior=lock['prior'],steps=steps),admitted=approved))
    print('gate',approved,steps,flush=True)
def main():
    if not __debug__:raise RuntimeError('Assertions required')
    parser=argparse.ArgumentParser()
    modes=parser.add_mutually_exclusive_group(required=True)
    for name in ('measure','replay','final','check','dev'):
        modes.add_argument('--'+name,action='store_true')
    opts=parser.parse_args()
    if opts.dev:return dev()
    lock=read(LOCK)
    assert lock['admitted']
    assert all(fingerprint(f)==h for f,h in lock['inputs'].items())
    ds=rows();cfg=lock['cfg']
    results=OUT/'26-scores.json';coord=OUT/'26-coords.json'
    book=dict(lock=fingerprint(LOCK),columns=FIELDS)
    xy={}
    if opts.measure:
        if results.exists() or coord.exists():raise FileExistsError('Use --replay')
    else:
        expected=read(results);points=read(coord)
        assert book['lock']==expected['lock'] and expected['columns']==FIELDS
        if opts.final:
            assert expected['t']['qualified'] and expected['c']['qualified']
            if (OUT/'26-final.json').exists():raise FileExistsError('Use --replay')
    for tag in (['t'] if opts.final else ['t','c']):
        bags=cache('24-state-'+tag)
        pp=[points[tag][i] for _,i,_,_ in bags] if opts.check else execute(ds,bags,cfg)
        z,ordered=audit(ds,bags,pp,tag)
        if not opts.measure:assert z==expected[tag] and ordered==points[tag]
        book[tag]=z;xy[tag]=ordered
        print(tag,z['raw'],z['span'],z['token'],z['token_fpr'],z['qualified'],flush=True)
    if opts.measure:
        dump(results,book)
        coord.write_text(json.dumps(xy,separators=(',',':'))+'\n','utf8')
    if opts.final:
        book['matches_coords']=True
        book['coordinates_sha256']=hashlib.sha256(json.dumps(xy['t'],separators=(',',':')).encode()).hexdigest()
        dump(OUT/'26-final.json',book)
if __name__=='__main__':main()
