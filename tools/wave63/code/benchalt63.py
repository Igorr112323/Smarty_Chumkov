"""Historical rule53 postprocessor and optional backends. Only generated timing inputs."""
import sys,os,time,json,statistics,hashlib,importlib.util
from pathlib import Path
def guard(event,args):
    if event in ('socket.connect','socket.getaddrinfo','socket.sendto'):raise PermissionError('offline benchmark')
def worker():
    root=Path.cwd().resolve()
    project=Path(sys.argv[1]).resolve()
    na,nd=map(int,sys.argv[2:4])
    family,mode=sys.argv[4:6]
    assert family in ('protocol','varied') and mode in ('rule53','lexical','model')
    assert sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode
    sys.path.insert(0,str(root))
    if mode=='model':
        sys.addaudithook(guard)
        sys.path.insert(1,sys.argv[6])
        weights=sys.argv[7]
    from spanver import module
    assert Path(module.__file__).resolve().parent==root/'spanver'
    file=project/'tools/wave62/bench_worker62.py'
    spec=importlib.util.spec_from_file_location('standard_fixtures',file)
    base=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(base)
    if family=='protocol':
        fixture=base.fixture_functions()
        a,d=fixture(na),fixture(nd)
    else:
        a,d=base.varied(na,True),base.varied(nd,False)
    assert len(a)==na and len(d)==nd
    if mode=='rule53':
        # The external rule module is part of the first-call time.
        sys.path.insert(1,str(project))
    start=time.perf_counter()
    from spanver.product import verify
    if mode=='rule53':
        from tools.rule53 import transform
        def predict():
            r=verify(a,d,backend='compact')
            r['spans']=transform(r['spans'],a,d)
            return r
    elif mode=='model':
        def predict():return verify(a,d,backend='model',weights=weights)
    else:
        def predict():return verify(a,d,backend='lexical')
    first=predict()
    cold=time.perf_counter()-start
    samples=[]
    for _ in range(1 if max(na,nd)==2000000 else 5):
        start=time.perf_counter()
        val=predict()
        samples.append(time.perf_counter()-start)
        assert val['spans']==first['spans'] and val['ai_share']==first['ai_share']
    assert 0<=first['answer_risk']<=1 and 0<=first['ai_share']<=1
    if mode=='model':
        assert first['meta']['backend']=='ensemble' and first['meta']['weights_key']=='0c9bc782f0395f43'
    print(json.dumps(dict(cold_seconds=cold,samples_seconds=samples,median_seconds=statistics.median(samples),
        max_seconds=max(samples),runs=len(samples),spans=len(first['spans']),method=mode,
        path=first['meta'].get('method',first['meta'].get('backend')),version=sys.version,
        answer_sha256=hashlib.sha256(a.encode()).hexdigest(),document_sha256=hashlib.sha256(d.encode()).hexdigest()),
        allow_nan=False))
if __name__=='__main__':worker()
