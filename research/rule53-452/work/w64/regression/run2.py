"""R64.2. No imports from product code. All controlled outputs are new files on F."""
import sys, os, re, json, hashlib, zipfile, stat, ast, collections, datetime, argparse, subprocess
from pathlib import Path
HERE=Path(__file__).resolve().parent
W=HERE.parent
BASE=W.parents[1]
REPO=BASE/'work/repo'
DEPS=BASE/'resources/libraries/pythonlibLocal'
SAMPLE=W/'runtime/p3-artifacts/XP-2982/P3/standard/spanver-0.4.1.zip'
TECH='64d76a178d754b8799237e184d64324f8e12f0eacb98d74af511d414a61a6ea4'
HEAD='735172a0af234c1379d8635ccd96041cb58d3e12'
PY='c42d93504af87179011bdf7cbd81a1fd1e834ce8df36e49e34f12148e32c368d'
PLAN='777ea60ec1fb2c9ce16a5f853ae28fd229be9b94f339e672c336821d7e95c8ad'
PAGE_TEST='88cb3af8971c76b697cb25184578875e625cf1a8ed9a00d5253df929bfacb932'
VENDOR=('colorama','iniconfig','packaging','pluggy','pygments','pytest','_pytest')
SET='cli module detector evaluate token_ranges types decode snap locate entity_support logic_support precision product34'.split()
PRODUCT='test_exact_numeric_bounds_and_order test_parity_and_clean_result test_polarity test_feature_geometry test_invalid_inputs'.split()
RULES='pytest.ini conftest.py tests/conftest.py tests/isolation/sitecustomize.py tests/isolation/unit_data_guard.py'.split()
BLOCK=re.compile(r'(?i)(?:splits\.json|\.jsonl|(?:^|[/_.-])(?:val|held|protected|test301|extra|M7|M8|dataset)(?:\d|[/_.-]|$))')
assert __debug__ and sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode
assert HERE==Path('F:/Smarty_Chumkov_work/work/w64/regression') and sys.version_info[:3]==(3,12,14) and os.name=='nt'
sys.path.insert(0,str(HERE))
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def digest(b):return hashlib.sha256(b).hexdigest()
def h(p):return digest(Path(p).read_bytes())
def encode(obj):return (json.dumps(obj,sort_keys=True,ensure_ascii=False,allow_nan=False,separators=(',',':'))+'\n').encode('utf-8')
def read(p):return json.loads(Path(p).read_bytes())
def safe(p,root=HERE):
    p=Path(p)
    assert p.resolve()==p and root.drive.upper()=='F:' and p.is_relative_to(root)
    q=root
    for part in ('',*p.relative_to(root).parts):
        assert not part.endswith(('.',' ')) and ':' not in part
        if part:q=q/part
        if q.exists():
            t=q.lstat()
            assert not q.is_symlink() and not (t.st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT)
            if q.is_file():assert t.st_nlink==1
    return p
def put(p,data,existing=False):
    p=safe(p)
    if p.exists():
        assert existing and p.read_bytes()==data
    else:
        p.parent.mkdir(parents=True,exist_ok=True)
        with p.open('xb') as f:f.write(data)
    assert h(p)==digest(data)
    return h(p)
def tree(p):
    return {f.relative_to(p).as_posix():h(f) for f in sorted(p.rglob('*')) if f.is_file()}
def top_literals(data,key):
    obj,=[x for x in ast.parse(data).body if isinstance(x,ast.Assign) and isinstance(x.targets[0],ast.Name) and x.targets[0].id==key]
    return ast.literal_eval(obj.value)
def nodes():
    result=[]
    for part in SET:
        name='tests/test_'+part+'.py'
        src=(HERE/'pinned'/name).read_bytes()
        fns=[t.name for t in ast.parse(src).body if isinstance(t,ast.FunctionDef) and t.name.startswith('test_')]
        if part=='product34':
            assert fns==PRODUCT+['test_loopback_only','test_http_robustness','test_long_document_and_last_character']
            fns=PRODUCT
        result.extend(name+'::'+fn for fn in fns)
    assert len(result)==len(set(result))==70
    return result
def source_pins():
    verified=dict(row.split() for row in (HERE/'source.sha256').read_text(encoding='ascii').splitlines())
    assert set(verified)==set(RULES+['tests/test_'+part+'.py' for part in [*SET,'api']])
    assert len(verified)==19
    return verified
