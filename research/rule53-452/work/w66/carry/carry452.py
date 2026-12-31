"""Offline installation rehearsal. Every version and every state goes to new files only."""
from pathlib import Path
from datetime import datetime,timezone
import os,sys,io,hashlib,json,re,stat,subprocess,zipfile,shutil,math
D=Path(__file__).resolve().parent
U=D.parent
F=U.parents[1]
H=lambda b:hashlib.sha256(b).hexdigest()
S=lambda p:H(p.read_bytes())
J=lambda p:json.loads(p.read_bytes())
stamp=lambda:datetime.now(timezone.utc).isoformat()
def enc(v):
    return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()
assert D==Path('F:/Smarty_Chumkov_work/work/w66/carry') and sys.version.split()[0]=='3.12.14'
assert sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode and __debug__
assert Path(os.environ['TEMP']).drive=='F:' and os.name=='nt'
def protect(event,args):
    if event=='open':
        n,_,flags=args
        if not isinstance(n,(str,bytes)):return
        a=Path(os.fsdecode(n))
        t=a.as_posix().lower()
        if t.endswith(('.jsonl','.parquet','/splits.json','/semantic_acceptance.json','/spanver-0.2.3.zip')):raise RuntimeError('input')
        if flags&(os.O_WRONLY|os.O_RDWR|os.O_CREAT|os.O_TRUNC|os.O_APPEND):
            if t not in ('nul','nul:'):assert D in a.parents
    if event in ('os.remove','os.rmdir','os.rename','os.system')or event.startswith('socket.'):raise RuntimeError('offline')
sys.addaudithook(protect)
def regular(p):
    assert p.is_file()and p.resolve(strict=True)==p and F in p.parents and not p.is_symlink()
    return p
def pinned(p,h):
    data=regular(p).read_bytes()
    assert H(data)==h,p.name
    return data
def save(p,data):
    assert D in p.parents and p.resolve()==p and not p.exists()
    p.parent.mkdir(parents=True,exist_ok=True)
    with p.open('xb')as f:
        f.write(data);f.flush();os.fsync(f.fileno())
    assert regular(p).read_bytes()==data
    return H(data)
def seal(p,obj):return save(p,enc(obj)+b'\n')
ZIP='spanver-0.2.3+rule53.zip'
EXE='spanver-0.2.3.exe'
OLD=('package/integrated/i9a/copy-1','vessel9','335b194cdf20fbffa7f1e9af79c437d336999e63e8093c1b766be0c9176a3024','15cdbb270a1c0b46fc01fbad84a8f479a9ac139039d786176abd5589bc52bb7f','87037a47053604aa63395b3ec4605e155017a820e4b1a7a6a1ce5a7d129f5c11','fd6b46105fdeef5650d2e025e61100702f21fea40a2d2627b14e8012f0c6bdaa')
CODE=F/'work/w63/code/optworker363.py'
ALGO='0c9bc782f0395f436c3de02adf16e91db3d2ae4240831b1bcf59af3f62862cf0'
LIB=F/'resources/accelerated/runtime'
MODEL=F/'resources/public-models/rubert-tiny2'
PY=[Path(os.environ['PY10']),Path(sys.executable)]
M=F/'work/w63/optional'
LT={"spanver/lt/__init__.py":"a28b735e501c393dcd2a1a936e4bd00e9f345377ef62709493d3a7983255a766","spanver/lt/base.py":"68242384d6c676e3e0e56811e4a31c1103262dea0771c7ce5d6bb769a1c18be4","spanver/lt/compat.py":"20d8ca52e30c9e8290fab19969a32ed3c18871c38c3cba14334730c25e972e49","spanver/lt/evaluator.py":"0d95b0d6987b701acc5b2f9851ad6d7e0542c619aa0492f2a30f849b9b551e0f","spanver/lt/trainer.py":"9538df555015d84581e5ce0b3b32cd247020282a1e54e631dbb55e33286fc5ef","spanver/lt/transformer.py":"2a5ef7188c8c935f6fea084c1b3be0ec5da50c7eebfce01099463901f85f0da2"}
PLAN='050c1ee8dcb03a2333b86e9ae6df9a45ff2dd001305431615b65d95ca89f10c1'
APP='aa49f90a746894101861532f622afc8b5bdf160bd4b70a8edf6a77400dea9343'
integrity=pinned(U/'qa/approval452.py',APP)
import types
qa=types.ModuleType('approval452')
qa.__file__=str(U/'qa/approval452.py')
exec(compile(integrity,qa.__file__,'exec'),qa.__dict__)
def controller():
    files={U/'qa/approval452.py':APP,U/'broad/plan.md':PLAN,
      qa.W65/'carry/carry65b.py':'c37d503845d1595ce27ea543c2ff446d4d0fafcb75626e12d9a743f163f54141',
      qa.W65/'qualification/release.json':'95b6080961caad666d487240e011f6dfdc00403e4f90e986f130b6f9482f64bd',
      CODE:'04d8598a74036042be71a61efd9814b9b63bf6784e7f9206c2ed92812f394aa5',
      M/'files.json':'7777d7f39c212e2c0c11d0d32de2d7bf0525f0276d6fb0c36105c39560236344',
      M/'runtime.json':'7c47850d13812d00d0d996d335c32d404850452a50425b04a5a6238566193175'}
    for p,h in files.items():pinned(p,h)
    assert [S(p)for p in PY]==['3cce33d75d6fdae4e004d0bdf149320b3147482a9caf370079dcb9c191a1b260','c42d93504af87179011bdf7cbd81a1fd1e834ce8df36e49e34f12148e32c368d']
    return dict(inputs={p.relative_to(F).as_posix():v for p,v in files.items()},script=S(Path(__file__)),previous=list(OLD),abis=[S(p)for p in PY])
