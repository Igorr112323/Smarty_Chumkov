"""One precommitted policy, two calibration rotations, independent count from coordinates."""
import argparse,json,hashlib
import numpy as np
from tools.steady24_freeze import execute,LOCK,fingerprint
from tools.cross23_meter import counts,evaluate_one,assign,components,rows,store,read,dump,OUT,cache,Meter

FIELDS='spanTP spanFP spanFN tokenTP tokenFP tokenFN tokenTN answerTP answerFP answerFN answerTN gridTP gridFP gridFN gridTN outside'.split()
def audit(ds,bags,pp,tag):
    split=read(OUT/'22-split.json')
    docgroups=components(ds[:551])
    roles={i:k for k,i,_,_ in bags}
    assert len(docgroups)==533 and len(bags)==551 and sorted(roles)==list(range(551))
    assert all(len({roles[i] for i in g})==1 for g in docgroups)
    for k,block in enumerate(split):
        assert sorted(block['train']+block['c']+block['t'])==list(range(551))
        assert sorted(i for i in roles if roles[i]==k)==sorted(block[tag])
    stats,hits=Meter(ds).measure(bags,pp,True)
    matrix=np.zeros((5,len(FIELDS)),int)
    order=[None]*551
    found=set()
    for (k,i,u,_),q in zip(bags,pp,strict=True):
        assert u==(k+(tag=='c'))%5 and i in split[u]['t']
        a=ds[i]['model_output']
        assert all(0<=l<=h<len(a) for l,h in q) and len(set(map(tuple,q)))==len(q)
        assert all(y<b for (_,y),(b,_) in zip(sorted(q),sorted(q)[1:]))
        pred=[dict(start=int(l),end=int(h)) for l,h in q]
        order[i]=[[p['start'],p['end']] for p in pred]
        extra,outside,_=evaluate_one(ds[i],pred)
        matrix[k]+=counts(ds[i],pred)+extra.tolist()+[outside]
        found.update((k,i,j) for j in assign(pred,ds[i]['spans']))
    assert len(hits)==len(found)==stats['raw'][0]
    assert stats['folds']==matrix.tolist() and stats['raw']==matrix.sum(axis=0).tolist()
    tp,fp,fn=stats['raw'][:3]
    assert tp+fn==213 and stats['span']==2*tp/(2*tp+fp+fn)
    stats.update(qualified=bool(stats['valid'] and stats['span']>=.5),
                 pairs=[len(b[tag]) for b in split],groups=len(docgroups))
    return stats,order
def main():
    if not __debug__:raise RuntimeError('Assertions required')
    parser=argparse.ArgumentParser()
    modes=parser.add_mutually_exclusive_group(required=True)
    for name in ('measure','replay','final','check'):
        modes.add_argument('--'+name,action='store_true')
    opts=parser.parse_args()
    lock=read(LOCK)
    assert all(fingerprint(f)==h for f,h in lock['inputs'].items())
    ds=rows();cfg=lock['chosen']['cfg']
    results=OUT/'24-scores.json';coord=OUT/'24-coords.json'
    book=dict(lock=fingerprint(LOCK),columns=FIELDS)
    xy={}
    if opts.measure:
        if results.exists() or coord.exists():raise FileExistsError('Use --replay')
        from tools.steady24_inputs import build
    else:
        expected=read(results);points=read(coord)
        assert book['lock']==expected['lock'] and expected['columns']==FIELDS
        if opts.final:
            assert expected['t']['qualified'] and expected['c']['qualified']
            if (OUT/'24-final.json').exists():raise FileExistsError('Use --replay')
    for tag in (['t'] if opts.final else ['t','c']):
        if opts.measure:
            bags=build(tag)
            store('24-state-'+tag,bags)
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
        dump(OUT/'24-final.json',book)
if __name__=='__main__':main()