def vendor_inventory():
    paths=[DEPS/'py.py']
    for pkg in VENDOR:
        paths += [p for p in sorted((DEPS/pkg).rglob('*.py')) if not any(t in ('tests','testing','test') for t in p.relative_to(DEPS/pkg).parts)]
    raw={p.relative_to(DEPS).as_posix():h(p) for p in paths}
    assert raw['pytest/__init__.py']=='df9445a69f8fa85f8f0569c3b166fcd681117cf23ea0924752b1bb314c5d7326'
    assert raw['_pytest/_version.py']=='1de271849ca82939bcfbbf8ae940a5a07a1a9d00364b2babe4c674b8b67b9e9e'
    assert all(p.resolve()==p and p.is_relative_to(DEPS) for p in paths)
    return raw
def prepare():
    assert h(HERE/'plan-fix1.md')=='60a5c333a2ed0107cdd49b0821487eb78eec2fb95db73aea2e706dfc981441bf'
    assert h(HERE/'plan.md')==PLAN and h(HERE/'page_assertions.py')==PAGE_TEST
    assert h(Path(sys.executable))==PY
    lib=Path(sys.executable).parent/'Lib'
    assert h(lib/'subprocess.py')=='85d29b2bf0249f5436838298c9a60ee93508b1102e9ac43b001f8a7e7ae8f375'
    config={p.name:h(p) for p in (lib/'site-packages').glob('*.pth')}
    assert set(config)=={'distutils-precedence.pth'}
    inputs=source_pins()
    for path,sha in inputs.items():
        assert h(REPO/path)==sha
        assert put(HERE/'pinned'/path,(REPO/path).read_bytes(),True)==sha
    assert tree(HERE/'pinned')==inputs
    vendor=vendor_inventory()
    if not (HERE/'vendor').exists():
        for name,sha in vendor.items():assert put(HERE/'vendor'/name,(DEPS/name).read_bytes(),True)==sha
    assert tree(HERE/'vendor')==vendor
    req={p:h(REPO/p) for p in ['requirements-train.txt','requirements-ci.txt']}
    assert req=={'requirements-train.txt':'0b548c398b4aba2101ff7b6ff213e1020efc52d302d87eb876963aa86172355e',
                 'requirements-ci.txt':'f24ebe76a695f781bda3af50a2392c195a81467e94c3d4bacd14599030b06dcf'}
    controls={n:h(HERE/n) for n in ('source.sha256','plan.md','plan-fix1.md','run2.py','worker2.py','page_assertions.py')}
    assert h(SAMPLE)==TECH
    with zipfile.ZipFile(SAMPLE) as z:
        files=sorted(z.namelist())
        assert not any(BLOCK.search(x) for x in files)
    return dict(revision='R64.2',head=HEAD,controls=controls,inputs=inputs,nodes=nodes(),python=PY,pth=config,
                subprocess=h(lib/'subprocess.py'),pytest='9.2.0',requirements=req,ci_equivalent=False,real_inputs=0,
                vendor=vendor,allowlist=files,hash_technical=TECH)
def values(item):
    if isinstance(item,str):yield item
    if isinstance(item,list):
        for x in item:yield from values(x)
    if isinstance(item,dict):
        for x in item.values():yield from values(x)