def validate(blob,pin):
    if H(blob)!=pin:raise ValueError('bad SHA')
    return True
def tamper(blob):
    key=H(blob)
    assert validate(blob,key)
    rejected=0
    for b,k in [(blob,H(b'other')),(blob[:-1],key),(bytes([blob[0]^1])+blob[1:],key)]:
        try:validate(b,k)
        except ValueError:rejected+=1
    assert rejected==3
    return rejected
def read_delivery(pkg):
    place,tag,zh,eh,rh,nh=pkg
    area=U if pkg==NEW else qa.W65
    native=area/'native'/('run-'+tag)
    box=area/place
    meta=json.loads(pinned(box/'receipt.json',rh))
    inv=json.loads(pinned(box/'members.json',meta['members']))
    rec=json.loads(pinned(native/'complete.json',nh))
    assert rec['zip_receipt']==rh and rec['name']==(meta['method']if pkg==NEW else meta['recipe']['method'])
    assert rec['exe']==rec['second']==eh and rec['identical_rebuild'] and rec['inspected_both']
    assert rec['zip']==meta['zip']==zh and rec['manifest']==meta['manifest']
    files={ZIP:pinned(box/ZIP,zh),EXE:pinned(native/EXE,eh)}
    if pkg==NEW:
        assert rec['name']==METHOD
        assert pinned(box.parent/'2'/ZIP,zh)==files[ZIP]
        assert pinned(box.parent/'2/receipt.json',rh)==(box/'receipt.json').read_bytes()
        for n in (1,2):assert pinned(native/('build-'+str(n))/'dist/spanver.exe',eh)==files[EXE]
    assert len(files[ZIP])==meta['bytes'] and len(files[EXE])==rec['exe_bytes']
    assert len(inv)==meta['files'] and inv['SHA256SUMS.txt']==meta['manifest']
    return files,inv
def inventory(p):
    assert p.resolve()==p and p.is_dir() and not p.is_junction()
    paths={}
    for folder,dirs,files in os.walk(p,followlinks=False):
        base=Path(folder)
        for name in dirs:
            child=base/name
            assert not child.is_symlink() and not child.is_junction()
        for name in files:
            path=regular(base/name)
            paths[path.relative_to(p).as_posix()]=[path.stat().st_size,S(path)]
    return paths
