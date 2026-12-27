"""Reproduce only the already locked public A/C/T study on F.
No new validation or acceptance call. The previous evidence is read-only.
A fresh run name is required. Finished tasks are verified and skipped."""
import sys,os,runpy,subprocess,hashlib,json,datetime,shutil,time,re,zipfile
from pathlib import Path
SCRIPT=Path(__file__).resolve()
CODE=SCRIPT.parent
BASE=Path(os.environ.get('EVIDENCE63',os.environ['WORK63'])).resolve()
PARENT=BASE.parent
PLAN=BASE/'plans'
RP='6e7a06c42a9e033b6dcc14ba837559e8652fac5731018e3839efdca7aa70c1be'
REG='d2768bcba4c6e1ea8e17606cc1329770dee97b3b8a291049732af38a0c56e7f5'
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def digest(data):return hashlib.sha256(data).hexdigest()
def sha(path):return digest(path.read_bytes())
def read(path):return json.loads(path.read_bytes())
def serial(d):return json.dumps(d,ensure_ascii=False,sort_keys=True,allow_nan=False,separators=(',',':')).encode()
def same(a,b):
    assert serial(a)==serial(b)
    return digest(serial(a))
def drop(d,*keys):return {k:v for k,v in d.items() if k not in keys}
def create(p,blob):
    p.parent.mkdir(exist_ok=True,parents=True)
    if p.is_file():assert p.read_bytes()==blob
    else:
        with p.open('xb') as f:
            f.write(blob);f.flush();os.fsync(f.fileno())
    assert p.read_bytes()==blob
def commit_receipt(p,record):
    if p.exists():
        old=read(p);record['utc']=old['utc']
    create(p,serial(record))
def directory(tag):
    assert re.fullmatch('replay63-[a-z0-9]{1,16}',tag)
    dest=PARENT/tag
    assert dest.resolve().parent==PARENT and BASE.name=='w63' and dest.resolve()!=BASE
    assert dest.drive.upper()==BASE.drive.upper()=='F:' and Path(os.environ['TEMP']).drive.upper()=='F:'
    assert __debug__ and sys.version_info[:3]==(3,12,14) and os.environ['PYTHONHASHSEED']=='0'
    assert sha(PLAN/'reproduction/plan.md')==RP==read(PLAN/'reproduction/registration.json')['plan_sha256']
    return dest
def init(dest):
    assert not dest.exists()
    dest.mkdir()
    assert sha(BASE/'audit/isolation.json')==REG
    files={}
    for value in ('audit/isolation.json','audit/reference.json'):
        src=BASE/value
        files[value]=sha(src)
        create(dest/value,src.read_bytes())
    commit_receipt(dest/'begin.json',dict(utc=now(),plan=RP,inputs=files,original='w63',new=dest.name,
        driver=sha(SCRIPT),scope='predeclared public replication, no val predictions, no acceptance'))
    print('Ready',dest.name,flush=True)
def guard(dest):
    h=read(dest/'begin.json')
    assert h['plan']==RP and h['new']==dest.name and h['original']==BASE.name
    assert sha(dest/'audit/isolation.json')==REG
    for name,pin in h['inputs'].items():assert sha(dest/name)==sha(BASE/name)==pin
# The upstream teacher and attention receipts contain creation timestamps. Validate their full nested chains,
# then compare their actual content instead of requiring a run on two dates to have the same creation time.
def embedded(folder,name,training):
    block=folder/('layers' if name=='S' else 'teacher')
    ready=read(block/'ready.json')
    begin=read(block/'start.json')
    meta=sha(block/'start.json')
    if name=='S':
        assert ready['start']==meta and training['predecessor']==sha(block/'ready.json')
        refs=ready['proof'];assert len(refs)==12 and sha(block/'checks.json')==ready['checks']
    else:
        assert training['teacher']==sha(block/'ready.json')
        refs=ready['groups'];assert len(refs)==11
    standardized={}
    for key,checksum in refs.items():
        p=block/(key+'.json') if name=='S' else block/key/'proof.json'
        assert sha(p)==checksum
        payload=read(p)
        if name=='S':
            assert payload['source']==meta and payload['repeat']
            report=drop(payload,'source')
        else:
            assert payload['start']==meta
            matrix=p.with_name('targets.z' if name=='R' else 'target.z')
            assert payload['archive']==sha(matrix)
            report=drop(payload,'start','utc')
        common=digest(serial(report))
        standardized[key]=common
        if key in training['training'] and name in ('R','S'):
            field='teacher' if name=='R' else 'parent'
            row=training['training'][key]
            assert row[field]==checksum
            row[field]=common
    return dict(started=drop(begin,'utc'),rows=standardized)
