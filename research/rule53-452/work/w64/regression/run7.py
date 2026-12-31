"""R64.7. No imports from product code. All controlled outputs are new files on F."""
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
        assert h(HERE/'pinned'/path)==sha
    assert tree(HERE/'pinned')==inputs
    vendor=vendor_inventory()
    assert tree(HERE/'vendor')==vendor
    req={p:h(REPO/p) for p in ['requirements-train.txt','requirements-ci.txt']}
    assert req=={'requirements-train.txt':'0b548c398b4aba2101ff7b6ff213e1020efc52d302d87eb876963aa86172355e',
                 'requirements-ci.txt':'f24ebe76a695f781bda3af50a2392c195a81467e94c3d4bacd14599030b06dcf'}
    pinned={
        'plan-fix6.md':'f8094274a46293d3f036c53747ef714af00fcd078374206d16c27d60fff4bd0c',
        'plan-fix6-group.md':'3ac7b4e660894d5e54335a3166759ff21b0749236dcb5d007f6a07b44eb92547',
        'plan-fix6-numbers.md':'8929880b6499d128878a083475391c09d64ae9c19688b17e724b8bb5da872756',
        'paired7.py':'e8d21f04f2a79f12837e39980e0875157240129ba7296c3a2b8993364641f3a0',
        'lexical7.py':'971c88667ff2556ed6cf621255987debae8d34123301414ab2e81fe207a90c49',
        'ancestry7.py':'d2ffdb340e96fff7b9a76567750599bab191d5123a081ea4530872e11995416d',
        'numerical7.py':'23b3c087816c1f503f328d59e6d53afde36b325a80ab6aa37007a9183b16e5ca',
        'scope6.py':'fb58d029ad4aad0570c4347bc2f78653e18bbfa1447e5845e8c96147d48e86b5',
        'manifest4.json':'f1a31ccd42348a6e3508ab32beabe3aeb1b291c349ae58295f86dfee1e9b5984',
        'manifest5.json':'ffc5c1c0ec95a64ebb7a76d98e981030ed938d6bd284e5b466e4b1be4b8ae077',
        'manifest6.json':'061c1fcedbd57f9be9354bd1da59caf0d7041196e694c4b469098da230d6f8ea',
        'admissions5.json':'3b0f753d2f540f45cb8bb713cc49096b1a20368db5400a0755af0c31fae3b7b1',
        'HANDOFF5.md':'0a5d2bfd250a09e44e520b7175f249d4e5a08b89aedf63319667bfdcd8941d49',
        'plan-fix6-adapter.md':'af6996eba52556634a24a1fe555df1c4a8b7da663ee3799c605f805752ac85f6',
        'technical7.json':'d6cd2379463168cd8e1b9bc5e21b48ff1c1f5109a8523071bb117227ea901d4a',
        'admit7.py':'8776b7cf95721cc754dd6aebc2f9f8ae5c1a4343b2b6aea9896f6916fab0b0f7',
        'plan-fix6-control.md':'3769f6001df3ca78910a0577be94fbac89d01d864a2387c4983273bfd0a420b6',
        'admit7b.py':'7c58f7b5d2ed87bb3709a8de9e0127435680d30788a9f30d7910e2815760cbef',
        'plan-fix6-inputs.md':'016cbc351fc2165912e25f182aa39f1b44b16114e734ca15ace2b0b4dba4dadf',
        'registration7.json':'635e0aed4b8f17a139cfedf58431bb71b3a935be70347a2310a17f94f3832a6a',
        'format7.py':'08e2692669d6439bd3bff597755443ab0e9f6ed1228660b584bb82c131709d0e',
        'identity7.py':'b8be4e034c7dc6231bc003ace717063d3bae38ec899c3df9ae49249c22f40a13'}
    assert all(h(safe(HERE/n))==d for n,d in pinned.items())
    frozen=read(HERE/'manifest5.json')
    previous=read(HERE/'manifest4.json')
    assert all(h(safe(HERE/n))==d for n,d in frozen['controls'].items())
    assert all(frozen['controls'][n]==d for n,d in previous['controls'].items())
    assert frozen['inputs']==previous['inputs']==inputs and frozen['nodes']==previous['nodes']==nodes()
    assert frozen['vendor']==previous['vendor']==vendor and frozen['pth']==previous['pth']==config
    assert all(frozen[k]==previous[k] for k in ('head','pytest','requirements','subprocess','python','real_inputs','ci_equivalent'))
    assert safe(HERE/'peptemp7').is_dir()
    assert not (HERE/'__pycache__').exists()
    import format7 as f
    assert f.PREVIOUS==pinned['manifest5.json'] and f.names()==frozen['allowlist']
    controls={**frozen['controls'],**pinned,'run7.py':h(safe(HERE/'run7.py'))}
    return dict(revision='R64.7',head=HEAD,controls=controls,inputs=inputs,nodes=nodes(),python=PY,pth=config,
                subprocess=h(lib/'subprocess.py'),pytest='9.2.0',requirements=req,ci_equivalent=False,real_inputs=0,
                vendor=vendor,allowlist=f.names(),formats=f.setup(),previous=f.PREVIOUS)
def values(item):
    if isinstance(item,str):yield item
    if isinstance(item,list):
        for x in item:yield from values(x)
    if isinstance(item,dict):
        for x in item.values():yield from values(x)
