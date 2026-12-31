"""One-shot differential execution, no timing or real inputs."""
from pathlib import Path
import os,sys,datetime,json,subprocess,hashlib
H=Path(__file__).resolve().parent;W=H.parents[1]
A=W/'runtime/light47/retry/L47/plugin/XGP-196/L47/standard/app'
Z=A.parent/'spanver-0.4.1.zip'
assert __debug__ and sys.flags.no_site and sys.flags.isolated and sys.dont_write_bytecode
assert H==Path(os.environ['WORK64'])/'runtime/hot50' and H==H.resolve()
def h(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def js(p):return json.loads(p.read_bytes())
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def check():
    r=js(H/'registration.json')
    assert r['plan']==h(H/'plan.md')=='87e2f7eeeed243c32b36d345db0891f8e214442106d09d5270b3272aab470cc7'
    assert h(Z)=='da6ca4edafdcfb65a63e3aa4e7e582a2000851978a3dd2565b2eb0bceff8fd1e'
    import zipfile
    with zipfile.ZipFile(Z) as bundle:
        assert len(bundle.namelist())==86 and len(set(bundle.namelist()))==86
        for name in bundle.namelist():assert (A/name).read_bytes()==bundle.read(name)
    v={'3.10.11':Path(os.environ['PY10']),'3.12.14':Path(sys.executable)}
    assert [h(p) for p in v.values()]==['3cce33d75d6fdae4e004d0bdf149320b3147482a9caf370079dcb9c191a1b260','c42d93504af87179011bdf7cbd81a1fd1e834ce8df36e49e34f12148e32c368d']
    inputs=[Z,H/'plan.md',H/'registration.json',H/'change50.py',Path(__file__).resolve(),H/'probe50.py',
     W/'qualification/speed47/probe47.py',W/'runtime/light48/reference/product.py',W/'runtime/light48/reference/plugin64.py']
    return {p.relative_to(W).as_posix():h(p) for p in inputs},v
def save(p,result):
    with p.open('xb') as f:f.write((json.dumps(result,sort_keys=True,ensure_ascii=False,indent=2)+'\n').encode())
    return h(p)
def run():
    pins,vs=check()
    out=H/'check01'
    out.mkdir()
    begin=save(out/'start.json',dict(utc=now(),files=pins,synthetic=True,train=False,validation=False))
    print('H50',begin,flush=True)
    tab={};files={}
    for abi,exe in vs.items():
        for mode in ('base','hot'):
            c=subprocess.run([str(exe),'-I','-B','-S','-X','utf8','-u',str(H/'probe50.py'),mode],capture_output=True,cwd=H,timeout=1100)
            if c.returncode:
                print(c.stderr.decode('utf8','replace')[-1100:],flush=True)
                save(out/'failure.json',dict(utc=now(),begin=begin,abi=abi,mode=mode,exit=c.returncode,error=c.stderr.decode('utf8','replace')[-2000:]))
                raise RuntimeError('Probe failed')
            payload=json.loads(c.stdout)
            f=out/(abi+'-'+mode+'.json')
            files[f.name]=save(f,payload)
            print(abi,mode,files[f.name],payload['counts'],flush=True)
            tab.setdefault(abi,payload)
            if tab[abi]!=payload:
                delta=[k for k in payload if tab[abi].get(k)!=payload[k]]
                print('Mismatch',abi,delta)
                save(out/'failure.json',dict(utc=now(),begin=begin,abi=abi,mode=mode,differences=delta))
                raise ValueError('Mismatch')
    assert check()==(pins,vs)
    assert all(h(out/name)==s for name,s in files.items())
    first,second=tab.values()
    assert first['answers']==second['answers']
    print('Validated',save(out/'complete.json',dict(start=begin,files=files,counts={v:r['counts'] for v,r in tab.items()},
        matched_per_interpreter=True,public_match=True,internal_differences=[k for k in first if first[k]!=second[k]],utc=now())))
if __name__=='__main__':run()
