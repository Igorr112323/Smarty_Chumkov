"""N53 local paired equality with captured failures. No timing or project data."""
from pathlib import Path
import sys,os,json,subprocess
N=Path(__file__).resolve().parent
sys.path.insert(0,str(N))
from pack53 import inputs,save,read,h,now,runtimes,W,T
def fixed():
    x=inputs()
    assert h(N/'ready01/complete.json')=='5ffbaf6db0743076c737889fd36af2b0133dc719ee8565c00e7b021b66f6f4ab'
    a=read(N/'ready01/complete.json')
    assert h(N/'ready01/start.json')==a['init'] and read(N/'ready01/start.json')['inputs']==x
    for g,info in a['files'].items():
        app=N/'ready01'/g/'app'
        assert {f.relative_to(app).as_posix():h(f)for f in app.rglob('*')if f.is_file()}==info
    for p in [N/'ready01/complete.json',N/'ready01/start.json',Path(__file__).resolve(),N/'probe53.py',
              T/'hot50/probe50.py',W/'qualification/speed47/probe47.py',T/'budget128.py']:
        x[p.relative_to(W).as_posix()]=h(p)
    return x
def verify(label):
    assert label.isalnum() and label.isascii()
    ids=fixed()
    out=N/label;out.mkdir()
    start=save(out/'start.json',dict(utc=now(),files=ids,synthetic=True))
    comparison={};files={}
    try:
        for version,exe in runtimes().items():
            for mode in ['base','native']:
                mark=version+'-'+mode
                job=subprocess.run([str(exe),'-I','-B','-S','-X','utf8','-u',str(N/'probe53.py'),mode],
                                    cwd=N/'ready01'/mode/'app',capture_output=True,timeout=900)
                if job.returncode:
                    msg=job.stderr.decode('utf8','replace')[-1500:]
                    print(msg);save(out/(mark+'-error.json'),dict(code=job.returncode,diagnosis=msg))
                    raise RuntimeError(mark+' failed')
                q=json.loads(job.stdout)
                files[mark+'.json']=save(out/(mark+'.json'),q)
                assert q['mode']==mode and q['abi']==version
                r=q['outcomes']
                same=comparison.setdefault(version,r)
                print(mark,r['counts'],q['execution'],flush=True)
                if r!=same:
                    different=[k for k,v in r.items() if v!=same[k]]
                    raise ValueError([version,different])
        assert fixed()==ids
        for file,k in files.items():assert h(out/file)==k
        x,y=comparison.values()
        print('Full identity per ABI',save(out/'complete.json',dict(utc=now(),start=start,files=files,paired=True,
            different_abi_fields=[k for k in x if x[k]!=y[k]],counts=x['counts'])))
    except Exception as e:
        print('Preserved',save(out/'failure.json',dict(utc=now(),initial=start,failure=repr(e))))
        raise
if __name__=='__main__':verify(sys.argv[1])
