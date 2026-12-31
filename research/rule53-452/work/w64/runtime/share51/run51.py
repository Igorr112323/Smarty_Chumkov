"""One-shot differential execution, no timing or real inputs."""
from pathlib import Path
import os,sys,datetime,json,subprocess,hashlib
H=Path(__file__).resolve().parent;W=H.parents[1]
A=W/'runtime/light47/retry/L47/plugin/XGP-196/L47/standard/app'
Z=A.parent/'spanver-0.4.1.zip'
assert __debug__ and sys.flags.no_site and sys.flags.isolated and sys.dont_write_bytecode
assert H==Path(os.environ['WORK64'])/'runtime/share51' and H==H.resolve()
def h(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def js(p):return json.loads(p.read_bytes())
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def shas(*ps):return [h(p) for p in ps]
def check():
    r=js(H/'registration.json')
    assert r['plan']==h(H/'plan.md')=='d39aff6650116ad3ac4a4e4471746475e6c829adae191da6b65ba1cfa1f3ecb3'
    assert h(Z)=='da6ca4edafdcfb65a63e3aa4e7e582a2000851978a3dd2565b2eb0bceff8fd1e'
    import zipfile
    with zipfile.ZipFile(Z) as bundle:
        assert len(bundle.namelist())==86 and len(set(bundle.namelist()))==86
        for name in bundle.namelist():assert (A/name).read_bytes()==bundle.read(name)
    v={'3.10.11':Path(os.environ['PY10']),'3.12.14':Path(sys.executable)}
    assert [h(p) for p in v.values()]==['3cce33d75d6fdae4e004d0bdf149320b3147482a9caf370079dcb9c191a1b260','c42d93504af87179011bdf7cbd81a1fd1e834ce8df36e49e34f12148e32c368d']
    assert shas(H/'audit51.py',H/'source01/3.10.11.json',H/'source01/3.12.14.json',W/'runtime/hot50/probe50.py',W/'qualification/speed47/probe47.py')==[
      'f53516e1e877269b068f4604e70b159923f0784bb9d9d525b411bd91e58eb273',
      '7d4c8ed1143fec2e6c40329ae86075edd7568e773640b93e2098f286d45da275',
      '955106243a0a8bf8d655c9dd6384c13cba0189ff6a34d794bac9fb6a5fd17abb',
      'f0de4688b0ad776160411922bae7af0b35340a993854734c760271d032cebd88',
      '76ccc92da5db16db419824da4dda60a2ae24dd5493a0b3f9caff7121114e4f0a']
    inputs=[Z,H/'audit51.py',H/'source01/3.10.11.json',H/'source01/3.12.14.json',W/'runtime/hot50/probe50.py',H/'plan.md',H/'registration.json',H/'share51.py',Path(__file__).resolve(),H/'probe51.py',
     W/'qualification/speed47/probe47.py',A/'spanver/product.py',A/'spanver/entry63.py']
    return {p.relative_to(W).as_posix():h(p) for p in inputs},v
def save(p,result):
    with p.open('xb') as f:f.write((json.dumps(result,sort_keys=True,ensure_ascii=False,indent=2)+'\n').encode())
    return h(p)
def run():
    pins,vs=check()
    out=H/'check01'
    out.mkdir()
    begin=save(out/'start.json',dict(utc=now(),files=pins,synthetic=True,train=False,validation=False))
    print('S51',begin,flush=True)
    tab={};files={}
    for abi,exe in vs.items():
        for mode in ('base','full','route'):
            c=subprocess.run([str(exe),'-I','-B','-S','-X','utf8','-u',str(H/'probe51.py'),mode],capture_output=True,cwd=H,timeout=1100)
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