def inspect_archive(zp,lock,lock_sha,demo,manifest):
    import page_assertions
    for p in [zp] if demo else [zp,lock]:
        safe(p,BASE)
        assert p.is_file() and (p.is_relative_to(W) or p.is_relative_to(BASE/'outputs/wave64'))
        assert not BLOCK.search(p.as_posix()) and 'artifacts' not in [q.lower() for q in p.parts]
    assert zp.suffix.lower()=='.zip' and zp.stat().st_size<32_000_000
    zh=h(zp)
    if demo:
        assert zp==SAMPLE and zh==TECH
    else:
        assert zh!=TECH and lock.suffix.lower()=='.json' and lock.stat().st_size<32_000_000
        assert h(lock)==lock_sha and re.fullmatch('[a-f0-9]{64}',lock_sha)
        record=read(lock)
        assert record.get('mode')!='rehearsal'
        approved=set(values(record))
        assert {zh,h(HERE/'manifest2.json')}<=approved
    with zipfile.ZipFile(zp) as z:
        names=set()
        assert len(z.infolist())<=150 and sum(x.file_size for x in z.infolist())<30_000_000
        for x in z.infolist():
            s=x.filename
            assert s in manifest['allowlist'] and not BLOCK.search(s)
            assert not x.is_dir() and not stat.S_ISLNK(x.external_attr>>16)
            assert re.fullmatch(r'[a-zA-Z0-9_.\-/]+',s) and all(t not in ('.','..','') and not t.endswith('.') for t in s.split('/'))
            assert s.casefold() not in names
            names.add(s.casefold())
        files={key:z.read(key) for key in z.namelist()}
    checks={}
    for row in files['SHA256SUMS.txt'].decode('utf8').splitlines():
        sha,name=row.split('  ',1)
        assert name not in checks
        checks[name]=sha
    all_hashes={k:digest(v) for k,v in files.items()}
    assert checks=={k:v for k,v in all_hashes.items() if k!='SHA256SUMS.txt'}
    product=top_literals(files['spanver/product.py'],'NAME')
    assert top_literals(files['spanver/__init__.py'],'__version__')=='0.4.1'
    if demo:assert product=='TECH-XP-2982'
    else:
        assert product in approved and not product.startswith('TECH-')
        assert all_hashes['spanver/web.py']=='0eaefdc4466b3dc37241bd7691a7e7c863ba4a2b35d8d6083ca0459ecf1d6605'
    web=top_literals(files['spanver/web.py'],'PAGE')
    ui=page_assertions.check(HERE/'pinned/tests/test_api.py',web)
    assert h(zp)==zh and h(HERE/'manifest2.json')==digest(encode(manifest))
    bytecode=[name for name in files if name.endswith(('.pyc','.pyo')) or '__pycache__/' in name]
    launch={key:data for key,data in files.items() if key not in bytecode}
    identity=dict(technical=demo,model=product,zip=zh,lock=lock_sha,manifest=h(HERE/'manifest2.json'),
                  members=all_hashes,bytecode_not_staged=bytecode,static_assertions=ui)
    return identity,launch
def child_env(area):
    temp=area/'tmp'
    temp.mkdir()
    env={k:os.environ[k] for k in ('SYSTEMROOT','WINDIR','SYSTEMDRIVE') if k in os.environ}
    env.update(PATH=os.pathsep.join([str(Path(sys.executable).parent),os.path.join(os.environ['SYSTEMROOT'],'System32')]),
               USERNAME='synthetic',PYTHONUTF8='1',PYTHONIOENCODING='utf-8',PYTHONNOUSERSITE='1',PYTHONDONTWRITEBYTECODE='1',
               PYTEST_DISABLE_PLUGIN_AUTOLOAD='1',PYTHONPATH=os.pathsep.join(map(str,(area/'tree/tests/isolation',area/'tree',HERE/'vendor'))))
    for key in ('TMP','TEMP','TMPDIR','TMPDIR_LOCAL','HOME','APPDATA','LOCALAPPDATA','USERPROFILE','XDG_CACHE_HOME','PIP_CACHE_DIR'):
        env[key]=str(temp)
    return env
def execute(area,manifest,identity,launch):
    root=area/'tree'
    safe(area).mkdir()
    put(area/'identity.json',encode(identity))
    for name,b in launch.items():put(root/name,b)
    for name,sha in manifest['inputs'].items():
        if name!='tests/test_api.py':
            assert put(root/name,(HERE/'pinned'/name).read_bytes())==sha
    put(area/'nodes.json',encode(manifest['nodes']))
    assert put(area/'worker.py',(HERE/'worker2.py').read_bytes())==manifest['controls']['worker2.py']
    before=tree(root)
    assert not any(k.endswith('.pyc') for k in before)
    env=child_env(area)
    args=[sys.executable,'-s','-B','-X','utf8',str(area/'worker.py')]
    put(area/'start.json',encode(dict(utc=now(),nodes=h(area/'nodes.json'),identity=h(area/'identity.json'),tree=before,
                                    python=h(Path(sys.executable)),args=args,env=env)))
    result=subprocess.run(args,cwd=root,env=env,capture_output=True,timeout=200,creationflags=subprocess.CREATE_NO_WINDOW)
    put(area/'stdout.txt',result.stdout)
    put(area/'stderr.txt',result.stderr)
    put(area/'exit.json',encode({'utc':now(),'returncode':result.returncode}))
    if not (area/'pytest.json').exists():
        print('Worker produced no completion record',result.returncode)
        print(result.stderr.decode('utf-8','replace')[-1800:])
        print(result.stdout.decode('utf-8','replace')[-850:])
        return 3
    return verify(area,manifest,True)