def sizes(files):return {n:[len(b),H(b)]for n,b in files.items()}
def make(folder,items):
    folder.mkdir()
    for n,b in items.items():
        assert n in (EXE,ZIP,'SHA256SUMS.txt')
        save(folder/n,b)
    assert inventory(folder)==sizes(items)
def explode(disk,expected,release):
    z=pinned(disk/ZIP,NEW[2])
    with zipfile.ZipFile(io.BytesIO(z)) as a:
        seq=a.infolist()
        assert set(a.namelist())==set(expected) and len(seq)==len(expected)==126
        assert len(set(k.casefold()for k in expected))==len(expected)
        assert sum(v.file_size for v in seq)<16000000
        for x in seq:
            k=x.filename
            assert k==x.orig_filename and not x.is_dir() and not stat.S_ISLNK(x.external_attr>>16)
            if k in LT:
                assert LT[k]==expected[k]
            else:
                assert k in ('README.txt','SHA256SUMS.txt') or re.fullmatch(r'spanver/(?:_rules53/)?[A-Za-z0-9_][A-Za-z0-9_.-]*[.](?:py|json|zlib)',k)
            path=release/k
            assert release in path.resolve().parents
            raw=a.read(x)
            assert H(raw)==expected[k] and pinned(U/NEW[0]/'expanded'/k,expected[k])==raw
            save(path,raw)
    check=inventory(release)
    assert {k:v[1]for k,v in check.items()}==expected
    assert (release/'SHA256SUMS.txt').read_bytes()==''.join(expected[k]+'  '+k+'\n'for k in sorted(expected)if k!='SHA256SUMS.txt').encode()
    return check
def environment(folder):
    folder.mkdir()
    e={k:v for k,v in os.environ.items()if k.upper()in ('WINDIR','SYSTEMROOT','COMSPEC','NUMBER_OF_PROCESSORS','PROCESSOR_ARCHITECTURE','OS','SYSTEMDRIVE')}
    base=Path(os.environ['SystemRoot'])
    e.update(PATH=os.pathsep.join([str(base/'System32'),str(base)]),TEMP=str(folder),TMP=str(folder),TMPDIR=str(folder),
        HOME=str(folder),USERPROFILE=str(folder),PYTHONUTF8='1',PYTHONIOENCODING='utf-8',PYTHONNOUSERSITE='1',
        PYTHONDONTWRITEBYTECODE='1',TRANSFORMERS_OFFLINE='1',HF_HUB_OFFLINE='1',HF_HUB_DISABLE_TELEMETRY='1',
        HF_HUB_DISABLE_PROGRESS_BARS='1',TOKENIZERS_PARALLELISM='false',USE_TF='0',USE_FLAX='0',USE_TORCH='1',
        MKL_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',NUMEXPR_NUM_THREADS='1',
        TORCH_FORCE_WEIGHTS_ONLY_LOAD='1',PYINSTALLER_RESET_ENVIRONMENT='1')
    for key in ('APPDATA','LOCALAPPDATA','MPLCONFIGDIR','HF_DATASETS_CACHE','HF_HOME','XDG_CACHE_HOME','TORCH_HOME','TORCHINDUCTOR_CACHE_DIR','NUMBA_CACHE_DIR'):
        e[key]=str(folder/key)
    return e
def execute(args,work,p):
    proc=subprocess.run([str(x) for x in args],cwd=work,capture_output=True,env=environment(p),timeout=1200,creationflags=subprocess.CREATE_NO_WINDOW)
    meta=dict(returncode=proc.returncode,stdout=H(proc.stdout),stderr=H(proc.stderr),stderr_bytes=len(proc.stderr))
    seal(p.parent/(p.name+'-job.json'),meta)
    assert not proc.returncode
    return json.loads(proc.stdout.decode('utf-8-sig')),meta