def prior(dest):
    guard(dest)
    inputs={'oldref/train.in.z':'4fbe6b67e2fd3e3c6101305961c6f84e45cc3cf1f6d5715acfd4893234ce8cd5',
        'oldrun/A/train_L.z':'2f9be3f6e51a79bd7a3a3c9db163383e594a21503b2340335cd0ed2f9bec36aa',
        'rubert/train_B1.z':'51f7e562e4c7809e2318b80565e0582a57c5b5f9b2d7b1a046f2956aa121c808',
        'rubert/train_B2.z':'51f7e562e4c7809e2318b80565e0582a57c5b5f9b2d7b1a046f2956aa121c808',
        'rubert/proof.json':'acc0e129ddce49d7a62c0d1fa5fbbc705a59f5efa76ceb3e59100a73168f7c08',
        'rubert/start.json':'90e4566e6313e31155bb7c879d6381d6192c250a10f3716bad5689cd2e4f0f6e'}
    for k,h in inputs.items():
        assert sha(BASE/k)==h
        create(dest/k,(BASE/k).read_bytes())
    commit_receipt(dest/'fixed.json',dict(utc=now(),plan=RP,inputs=inputs,driver=sha(SCRIPT)))
def compare(dest,s):
    old=BASE/s;fresh=dest/s
    left=[read(old/n) for n in ('start.json','training.json','lock.json','results.json')]
    right=[read(fresh/n) for n in ('start.json','training.json','lock.json','results.json')]
    hits={}
    if s=='N':
        # N calls the A training receipt 'source', not 'predecessor'. Authenticate both parents.
        # Only their recorded UTC is expected to differ. Use the common verified body as the key.
        parents=[]
        for root,refs in ((BASE,left),(dest,right)):
            path=root/'A/training.json'
            assert refs[1]['source']==sha(path)
            assert read(root/'A/lock.json')['training']==sha(path)
            assert read(root/'N/full.json')['parent']==sha(root/'factory/A.json')
            parents.append(drop(read(path),'utc'))
        hits['source_A']=same(*parents)
        left[1]['source']=right[1]['source']=hits['source_A']
    if s in ('R','S','Z'):
        hits['lineage']=same(embedded(old,s,left[1]),embedded(fresh,s,right[1]))
    keys=[('utc','parent','source'),('utc','parent','predecessor','teacher'),('utc','start','training'),('utc','lock')]
    for key,u,v,skip in zip(('start','fit','decision','results'),left,right,keys,strict=True):
        x,y=drop(u,*skip),drop(v,*skip)
        if x!=y:
            bad=[k for k in x if x[k]!=y.get(k)]
            print('Changed sections',s,key,bad,flush=True)
        hits[key]=same(x,y)
    for folder,(a,b,c,d) in ((old,left),(fresh,right)):
        assert c['start']==sha(folder/'start.json') and c['training']==sha(folder/'training.json')
        assert d['lock']==sha(folder/'lock.json')
        assert a['plan']==sha(PLAN/('facts' if s.startswith('P') else s)/'plan.md')
        assert a['combinations']==c['size']
        assert a['utc']<=b['utc']<=c['utc']<=d['utc']
    for key in ('grid.g63','coords.z') + (() if s.startswith('P') else ('signals.z',)):
        assert sha(fresh/key)==sha(old/key), (key,s)
        hits[key]=sha(fresh/key)
    if (old/'full.json').is_file():
        o,n=(read(z/'full.json') for z in (old,fresh))
        assert n['repeat'] and o['model']==n['model']
        hits['full']=n['model']
    for key in ('models','layers','teacher'):
        if (old/key).is_dir() and (fresh/key).is_dir():
            def weights(folder):
                return {p.relative_to(folder/key).as_posix():sha(p) for p in sorted((folder/key).rglob('*'))
                        if p.is_file() and p.suffix in ('.z','.b85','.npz','.dat','.gz','.details')}
            a,b=weights(old),weights(fresh)
            if a or b:hits[key]=dict(files=len(a),digest=same(a,b))
    data=dict(family=s,hashes=hits,options=left[2]['size'],choices=left[2]['frozen'],
              published=sha(old/'results.json'),reproduced=sha(fresh/'results.json'))
    commit_receipt(dest/'checked'/(s+'.json'),dict(data,utc=now()))
    print('SAME',s,left[2]['size'],len(left[2]['frozen']),hits['results'][:14],flush=True)
    return data