def inspect_archive(zp,lock,lock_sha,manifest):
    import format7 as f,page_assertions
    for p in [zp,lock]:
        safe(p,BASE)
        assert p.is_file() and (p.is_relative_to(W) or p.is_relative_to(BASE/'outputs/wave64'))
        assert not BLOCK.search(p.as_posix()) and 'artifacts' not in [q.lower() for q in p.parts]
    assert zp.suffix.lower()=='.zip' and 0<zp.stat().st_size<=600_000
    assert lock.suffix.lower()=='.json' and lock.stat().st_size<32_000_000
    assert h(lock)==lock_sha and re.fullmatch('[a-f0-9]{64}',lock_sha)
    def unique(items):
        assert len(dict(items))==len(items)
        return dict(items)
    record=json.loads(lock.read_bytes(),object_pairs_hook=unique)
    assert record.get('mode')!='rehearsal'
    approved=set(values(record))
    payload=zp.read_bytes()
    zh=digest(payload)
    former=[entry for name in ('manifest3.json','manifest4.json','manifest5.json','manifest6.json') for entry in read(HERE/name)['formats']['technical'].values()]
    assert zh!=TECH and zh not in {sub['zip'] for sub in [*f.PINS.values(),*former]}
    assert {zh,h(HERE/'manifest7.json'),h(HERE/'admissions7.json')}<=approved
    files=f.unpack(payload,manifest['allowlist'])
    all_hashes,details,_=f.validate(files,manifest,approved=approved)
    primary=f.primary(record,details['model'],zp.relative_to(BASE).as_posix(),zh,f.PINS[details['variant']])
    assert primary['input_sha256']==details['input_sha256']
    for proof in ('manifest7.json','admissions7.json'):
        assert record['pinned'].get('work/w64/regression/'+proof)==h(safe(HERE/proof))
    web=top_literals(files['spanver/web.py'],'PAGE')
    ui=page_assertions.check(HERE/'pinned/tests/test_api.py',web)
    assert ui['passed']==10
    assert h(zp)==zh and h(lock)==lock_sha and h(HERE/'manifest7.json')==digest(encode(manifest))
    assert h(HERE/'admissions7.json') in approved
    bytecode=[k for k in files if k.endswith(('.pyc','.pyo')) or '__pycache__/' in k]
    assert set(bytecode)==set(f.CACHES.values())
    launch={key:data for key,data in files.items() if key not in bytecode}
    assert len(launch)==84
    identity=dict(technical=False,model=details['model'],zip=zh,lock=lock_sha,manifest=h(HERE/'manifest7.json'),
                  primary=primary,admissions=h(HERE/'admissions7.json'),
                  members=all_hashes,bytecode_not_staged=bytecode,static_assertions=ui,admission=details)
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
    assert identity['manifest']==h(HERE/'manifest7.json') and raw['guard_active']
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
    mode.add_argument('--admissions',action='store_true')
    mode.add_argument('--zip',type=Path)
    mode.add_argument('--verify',choices=['confirmation'])
    p.add_argument('--lock',type=Path)
    p.add_argument('--lock-sha')
    p.add_argument('--preflight',action='store_true')
    opts=p.parse_args()
    if opts.zip:assert opts.lock and opts.lock_sha
    else:assert not opts.lock and not opts.lock_sha
    snapshot=prepare()
    if opts.prepare:
        print('R64.7',put(HERE/'manifest7.json',encode(snapshot),True),len(snapshot['vendor']),'deps',len(snapshot['nodes']),'nodes')
        return 0
    assert safe(HERE/'manifest7.json').read_bytes()==encode(snapshot)
    if opts.verify:return verify(HERE/opts.verify,snapshot)
    if opts.admissions:
        import admit7b
        report=admit7b.matrix(snapshot)
        print('static admissions',put(HERE/'admissions7.json',encode(report),True),report['totals'])
        return 0
    evidence=read(safe(HERE/'admissions7.json'))
    keys=set(snapshot['formats']['technical'])
    assert evidence['manifest']==h(HERE/'manifest7.json') and evidence['revision']=='R64.7'
    assert evidence['totals']==dict(technical_passed=len(keys),negative_rejected=len(keys)*66,unexpected=0)
    assert set(evidence['results'])==keys and not any(evidence[k] for k in ('pytest_runs','product_executions','release_runs','client_runs'))
    assert evidence['test_scope']==snapshot['formats']['test_scope']['counts'] and evidence['issuer']=='R45' and evidence['cache_count']==4
    for key,x in evidence['results'].items():
        assert x['technical_only'] and x['accepted']==1 and x['rejected']==66 and not x['unexpected']
        assert len(set(y['case'] for y in x['negative']))==len(x['negative'])==66
        assert all(y['rejected'] and y['expected']==y['observed'] for y in x['negative'])
        pos=x['positive']
        assert pos['variant']==key and pos['zip']==snapshot['formats']['technical'][key]['zip']
        assert pos['dag']==snapshot['formats']['identity'][key]['dag'] and pos['members']==86 and pos['page_checks']==10
        assert pos['rename_in_memory_only'] and pos['primary_metadata_only'] and pos['clientsnext']['control']==snapshot['formats']['clients']['manifest']
        assert pos['input_sha256']==snapshot['formats']['technical'][key]['r45']
        assert pos['runtime']==snapshot['formats']['identity'][key]['table']
        assert pos['lexical']==snapshot['formats']['identity'][key]['lexical']
        assert pos['program_count']==70 and pos['edits']['identical_recovery']
        assert set(pos['pycs'])=={'310','312'} and all(t['equal'] for t in pos['pycs'].values())
    identity,launch=inspect_archive(opts.zip,opts.lock,opts.lock_sha,snapshot)
    print('preflight',identity['model'],identity['zip'],identity['manifest'],identity['static_assertions']['passed'],'of 10 static')
    if opts.preflight:return 0
    return execute(HERE/'confirmation',snapshot,identity,launch)
if __name__=='__main__':raise SystemExit(main())
