"""Development diagnostic. Run in an empty, isolated interpreter per pair."""
import sys,os,re,ast,time,statistics,json,hashlib
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from pairs66 import pairs, checks

def stable(x):
    x['meta'].pop('elapsed_ms')
    return hashlib.sha256(json.dumps(x,sort_keys=True,ensure_ascii=True,allow_nan=False).encode('ascii')).hexdigest()
def modules():
    return sorted(k for k in sys.modules if k=='spanver' or k.startswith('spanver.'))

def worker():
    root,mode,num=sys.argv[1:]
    assert Path.cwd()==HERE and root in ('../origin','candidate')
    assert sys.flags.isolated and sys.flags.dont_write_bytecode and sys.flags.no_site and sys.flags.utf8_mode
    assert (mode=='import')==('importtime' in sys._xoptions)
    sys.path.insert(0,str((HERE/root).resolve()))
    from spanver.module import verify as imported_for_parity
    assert modules()==['spanver','spanver.locate','spanver.module','spanver.types']
    r=dict(mode=mode,root=root,index=int(num),python=sys.version.split()[0],preloaded=modules())
    if mode=='checks':
        from spanver.product import verify
        from spanver.evidence34 import iter_tokens, _active65, alignment_scope, fast_features, fast_route, dense
        matrix=checks()
        results=[]
        for i in [*range(len(matrix)),*reversed(range(len(matrix)))]:
            a,d=matrix[i]
            if i in range(38,44):
                try:
                    v=verify(a,d)
                except (ValueError,OverflowError) as err:
                    results.append([i,type(err).__name__,str(err)])
                    continue
                raise AssertionError('invalid input accepted')
            v=verify(a,d)
            assert _active65.get() is None
            assert len(v['spans'])==v['meta']['n_spans']
            assert v['meta']['tokens']==len(a.split())
            digest=stable(v)
            with alignment_scope(a,d):
                detail=list(iter_tokens(a,d))
                features=fast_features(a,d) if (len(a)<=3500 and len(d)<=24000 and fast_route(a,d) and not dense(a,d)) else None
            assert _active65.get() is None
            results.append([i,digest,hashlib.sha256(repr([detail,features]).encode('utf8')).hexdigest()])
        r['checks']=results
        print(json.dumps(r,ensure_ascii=True))
        return
    a,d=pairs()[int(num)]
    if mode=='profile':
        import cProfile
        pro=cProfile.Profile()
        pro.enable()
    sys.stderr.write('W66_START\n')
    started=time.perf_counter()
    from spanver.product import verify
    first=verify(a,d,backend='compact')
    cold=time.perf_counter()-started
    if mode=='profile':
        pro.disable()
    sys.stderr.write('W66_END\n')
    r.update(cold_ms=1000*cold,ms=first['meta']['elapsed_ms'],loaded=modules(),spans=len(first['spans']),path=first['meta']['path'],sha=stable(first))
    warm=[]
    for _ in range(3):
        started=time.perf_counter()
        value=verify(a,d,backend='compact')
        warm.append(1000*(time.perf_counter()-started))
        assert stable(value)==r['sha']
    r.update(warm=warm,median=statistics.median(warm))
    if mode=='profile':
        rows=[]
        for item in pro.getstats():
            c=item.code
            label=c if isinstance(c,str) else f'{Path(c.co_filename).name}:{c.co_firstlineno}:{c.co_name}'
            rows.append([label,item.callcount,1000*item.totaltime,1000*item.inlinetime])
        r['profile']=sorted(rows,key=lambda x:-x[3])
    print(json.dumps(r,ensure_ascii=True))

if __name__=='__main__': worker()