"""Runtime-only copy of the pinned CPU dependencies. Never modifies the inputs."""
from delivery63 import *
import shutil
from spanver.model_features import weights_sha
CONF='de8a80ed665a76912f515798e013e90059ac429872e92ef01bed81356c0ff11a'
REF=RUN/'optional'
CONTROL='Y-18331'
def form():
    assert plan('optional')==CONF
    accel=Path(os.environ['BDEPS63']).resolve()
    main=accel/'packages'
    extra=Path(os.environ['LIB62'])/'pythonlibLocal'
    weights=Path(os.environ['BERT63'])
    target=accel/'runtime'
    assert weights_sha(weights)=='0c9bc782f0395f436c3de02adf16e91db3d2ae4240831b1bcf59af3f62862cf0'
    included={}
    total=library=excluded=source=0
    breakdown={'training':0,'shared':0}
    for name,base in [('training',main),('shared',extra)]:
        for p in sorted(base.rglob('*')):
            if not p.is_file():continue
            rel=p.relative_to(base)
            if name=='shared' and rel.parts[0].split('-')[0] not in ('numpy','numpy.libs','colorama','packaging'):continue
            n=p.stat().st_size
            source+=n
            if p.suffix.lower()=='.lib':
                library+=n
                breakdown[name]+=n
                continue
            if rel.parts[0]=='bin' or '__pycache__' in rel.parts:
                excluded+=n
                continue
            assert not p.is_symlink()
            q=target/rel
            assert target.resolve() in q.resolve().parents and not q.is_symlink()
            path=rel.as_posix()
            assert path not in included
            h=sha(p)
            if not q.exists():
                q.parent.mkdir(exist_ok=True,parents=True)
                with p.open('rb') as src,q.open('xb') as dst:shutil.copyfileobj(src,dst)
            assert q.stat().st_size==n and sha(q)==h
            included[path]=[n,h]
            total+=n
    assert total+library+excluded==source
    assert breakdown=={'training':859703748,'shared':393724} and sum(breakdown.values())==library
    paths={p.relative_to(target).as_posix() for p in target.rglob('*') if p.is_file()}
    assert paths==set(included)
    files={p.name:[p.stat().st_size,sha(p)] for p in weights.iterdir() if p.is_file()}
    meta=lock(REF/'files.json',dict(utc=now(),runtime=included,model=files))
    meta=lock(REF/'runtime.json',dict(utc=now(),plan=CONF,original_library_bytes=source,static_libs=library,excluded_libs_by_source=breakdown,
        tools=excluded,deployed_bytes=total,count=len(included),model_bytes=sum(n for n,_ in files.values()),files=sha(REF/'files.json'),
        sha256=sha(Path(__file__)),worker=sha(CODE/'optworker63.py')))
    print('verified',total,meta['model_bytes'],len(included),now(),flush=True)
    return target,weights,meta
def check(folder,title,pins):
    target,weights,meta=pins
    path=REF/(title+'.json')
    if path.exists():return read(path)
    cmd=[sys.executable,'-I','-B','-S','-X','utf8',str(CODE/'optworker63.py'),str(folder),str(target),str(weights)]
    job=subprocess.run(cmd,env=env_clean(),cwd=folder,capture_output=True,timeout=1200)
    if job.returncode:raise RuntimeError(job.stderr.decode('utf8','replace')[-1600:])
    result=json.loads(job.stdout)
    n=sum(p.stat().st_size for p in folder.rglob('*') if p.is_file())
    total=n+meta['deployed_bytes']+meta['model_bytes']
    return lock(path,dict(utc=now(),name=title,worker=sha(CODE/'optworker63.py'),result=result,
          app=n,total=total,under_1500_MB=total<=1500000000,runtime=sha(REF/'runtime.json')))
if __name__=='__main__':
    inputs=form()
    item=catalog('Y')[0]
    assert item['name']==CONTROL
    print(check(unpacked(item),'engineering',inputs),flush=True)