def verify(area,manifest,new=False):
    assert safe(area).is_dir()
    run=read(area/'start.json')
    identity=read(area/'identity.json')
    raw=read(area/'pytest.json')
    assert run['identity']==h(area/'identity.json') and run['nodes']==h(area/'nodes.json')
    assert identity['manifest']==h(HERE/'manifest2.json') and raw['guard_active']
    assert raw['collected']==manifest['nodes']==read(area/'nodes.json')
    assert set(raw['reports'])==set(manifest['nodes'])
    assert not raw['collection_errors'] and not raw['additional_audit_signals'],raw['additional_audit_signals']
    assert raw['exitcode']==read(area/'exit.json')['returncode']
    assert not any((area/'tree/spanver').rglob('*.pyc'))
    for n,h0 in run['tree'].items():assert h(area/'tree'/n)==h0
    assert tree(area/'tree/spanver')=={n[len('spanver/'):]:d for n,d in run['tree'].items() if n.startswith('spanver/')}
    for d in raw['origins'].values():assert d['sha256']==identity['members'][d['path']]
    assert 'spanver.product' in raw['origins'] and 'spanver.evaluate' in raw['origins']
    statuses={}
    for n,r in raw['reports'].items():
        if all(r.get(k,{}).get('outcome')=='passed' for k in ('setup','call','teardown')):
            status='passed'
        elif any(x['outcome']=='skipped' for x in r.values()):status='skipped'
        elif any('unit_data_guard.py' in x.get('message','') for x in r.values()):status='guard_error'
        elif r.get('call',{}).get('outcome')=='failed':status='failed'
        else:status='error'
        statuses[n]=status
    sums=dict(collections.Counter(statuses.values()))
    groups={k:dict(collections.Counter(v for n,v in statuses.items() if n.split('::')[0]==k)) for k in sorted(set(n.split('::')[0] for n in statuses))}
    hashes={name:h(area/name) for name in ['start.json','identity.json','nodes.json','worker.py','exit.json','stdout.txt','stderr.txt','pytest.json']}
    summary=dict(technical=identity['technical'],model=identity['model'],manifest=identity['manifest'],zip=identity['zip'],nodes=len(statuses),
                 files=hashes,groups=groups,node_status=statuses,totals=sums,pytest_exit=raw['exitcode'],static_page_passed_of_10=identity['static_assertions']['passed'],
                 imports=len(raw['origins']),readme='Static page checks and pytest results are separate. No contract metrics evaluated.')
    if new:put(area/'summary.json',encode(summary))
    assert read(area/'summary.json')==summary
    print(area.name,h(area/'summary.json'),sums,summary['static_page_passed_of_10'],'of 10 static',summary['imports'],'modules')
    print({n:x for n,x in statuses.items() if x!='passed'})
    if new and (sums.get('passed')!=len(statuses) or raw['exitcode'] or summary['static_page_passed_of_10']!=10):return 2
    return 0
def main():
    p=argparse.ArgumentParser()
    mode=p.add_mutually_exclusive_group(required=True)
    mode.add_argument('--prepare',action='store_true')
    mode.add_argument('--demo',action='store_true')
    mode.add_argument('--zip',type=Path)
    mode.add_argument('--verify',choices=['technical2','confirmation'])
    p.add_argument('--lock',type=Path)
    p.add_argument('--lock-sha')
    p.add_argument('--preflight',action='store_true')
    opts=p.parse_args()
    if opts.zip:assert opts.lock and opts.lock_sha
    else:assert not opts.lock and not opts.lock_sha
    snapshot=prepare()
    if opts.prepare:
        print('R64.2',put(HERE/'manifest2.json',encode(snapshot),True),len(snapshot['vendor']),'deps',len(snapshot['nodes']),'nodes')
        return 0
    assert (HERE/'manifest2.json').read_bytes()==encode(snapshot)
    if opts.verify:return verify(HERE/opts.verify,snapshot)
    identity,launch=inspect_archive(SAMPLE if opts.demo else opts.zip,opts.lock,opts.lock_sha,opts.demo,snapshot)
    print('preflight',identity['model'],identity['zip'],identity['manifest'],identity['static_assertions']['passed'],'of 10 static')
    if opts.preflight:return 0
    return execute(HERE/('technical2' if opts.demo else 'confirmation'),snapshot,identity,launch)
if __name__=='__main__':raise SystemExit(main())
