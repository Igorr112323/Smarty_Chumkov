"""Controlled source-only dependency trace for the frozen Python compact path. No study data."""
import sys,os,zipfile,hashlib,json,datetime,subprocess,collections,re,csv,io,dis
from pathlib import Path
REG='6ad962b7cd5dc7cc732b2623ceee150793d139a816c86817c10f26f6e9c83041'
FILES={'spanver/compact63.dat','spanver/share_calibration.json'}
NAMES={'runtime':'runtime/spanver-0.4.0.zip','validation':'measured/Q-18651.zip'}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_bytes())
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def store(p,obj):
    with p.open('xb') as f:f.write(json.dumps(obj,sort_keys=True,indent=2,allow_nan=False).encode()+b'\n')
def source(path,expected,folder):
    assert sha(path)==expected
    folder.mkdir(exist_ok=False)
    metadata={}
    with zipfile.ZipFile(path) as z:
        members=z.namelist()
        assert len(members)==len(set(n.casefold() for n in members))==91
        manifest={name:checksum for checksum,name in (line.split('  ',1) for line in z.read('SHA256SUMS.txt').decode('ascii').splitlines())}
        for name in members:
            if not (name.endswith('.py') or name in FILES):continue
            assert name in FILES or re.fullmatch('spanver/(lt/)?[a-zA-Z0-9_]+[.]py',name)
            target=folder/name
            target.parent.mkdir(exist_ok=True,parents=True)
            assert target.resolve()==target and folder in target.parents
            with target.open('xb') as f:f.write(z.read(name))
            assert sha(target)==manifest[name]
            metadata[name]=manifest[name]
    assert {n for n in metadata if not n.endswith('.py')}==FILES
    return metadata
def process(folder,suite):
    assert sys.flags.isolated and sys.dont_write_bytecode and sys.flags.no_site
    assert sha(suite/'portable63.py')=='86356ab461f2a0a3be415fc9d0eafdc76c4f1b8dc2c981ecdac0e8f3c7ffb675'
    sys.path.insert(0,str(suite))
    import portable63 as test
    sys.path.pop(0)
    sys.path.insert(0,str(folder))
    assert not any(k=='spanver' or k.startswith('spanver.') for k in sys.modules)
    pairs=list(test.corpus())
    assert len(pairs)==137
    functions=collections.Counter();modules=set();registered=set()
    payload=collections.Counter();readfiles=collections.Counter()
    calls=collections.Counter();forbidden=[]
    def hook(event,args):
        test.failclosed(event,args)
        if event=='open':
            path,mode,flags=args
            if isinstance(path,int):return
            assert flags & (os.O_WRONLY|os.O_RDWR|os.O_CREAT|os.O_TRUNC|os.O_APPEND)==0
            t=Path(os.fsdecode(path))
            if folder not in t.parents:
                assert t.suffix.lower() not in ('.json','.dat','.zlib','.bin','.npz','.z','.pkl')
                return
            entry=t.relative_to(folder).as_posix()
            if entry.endswith(('.py','.pyc')):return
            assert entry in FILES
            payload[entry]+=1
    def trace(frame,event,arg):
        if event!='call':return
        module=frame.f_globals.get('__name__','')
        if not isinstance(module,str) or not module.startswith('spanver.'):return
        code=frame.f_code
        name=code.co_name
        modules.add(module)
        if module in ('spanver.module','spanver.types','spanver.locate') and not name.startswith('<'):
            functions[module+'.'+name]+=1
        if module=='spanver.product' and name in ('iter_tokens','verify','_load'):calls[name]+=1
        if module=='spanver.module' and name=='score':forbidden.append('score')
        if code in registered or name=='<module>':return
        registered.add(code)
        for op in dis.get_instructions(code):
            if op.opname in ('LOAD_GLOBAL','LOAD_NAME','LOAD_ATTR') and op.argval=='WEIGHTS':
                forbidden.append(module+'.'+name+'.weights')
    sys.addaudithook(hook)
    sys.setprofile(trace)
    from spanver import product as pr,__version__
    assert __version__=='0.4.0' and Path(pr.__file__).resolve().parent==folder/'spanver'
    full=hashlib.sha256()
    coord=hashlib.sha256()
    feature=hashlib.sha256()
    raw=test.raw
    tokens=spans=0
    for a,d in pairs:
        p=pr.verify(a,d)
        assert p['meta']['method']=='Q-18651' and p['meta']['backend']=='compact'
        p['meta'].pop('elapsed_ms')
        for case in pr.iter_tokens(a,d):
            tokens+=1;feature.update(raw(case))
        other=pr.verify(a,d,backend='compact',question='Вопрос не участвует.')
        other['meta'].pop('elapsed_ms')
        assert raw(p)==raw(other)
        full.update(raw(p))
        coord.update(raw([(u['start'],u['end']) for u in p['spans']]))
        spans+=len(p['spans'])
    sys.setprofile(None)
    assert not forbidden and set(payload)==FILES
    print(json.dumps(dict(full=full.hexdigest(),coord=coord.hexdigest(),features=feature.hexdigest(),used=dict(payload),
          modules=sorted(modules),functions=functions,program=sha(Path(__file__)),calls=calls,
          tokens=tokens,spans=spans,pairs=len(pairs),forbidden=forbidden,python=sys.version.split()[0]),sort_keys=True))
