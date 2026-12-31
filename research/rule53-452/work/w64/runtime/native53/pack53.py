"""Build two new local unpacked engineering copies. Do not issue a ZIP."""
from pathlib import Path
import base64,sys,os,hashlib,datetime,json,subprocess,zipfile,zlib
N=Path(__file__).resolve().parent;W=N.parents[1];T=W/'runtime'
A=W/'runtime/light48/second/L48/full/XGP-196/L48/standard/app'
Z=A.parent/'spanver-0.4.1.zip'
K=N/'build01/first/native53.pyd'
S='spanver/product.py'
M='SHA256SUMS.txt'
P='spanver/native53.pyd'
assert N==Path(os.environ['WORK64'])/'runtime/native53' and N.drive=='F:' and N.resolve()==N
assert sys.flags.isolated and __debug__ and sys.flags.no_site and sys.dont_write_bytecode
def digest(b):return hashlib.sha256(b).hexdigest()
def h(p):return digest(p.read_bytes())
def read(p):return json.loads(p.read_bytes())
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def save(p,x):
    with p.open('xb') as f:f.write((json.dumps(x,ensure_ascii=False,sort_keys=True,indent=2)+'\n').encode())
    return h(p)
def runtimes():return {'3.10.11':Path(os.environ['PY10']),'3.12.14':Path(sys.executable)}
def inputs():
    assert h(K)=='2ac41caad37dd1cba221227c02bf3db7c8febb73c26eaf12083b4f56df6fc24b' and K.read_bytes()==(N/'build01/second/native53.pyd').read_bytes()
    full=N/'build01/complete.json'
    assert h(full)=='2eba91215ec7750eb1249e2765a53f8c5a81de9236c4c39533c92ecabde7b755' and read(full)['identical']
    assert read(full)['initial']==h(N/'build01/start.json')
    assert h(Z)=='4dd06789826589154026d7dd7d7dcbd44923a54f3eb9f094e2917a8319d165c5' and h(A/S)=='74940eb4f00d07f28779085bfc262f5d89d7a644a8f818180d014ef3cbf7bf53'
    assert h(N/'plan.md')=='9090ae09637d57a4616dcce5be518cfec0c065ad162f31ab1484142c0f772b21'
    assert h(T/'byte64.py')=='6f7fc32acf96e2937649c53ff4d1ab64f308e7d843c5b34523a0209e7bd6bbb0'
    assert [h(e) for e in runtimes().values()]==['3cce33d75d6fdae4e004d0bdf149320b3147482a9caf370079dcb9c191a1b260','c42d93504af87179011bdf7cbd81a1fd1e834ce8df36e49e34f12148e32c368d']
    return {p.relative_to(W).as_posix():h(p) for p in [Z,T/'byte64.py',N/'plan.md',N/'registration.json',
        N/'build53.py',N/'kernel.c',N/'math53.def',N/'build01/start.json',full,K,Path(__file__).resolve()]}
def dll():
    sys.path.append(str(runtimes()['3.10.11'].parent/'Lib/site-packages'))
    import pefile
    assert h(Path(pefile.__file__))=='f99468cfed1930e8e9036a4bf4fcb9b23acb28c4e5421e215ce352a5ccdc811f'
    pe=pefile.PE(str(K))
    items={e.dll.decode():[s.name.decode() for s in e.imports] for e in pe.DIRECTORY_ENTRY_IMPORT}
    assert set(items)=={'python3.dll','ucrtbase.dll'} and items['ucrtbase.dll']==['exp','log']
    assert not hasattr(pe,'DIRECTORY_ENTRY_DELAY_IMPORT')
    assert pe.FILE_HEADER.Machine==0x8664 and pe.OPTIONAL_HEADER.AddressOfEntryPoint==0
    assert [s.name for s in pe.DIRECTORY_ENTRY_EXPORT.symbols]==[b'PyInit_native53']
    assert len(items['python3.dll'])==22 and all(v.lstrip('_').startswith('Py') for v in items['python3.dll'])
    assert not any(0x80000000 & t.Characteristics and 0x20000000 & t.Characteristics for t in pe.sections)
    return dict(verifier=h(Path(pefile.__file__)),edges=items)
