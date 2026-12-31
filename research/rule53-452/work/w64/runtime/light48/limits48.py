"""L48 canonical cache generation, verified by standard PEP 552 headers."""
import base64,json,struct,sys,zlib,subprocess,zipfile
from pathlib import Path
HERE=Path(__file__).resolve().parent
HOME=HERE.parent
PREVIOUS=HOME/'light47'
L28=HOME/'light28'
sys.path[:0]=[str(HERE),str(PREVIOUS),str(HOME),str(L28)]
import export48 as e,change48 as c
from budget128 import task_limits,local_env
import build47b as g
from build47b import b,audit,l,standard_zip,CODE,BRIDGE,MODEL,SUMS,TABLE
def worker(argv,raw):
    r=subprocess.run(argv,input=raw,cwd=HERE,env=local_env(HERE/'scratch'),capture_output=True,timeout=900)
    if r.returncode or r.stderr:raise ValueError((r.returncode,r.stderr.decode('utf8','replace')[:1400]))
    return r.stdout
def caches(raw):
    result={}
    blob=b.json_bytes({CODE:base64.b64encode(raw).decode('ascii')})
    for version,py in b.CPYTHONS.items():
        more=['-X','no_debug_ranges'] if version=='3.12.14' else []
        p=worker([str(py),'-B','-S','-X','utf8',*more,str(HOME/'byte64.py'),version],blob)
        files={k:base64.b64decode(v,validate=True) for k,v in json.loads(p).items()}
        assert len(files)==1 and not result.keys()&files.keys()
        assert all(v[4:8]==b'\3\0\0\0' for v in files.values())
        result.update(files)
    assert result.keys()==audit.CACHES
    return result
def encode(rows):
    raw=b''.join(struct.pack('<I',len(v))+v for v in rows)
    packed=worker([str(l.NODE),'--single-threaded','--max-old-space-size=512',str(l.ENC)],raw)
    i=0;out=[]
    for v in rows:
        n,=struct.unpack_from('<I',packed,i);i+=4
        stream=packed[i:i+n];i+=n
        l.verify(v,stream)
        out.append(stream)
    assert i==len(packed)
    return out

def baseline():
    p=e.original()
    assert p=={k:(HERE/'reference'/k).read_bytes()for k in p}
    old=e.pin(e.ROOT/b.PACKED,e.ZIP)
    before,payload=l.original(old)
    assert audit.files_from(old)[0]==before and len(before)==86
    prior=json.loads(e.pin(e.ROOT/'receipt.json',e.META))
    assert b.sha(before[TABLE])=='3b91cce93d020c5c55510dede62d5f9f12448db7563493bb1ad6b9bd78b180c2'
    assert b.sha(before[MODEL])==prior['model_packed']
    for k,expected in (('byte64.py','6f7fc32acf96e2937649c53ff4d1ab64f308e7d843c5b34523a0209e7bd6bbb0'),('light28/encode.cjs','018b70fccaa878d7dd19bec3560a062519ef92b0dd6da511c604e6711985a1f6')):
        e.pin(HOME/k,expected)
    l.setup()
    return p,before,payload,prior
def zlen(raw):
    return len(zlib.compress(raw,9))-6
def estimate(base,files):
    p,old,payload,_=base
    names=sorted(files)
    rows={n:dict(original=payload[n][0],changed=len(files[n]),sha=b.sha(files[n]),
                  old_zlib=zlen(old[n]),new_zlib=zlen(files[n]),delta=zlen(files[n])-zlen(old[n]))for n in names}
    original=len(e.pin(e.ROOT/b.PACKED,e.ZIP))
    approx=original+sum(r['delta'] for r in rows.values())
    return dict(estimation='Difference of ordinary zlib streams; neither the digest list nor the final optimizer is included.',
                details=rows,prior=original,estimate=approx,to_target=approx-595904)
def plain(base):
    p,old,payload,prior=base
    prod,side=c.transform(p['product.py'],p['plugin64.py'])
    return {CODE:prod,BRIDGE:side,**caches(prod)}
if __name__=='__main__':
    usage=task_limits()
    assert __debug__
    try:
        base=baseline()
        report=estimate(base,plain(base))
        e.write('estimates/initial.json',b.receipt(report))
        print(json.dumps(report),usage())
    except Exception:
        import traceback
        e.write('estimates/initial-failure.txt',traceback.format_exc().encode('utf8'))
        raise
