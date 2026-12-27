"""One-time measurement driver for post-freeze artificial document interventions only."""
import sys,os,re,zlib,zipfile,hashlib,datetime,json,subprocess
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import pairgen63 as pg
W=Path(os.environ['WORK63']).resolve()
K=Path(os.environ['KIT63']).resolve()
R=Path(os.environ['ROOT_PROJECT']).resolve()
C=W/'code'
SPEC=W/'publication/contrasts'
PY=Path(os.environ['PY10']).resolve()
CHILD=C/'pairchild63.py'
BIND={'base':(K.parent/'baseline/spanver-0.2.3.zip','d914388828fe505412fc6b81494dea68148dbf34e2f8ea17903a2ea29a52b7ec'),
      'D':(K.parent/'spanver-0.3.0.zip','3fd853931158bc83710c85508dcbf4de94d0e42f99730d8b28490091f98869e5'),
      'Q':(K/'measured/Q-18651.zip','65d73bcebef1cf9aea93c21d5161e291e99d1c301cd5b18b3f0e85dc19a33707'),
      'E2':(K/'runtime/spanver-0.4.0.zip','6feed4cf7f5adcb7fa6acf872a08b3318408467948f488ca8f292e59e7da71aa')}
PLAN='b8d231aca52979a01fa4c7f88bc622ecbc7685e43c0b36340a4104eb703df675'
def utc():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def raw(v):return json.dumps(v,sort_keys=True,ensure_ascii=False,allow_nan=False,separators=(',',':')).encode()
def sha(b):return hashlib.sha256(b).hexdigest()
def file(p):return sha(p.read_bytes())
def read(p):return json.loads(p.read_bytes())
def put(p,b):
    assert p.drive=='F:' and p.resolve()==p and p.is_relative_to(W.parent)
    if p.exists():assert b==p.read_bytes()
    else:
        p.parent.mkdir(exist_ok=True,parents=True)
        with p.open('xb') as stream:stream.write(b)
    return file(p)
def lock(p,z):
    if p.is_file():
        d=read(p)
        assert {k:v for k,v in d.items() if k!='utc'}==z
    else:put(p,raw(dict(utc=utc(),**z)))
    return file(p)
def destination(tag):
    assert re.fullmatch('contrasts63-[a-z0-9]{1,14}',tag) and __debug__
    assert W.drive==K.drive==Path(os.environ['TEMP']).drive=='F:'
    path=W.parent/tag
    assert path.resolve()==path
    return path
def meta():
    rows=pg.cases()
    a=pg.audit(rows)
    assert a['hash']=='c009af3159b0f36d9aaa656a78c190f0357c28a2cc4664fb434606a3076f0e4b'
    assert file(SPEC/'plan.md')==PLAN and file(PY)==read(K/'evidence/audit/environmentF.json')['python310_exe']
    items={nm:file(p) for nm,(p,h) in BIND.items()}
    assert items=={nm:h for nm,(_,h) in BIND.items()}
    tests=read(K/'evidence/audit/open.json')['approved']
    for nm in ['spanver/evaluate.py','spanver/protocol_candidates.py','tools/rule53.py','tools/rule39.py']:
        assert file(R/nm)==tests[nm]
    src={p:file(C/p) for p in ['pairchild63.py','pairrun63.py','pairgen63.py','common63.py','recount63.py']}
    assert file(W/'frozen.json')=='77e099a302724d751f5b99fd56e23c715b8121b51ae4a43f72d1826c2f1673fa'
    return rows,dict(plan=PLAN,script=src,python=file(PY),archives=items,sample=a,approved=tests,
        freeze=file(W/'frozen.json'),real_texts=False,train=False,validation=False,acceptance=False,
        model_changes=False,only_synthetic=True,ranking=False)
def materialize(path,archive):
    name,checksum=BIND[archive]
    assert file(name)==checksum
    with zipfile.ZipFile(name) as z:
        assert z.testzip() is None
        members={n:z.read(n) for n in z.namelist() if not n.endswith('/')}
    assert len(set(n.lower() for n in members))==len(members)
    folder=path/'copy'/archive
    for n,b in members.items():
        dst=folder/n
        assert dst.resolve()==dst and dst.is_relative_to(folder)
        put(dst,b)
    assert {p.relative_to(folder).as_posix() for p in folder.rglob('*') if p.is_file()}==set(members)
    records={n:sha(b) for n,b in members.items()}
    if 'SHA256SUMS.txt' in members:
        for line in members['SHA256SUMS.txt'].decode('utf8').splitlines():
            h,n=line.split('  ',1)
            assert records[n]==h
    return folder,sha(raw(records))
def run(tag,kind):
    rows,binding=meta()
    path=destination(tag)
    reg=SPEC/'registration.json'
    if kind=='register':
        assert not reg.exists() and not path.exists()
        print('Synthetic plan and inputs',lock(reg,binding),flush=True)
        return
    assert read(reg)==dict(binding,utc=read(reg)['utc'])
    if kind=='new':assert not path.exists()
    start=lock(path/'start.json',dict(reg=file(reg),tag=tag,program=file(Path(__file__))))
    strings=[[r['model_output'],r['document_text']] for r in rows]
    assert sha(raw(strings))==binding['sample']['texts']
    all_reports={}
    # Process one complete group in a clean interpreter. Save each returned line before moving to the next one.
    for archive in BIND:
        folder,ch=materialize(path,archive)
        base=lock(path/archive/'begin.json',dict(start=start,archive=BIND[archive][1],tree=ch))
        groups={}
        for k,topic in enumerate(pg.GROUPS):
            first=k*192
            assert all(r['group']==topic for r in rows[first:first+192])
            items=[(path/archive/'fields'/('%04d.z'%i)) for i in range(first,first+192)]
            known=sum(p.is_file() for p in items)
            assert all(x.exists()==(j<known) for j,x in enumerate(items))
            if known<192:
                print(utc(),archive,topic,'remaining',192-known,flush=True)
                with subprocess.Popen([str(PY),'-I','-B','-S','-X','utf8',str(CHILD),binding['python']],
                      cwd=folder,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE) as proc:
                    for j in range(known,192):
                        proc.stdin.write(raw(strings[first+j])+b'\n')
                        proc.stdin.flush()
                        z=proc.stdout.readline()
                        if not z:
                            raise RuntimeError(proc.stderr.read().decode('utf8',errors='replace')[-1050:])
                        assert raw(json.loads(z))+b'\n'==z
                        put(items[j],zlib.compress(z,6))
                    proc.stdin.close()
                    assert proc.wait(timeout=60)==0
            groups[topic]=lock(path/archive/(topic+'.json'),dict(begin=base,count=192,ordered=sha(raw([file(p) for p in items])),
                     fields=pg.digest([json.loads(zlib.decompress(p.read_bytes())) for p in items])))
        all_reports[archive]=lock(path/archive/'complete.json',dict(begin=base,groups=groups,calls=1536))
        print('Recorded',archive,all_reports[archive],utc(),flush=True)
    result=lock(path/'complete.json',dict(start=start,archives=all_reports,synthetic_calls=6144,
                         train_calls=0,val_calls=0,protected_calls=0,m7_calls=0,ranking=False))
    print('Complete',result,utc(),flush=True)
if __name__=='__main__':
    assert __debug__ and len(sys.argv)==3 and sys.argv[2] in ('new','resume','register')
    run(sys.argv[1],sys.argv[2])