def transform(src):
    assert digest(src)==h(A/S)
    s=src.decode()
    find='def channels(lm,theta):\n'
    val="""def _kernel_bind53():
 import sys
 if sys.implementation.name!='cpython' or sys.platform!='win32' or sys.maxsize!=9223372036854775807 or sys.version_info[:3] not in ((3,10,11),(3,12,14)):return None
 target=Path(__file__).with_name('native53.pyd')
 _stamp(target)
 _verified(target,'2ac41caad37dd1cba221227c02bf3db7c8febb73c26eaf12083b4f56df6fc24b')
 from . import native53
 if Path(native53.__file__)!=target:raise ValueError('Unexpected module path')
 return native53
_kernel53=_kernel_bind53()
def channels(lm,theta):
 if _kernel53 is not None:
  r=_kernel53.channels(lm,theta)
  if r is not None:return r
"""
    assert s.count(find)==1
    s=s.replace(find,val)
    find='  def ratio(lm,pair):\n'
    assert s.count(find)==1
    s=s.replace(find,find+"""   if _kernel53 is not None:
    r=_kernel53.ratio(lm,pair)
    if r is not None:return r
""")
    compile(s,S,'exec',dont_inherit=True)
    return s.encode()
def caches(src,wd):
    out={}
    env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1',PYTHONHASHSEED='0')
    env.pop('PYTHONPATH',None);env.pop('PYTHONHOME',None)
    for v,exe in runtimes().items():
        cmd=[str(exe),'-B','-S','-X','utf8']
        if v=='3.12.14':cmd+=['-X','no_debug_ranges']
        cmd+=[str(T/'byte64.py'),v]
        r=subprocess.run(cmd,cwd=wd,env=env,input=json.dumps({S:base64.b64encode(src).decode()}).encode(),capture_output=True,timeout=90)
        if r.returncode:
            print(r.stderr.decode('utf8','replace')[:500]);raise RuntimeError('Cache')
        for name,b in json.loads(r.stdout).items():
            assert name.startswith('spanver/__pycache__/product.cpython-')
            out[name]=base64.b64decode(b)
    assert len(out)==2
    return out
def prepare(tag):
    assert tag.isalnum() and tag.isascii()
    d=N/tag
    d.mkdir()
    init=save(d/'start.json',dict(inputs=inputs(),time=now()))
    try:
        deps=dll()
        with zipfile.ZipFile(Z) as zip:
            assert len(zip.namelist())==86 and zip.testzip() is None
            old={k:zip.read(k) for k in zip.namelist()}
        assert len(old)==86 and all((A/k).read_bytes()==v for k,v in old.items())
        code=caches(old[S],d)
        assert all(v==old[k] for k,v in code.items())
        new=old.copy()
        new[P]=K.read_bytes()
        new[S]=transform(old[S])
        new.update(caches(new[S],d))
        new[M]=''.join(digest(new[k])+'  '+k+'\n' for k in sorted(new) if k!=M).encode()
        changes=sorted(k for k in new if k not in old or old[k]!=new[k])
        assert set(changes)=={S,M,P,*code}
        allfiles={}
        for name,files in [('base',old),('native',new)]:
            app=d/name/'app'
            for k,v in files.items():
                dest=app/k
                assert dest.resolve()==dest and app in dest.parents
                dest.parent.mkdir(exist_ok=True,parents=True)
                with dest.open('xb') as s:s.write(v)
            allfiles[name]={k:h(app/k) for k in files}
            assert allfiles[name]=={k:digest(v)for k,v in files.items()}
            listed={line[66:]:line[:64] for line in files[M].decode().splitlines()}
            assert listed=={k:digest(v) for k,v in files.items() if k!=M}
        delta=76+2*len(P)+sum((len(zlib.compress(new[t],9))-6)-(len(zlib.compress(old[t],9))-6 if t in old else 0) for t in changes)
        assert inputs()==read(d/'start.json')['inputs']
        obj=dict(init=init,time=now(),details=deps,files=allfiles,changes=changes,estimated_deflate_delta=delta,issued=False)
        print('Unpacked, no release',save(d/'complete.json',obj),changes,delta)
    except Exception as ex:
        print('Retained',save(d/'failure.json',dict(time=now(),init=init,error=repr(ex)[:230])))
        raise
if __name__=='__main__':prepare(sys.argv[1])