def exercise(pub,work,run):
    a='Приказ подписали 16 мая.';d='Приказ подписали 19 мая.'
    cli=['verify','--answer-text',a,'--document-text',d,'--json']
    out={}
    for i,x in enumerate(PY+[pub/EXE]):
        if i<2:
            lead=[x,'-I','-B','-S','-X','utf8','-c','import os,sys,runpy;sys.path.insert(0,os.getcwd());runpy.run_module("spanver",run_name="__main__",alter_sys=True)']
        else:
            assert S(x)==NEW[3]
            lead=[x]
        k=['py310','py312','exe'][i]
        v,m=execute(lead+cli,work if i<2 else pub,run/k)
        assert not m['stderr_bytes']
        r=v['meta'];ms=r.pop('elapsed_ms')
        assert r['backend']=='compact' and r['rule_variant']==METHOD
        assert r['answer_len']==len(a) and r['doc_len']==len(d) and math.isfinite(ms) and ms>=0
        assert 0<=v['ai_share']<=1 and 0<=v['answer_risk']<=1 and r['n_spans']==len(v['spans'])
        for t in v['spans']:
            assert 0<=t['start']<=t['end']<len(a)and 0<=t['risk']<=1 and 0<=t['confidence']<=1
        out[k]=dict(output=H(enc(v)),record=m)
    return dict(calls=out,identical=len({v['output']for v in out.values()})==1)
def optional(tree,run,light):
    heads=J(tree/'spanver/model_head.json')
    assert heads['weights_sha256']==ALGO and heads['feature_schema_version']=='token-five-v2'
    assert heads['lexical_sha256']==S(tree/'spanver/ranker_weights.json')and heads['precision_sha256']==S(tree/'spanver/precision_config.json')
    index=J(M/'files.json')
    sizes={}
    for n,d,total,expected in [('model',MODEL,6,120369739),('runtime',LIB,16733,497844531)]:
        rows=inventory(d)
        assert rows==index[n] and len(rows)==total
        assert sum(x[0]for x in rows.values())==expected
        sizes[n]=expected
    assert H(enc(dict(schema='encoder-bundle-v1',files_sha256={k:v[1]for k,v in index['model'].items()})))==ALGO
    combined=light+sum(sizes.values())
    seal(run/'extension.json',dict(external=sizes,combined=combined,pass_size=combined<=1500000000,weights=ALGO,head=S(tree/'spanver/model_head.json')))
    vv,meta=execute([PY[1],'-I','-B','-S','-X','utf8',CODE,tree,LIB,MODEL],tree,run/'extension')
    assert vv['backend']=='ensemble' and vv['weights']==ALGO and vv['inputs']==2 and vv['offline']
    return dict(inputs=vv['inputs'],combined=combined,pass_size=combined<=1500000000,inventory=sizes,worker=meta,
          backend=vv['backend'],versions=vv['versions'],prediction_sha=vv['predictions_hash'],weights=ALGO)
def inventory_guard(items,expected):
    if sorted(items)!=sorted(expected):raise ValueError('file names')
    if not all(H(data)==expected[name] for name,data in items.items()):raise ValueError('file integrity')
    return True
def check_controls(items,inv):
    expected={n:H(data)for n,data in items.items()}
    assert inventory_guard(items,expected)
    changed=[{ZIP:items[ZIP]},dict(items,unexpected=b'a'),{'name.zip':items[ZIP],EXE:items[EXE]},
             {EXE:items[ZIP],ZIP:items[EXE]}]
    n=0
    for altered in changed:
        try:inventory_guard(altered,expected)
        except ValueError:n+=1
    assert n==4
    manifest=inv['SHA256SUMS.txt']
    with zipfile.ZipFile(io.BytesIO(items[ZIP]))as blob:
        internal=blob.read('SHA256SUMS.txt')
    assert validate(internal,manifest)
    try:validate(internal+b' ',manifest)
    except ValueError:n+=1
    assert n==5
    return n