def run(py10,base,parent,regdir):
    assert sys.flags.isolated and sys.dont_write_bytecode and sys.flags.no_site and sys.version_info[:3]==(3,12,14)
    assert base.drive==parent.drive==regdir.drive=='F:' and not parent.exists() and not parent.is_relative_to(base)
    reg=regdir/'registration.json'
    assert sha(reg)==REG
    init=read(reg)
    suite=base/'tools'
    assert init['plan']==sha(regdir/'plan.md') and init['suite']==sha(suite/'portable63.py')
    assert init['controls']==sha(base/'tables/portability.csv')
    t=list(csv.DictReader(io.StringIO((base/'tables/portability.csv').read_text('utf-8-sig'))))
    prog=Path(__file__).resolve()
    pythons={'3.10.11':py10,'3.12.14':Path(sys.executable)}
    host=read(base/'evidence/audit/environmentF.json')
    assert sha(py10)==host['python310_exe'] and sha(pythons['3.12.14'])==host['python312_exe']
    parent.mkdir()
    store(parent/'begin.json',dict(utc=now(),program=sha(prog),registration=REG,interpreters={k:sha(p) for k,p in pythons.items()}))
    rows={};code={}
    for name,rel in NAMES.items():
        place=parent/name
        info=source(base/rel,init['archive'][rel],place)
        code[name]=info
        assert info['spanver/compact63.dat']==init['model'] and info['spanver/share_calibration.json']==init['calibration']
        for ver,exe in pythons.items():
            res=subprocess.run([str(exe),'-I','-B','-S','-X','utf8',str(prog),'--inner',str(place),str(suite)],
                               cwd=parent,timeout=240,stdout=subprocess.PIPE,check=True)
            up=json.loads(res.stdout)
            row,=[x for x in t if x['assembly']==name and x['python']==ver]
            same={k:up[k]==row[k] for k in ('full','coord','features')}
            block=name+'-'+ver
            record=dict(utc=now(),begin=sha(parent/'begin.json'),observation=up,same=same,role=name)
            store(parent/(block+'.json'),record)
            assert all(same.values()) and up['python']==ver and up['program']==sha(prog)
            assert up['pairs']==137 and up['tokens']==16347 and up['spans']==int(row['spans'])
            rows[block]=sha(parent/(block+'.json'))
            print(block,up['used'],up['calls'],up['modules'],same,flush=True)
    store(parent/'done.json',dict(utc=now(),registration=REG,begin=sha(parent/'begin.json'),metadata=code,rows=rows))
    print('Complete',sha(parent/'done.json'))
if __name__=='__main__':
    if not __debug__:raise SystemExit('Do not use -O')
    if sys.argv[1]=='--inner':process(*map(Path,sys.argv[2:]))
    else:run(*(Path(p).resolve() for p in sys.argv[1:]))