def definition(name):
    if name=='FACTS':return 'combine63',[],['P'+s for s in 'HABCDEF']
    if name=='FACTORY':return 'factory63',[],[]
    if name=='RTEACH':return 'teacherR63',[],[]
    if name=='SLEARN':return 'trainS63',[],[]
    if name=='ZTEACH':return 'teacherZ63',[],[]
    if name not in list('ABCDEFGHJKLMNOQRSTUVWXYZ')+['AA','AC','AD','AE','AF','AG','AH','AI']:raise ValueError(name)
    args=(['--store']+(['--signals'] if name!='A' else [])) if name in tuple('ABCDEF') else []
    return 'fit'+name+('repair' if name=='AG' else '')+'63',args,[name]
def off(event,args):
    if event.startswith('socket.'):raise PermissionError('Network disabled in replay')
def worker(dest,name):
    guard(dest)
    module,args,stages=definition(name)
    assert Path(os.environ['WORK63']).resolve()==dest and Path(os.environ['PLANS63']).resolve()==PLAN
    assert Path(os.environ['ISOLATION63']).resolve()==dest/'audit/isolation.json'
    assert Path.cwd().resolve()==dest and BASE!=dest
    sys.addaudithook(off)
    import common63,continuity63
    # Only the provenance adapter changes for the original A-F attempts in the sparse copy.
    # Both assignments and the inherited isolation receipt are mandatory.
    common63.source=continuity63.source
    assert common63.RUN==dest
    from tools import rule39
    from spanver import evaluate,protocol_candidates
    for file in (rule39,evaluate,protocol_candidates):
        p=Path(file.__file__).resolve()
        key=p.relative_to(common63.ROOT).as_posix()
        assert sha(p)==continuity63.isolation()['pins'][key]
    script=CODE/(module+'.py')
    sys.argv=[str(script),*args]
    runpy.run_path(str(script),run_name='__main__')
def invoke(dest,name):
    guard(dest)
    mod,args,stages=definition(name)
    done=dest/'steps'/(name+'.json')
    if done.exists():
        check=read(done)
        assert check['module']==sha(CODE/(mod+'.py')) and check['args']==args
        assert check['evidence']==[compare(dest,s) for s in stages]
        print('SKIP FINISHED',name,flush=True)
        return
    logs=dest/'logs'
    logs.mkdir(exist_ok=True)
    log=logs/(name+'-'+str(time.time_ns())+'.txt')
    context=dict(os.environ,EVIDENCE63=str(BASE),ISOLATION63=str(dest/'audit/isolation.json'),WORK63=str(dest),
                 PLANS63=str(PLAN),RUN62=str(dest/'audit'),JOB_WORK=str(dest),REPO63=str(CODE))
    started=now()
    print('REPEAT',name,started,flush=True)
    with log.open('xb') as out:
        proc=subprocess.run([sys.executable,'-B','-X','utf8',str(SCRIPT),dest.name,'internal',name],env=context,cwd=dest,
                          stdout=out,stderr=subprocess.STDOUT)
    if proc.returncode:raise RuntimeError((name,proc.returncode,log.name))
    proof=[compare(dest,s) for s in stages]
    commit_receipt(done,dict(name=name,utc=now(),started=started,driver=sha(SCRIPT),module=sha(CODE/(mod+'.py')),
          args=args,evidence=proof,log=sha(log),logfile=log.name))
def run():
    tag,action,*rest=sys.argv[1:]
    dest=directory(tag)
    if action=='new':init(dest)
    elif action=='internal':
        assert len(rest)==1
        worker(dest,rest[0]);return
    elif action=='resume':guard(dest)
    else:raise SystemExit('choose new or resume')
    for name in rest:
        if name=="PRIOR":prior(dest)
        else:invoke(dest,name)
if __name__=='__main__':run()

