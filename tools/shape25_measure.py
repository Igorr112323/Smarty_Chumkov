"""Score the one fit specified before either set of figures. No selection code."""
import argparse,json,hashlib
from pathlib import Path
from tools.cross23_meter import rows,read,dump,OUT,cache,Meter
from tools.steady24_measure import audit,FIELDS,fingerprint
from spanver.steady24_policy import previous
from spanver.shape25_policy import select
LOCK=Path('tools/shape25_lock.json')
def execute(ds,bags,cfg):
    scores=cache('25-shape')
    return [select(ds[i]['model_output'],ds[i]['document_text'],z,scores[str((u,i))],cfg)
            for k,i,u,z in bags]
def dev(ds,cfg):
    audit_val={};meter=Meter(ds)
    for tag in ['v','mirror']:
        bags=cache('24-state-'+tag)
        assert sorted((k,i) for k,i,u,z in bags)==[(k,i) for k in range(5) for i in range(551,701)]
        baseline=[previous(z,cfg) for k,i,u,z in bags]
        new=execute(ds,bags,cfg)
        audit_val[tag]={}
        for name,pred in [('prior',baseline),('fixed',new)]:
            stats,_=meter.measure(bags,pred,True)
            audit_val[tag][name]=stats
            print(tag,name,stats['raw'][:3],stats['span'],stats['token'],stats['token_fpr'],flush=True)
    dump(OUT/'25-val.json',audit_val)
def main():
    if not __debug__:raise RuntimeError('Assertions required')
    parser=argparse.ArgumentParser()
    modes=parser.add_mutually_exclusive_group(required=True)
    for name in ('measure','replay','final','check','dev'):
        modes.add_argument('--'+name,action='store_true')
    opts=parser.parse_args()
    lock=read(LOCK)
    assert all(fingerprint(f)==h for f,h in lock['inputs'].items())
    ds=rows();cfg=lock['prior']
    if opts.dev:return dev(ds,cfg)
    results=OUT/'25-scores.json';coord=OUT/'25-coords.json'
    book=dict(lock=fingerprint(LOCK),columns=FIELDS)
    xy={}
    if opts.measure:
        if results.exists() or coord.exists():raise FileExistsError('Use --replay')
    else:
        expected=read(results);points=read(coord)
        assert book['lock']==expected['lock'] and expected['columns']==FIELDS
        if opts.final:
            assert expected['t']['qualified'] and expected['c']['qualified']
            if (OUT/'25-final.json').exists():raise FileExistsError('Use --replay')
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
        dump(OUT/'25-final.json',book)
if __name__=='__main__':main()