def run(key,release,trial):
    global METHOD,NEW
    inputs=controller()
    assert json.loads(pinned(D/'registration452.json',key))==inputs
    qa.input_checks()
    if release=='static':
        assert trial=='static'
        print('Static registration',key,S(CODE))
        return
    assert re.fullmatch('x[0-9]+',trial)
    approved=qa.approved('a2',release)
    mark,folder,rec,members,path,build=approved
    NEW=(folder.relative_to(U).as_posix(),mark['job'],rec['zip'],build['exe'],mark['receipt'],mark['complete'])
    METHOD=rec['method']
    assert NEW!=OLD and len(members)==126 and mark['method']==METHOD
    run=D/trial;run.mkdir()
    free=shutil.disk_usage(run).free
    reg=seal(run/'start.json',dict(utc=stamp(),registration=key,release=release,free=free))
    assert free>=1500000000
    old,_=read_delivery(OLD)
    new,inv=read_delivery(NEW)
    assert inv==members
    negative=sum(tamper(b)for b in new.values())
    additional=check_controls(new,inv)
    text=''.join(H(v)+'  '+n+'\n'for n,v in sorted(new.items())).encode()
    disk=run/'Тест носителя'
    make(disk,{**new,'SHA256SUMS.txt':text})
    delivered={k:pinned(disk/k,H(b))for k,b in new.items()}
    assert (disk/'SHA256SUMS.txt').read_bytes()==text
    logs={}
    def active(n,content,expected):
        path=run/n
        make(path,content)
        assert inventory(path)==sizes(expected)
        logs[n]=seal(run/(n+'.json'),dict(utc=stamp(),files=sizes(expected)))
        return path
    oldbox=active('до',old,old)
    prev=run/'резерв';make(prev,{k:pinned(oldbox/k,H(v))for k,v in old.items()})
    pub=active('обновление',delivered,new)
    tree=run/'Проверка Python'
    unpacked=explode(pub,inv,tree)
    bytes_by_type=dict(zip=len(new[ZIP]),exe=len(new[EXE]),expanded=sum(v[0]for v in unpacked.values()))
    light=sum(bytes_by_type.values())
    compact=dict(free=free,additional=additional,bytes=bytes_by_type,sha_files=sizes(new),members=len(unpacked),negative=negative,
           rejected=negative==6,total=light,zip_ok=bytes_by_type['zip']<=600000,exe_ok=bytes_by_type['exe']<=9000000,compact_ok=light<=100000000)
    seal(run/'compact.json',compact)
    phases={}
    for stage,job in [('cli',lambda:exercise(pub,tree,run)),('optional',lambda:optional(tree,run,light))]:
        try:result=job()
        except Exception as e:
            t=e.__traceback__
            while t.tb_next:t=t.tb_next
            result=dict(incomplete=True,cause=e.__class__.__name__,line=t.tb_lineno)
        phases[stage]=result
        seal(run/(stage+'.json'),result)
    assert sizes(old)==inventory(prev)==inventory(oldbox) and sizes(new)==inventory(pub)
    assert inventory(tree)==unpacked and controller()==inputs
    restored=active('возврат',{k:pinned(prev/k,H(v))for k,v in old.items()},old)
    assert inventory(restored)==inventory(oldbox)
    assert read_delivery(NEW)[0]==new and read_delivery(OLD)[0]==old
    assert qa.approved('a2',release)==approved
    ok=negative==6 and additional==5 and all(compact[k]for k in ('compact_ok','zip_ok','exe_ok'))and phases['cli'].get('identical')is True
    evidence={p.name:S(p) for p in run.glob('*.json')}
    result=dict(utc=stamp(),registration=key,release=release,start=reg,compact=compact,portable_ok=ok,
           optional_checked=phases['optional'].get('inputs')==2,logs=logs,rollback=True,files=evidence,phases=phases)
    print('Restoration',seal(run/'complete.json',result),ok,result['optional_checked'],light,flush=True)
    if not ok or not result['optional_checked']:sys.exit(2)
if __name__=='__main__':
    if sys.argv[1:]==['register']:print('Registered transfer',seal(D/'registration452.json',controller()))
    else:run(*sys.argv[1:])
