"""Pin both admitted technical lines. No model evaluation or artifact creation in this module."""
from pathlib import Path
import sys,ast,os,base64,importlib.util,json,subprocess,re,zipfile,io,zlib
HOME=Path(__file__).resolve().parent
sys.path.insert(0,str(HOME))
import bundle64 as b,pe64 as pe,compactexe64 as exe
import p6pack64 as xp,m6pack64 as xm
from codec64 import exact_json
from budget128 import local_env
from bundle64 import shafile,sha,read,receipt,json_bytes
PLAN=pe.PLAN
W=HOME.parent
FORM={
 'XP-2982':('P6',xp,'technical-25-p6','c79e0e77464cef0ab478bc49193432573ed2471db66d39f96680740f60890632',
    '27c664953febcd46bf7661f029185708256c74bd89c435f74d9095093242c6c5','e30f833c00fa9d07de05ea39c2f148ff25b587e65000fdeeeecf66213a2af884'),
 'XM-3127':('M6',xm,'technical-26-m6','88b888f89abbb9be868f3634afdfe280c2ae7bc8fdb675dc19b5d04feac5ba15',
    'ec9fefd3248906921b9e7b7a8c807c7ed3faa138a5ac88e3b0dc87b7d78a092e','32806ec595b94024aaad9aaf2c4986c345d76565914bceaa3d01b3c4be854936')}
VERSIONS=list(b.CPYTHONS)
FLAGS=['--noconfirm','--onefile','--console','--noupx','--name','spanver','--paths','.','--collect-data','spanver']
for key in ('torch','transformers','numpy','sklearn','pyarrow'):FLAGS.extend(['--exclude-module',key])
def identity(path):
    path=Path(path)
    assert path.is_absolute() and path.name.lower()!='splits.json'
    payload=read(path)
    return dict(path=str(path),sha256=sha(payload),bytes=len(payload))
def table(paths):
    return [identity(n) for n in sorted(set(paths),key=lambda q:str(q).casefold())]
def anchors(method):
    mode,unit,tag,good,rec,stamp=FORM[method]
    root=HOME/(mode.lower()+'-artifacts')/method/mode/'standard'
    tests=HOME/tag/'complete.json'
    assert shafile(root/b.PACKED)==good and shafile(root/'receipt.json')==rec and shafile(tests)==stamp
    meta=json.loads(read(root/'receipt.json'))
    seen=json.loads(read(tests))
    assert seen['verified'] and seen['checked']==dict.fromkeys(VERSIONS,2) and not seen['errors']
    assert seen['archive']['zip']==meta['zip']==good and meta['name']=='TECH-'+method and meta['demo']
    assert meta['web']==xp.RESULT and meta['bytecode']==VERSIONS and meta['identical_rebuild'] and meta['zip_pass']
    return root,tests,meta
def numerical(method):
    mode,unit,*_=FORM[method]
    plugin,full=unit.xm.example()
    if method=='XP-2982':active,detail=unit.xm.check(full,'P3')
    else:active,detail=unit.xm.check(full)
    assert sha(exact_json(full))==unit.xm.WEIGHTS
    assert full['recipe']==unit.xm.RECIPE and active['theta']==full['theta']
    cfg=b.wrapper.configuration64(active,full['theta'],method)
    return plugin,full,detail,cfg
def graph(meta):
    """Static closure of build scripts, including explicitly launched child source files."""
    pending={'release64.py','release_inputs64.py','pe64.py','compactexe64.py','p6pack64.py','m6pack64.py','byte64.py',
        'sre64.py','shell64.py','bundle64.py','budget128.py','standard64.py','compact64.py','xnpack64.py'}
    for group in ('sources','link_programs'):
        for name,expected in meta[group].items():
            assert shafile(HOME/name)==expected
            pending.add(name)
    picked=set()
    while pending:
        name=pending.pop()
        if name in picked:continue
        path=HOME/name
        assert path.parent==HOME
        picked.add(name)
        for node in ast.walk(ast.parse(read(path))):
            refs=[]
            if isinstance(node,ast.Import):refs=[q.name.split('.')[0]+'.py' for q in node.names]
            if isinstance(node,ast.ImportFrom) and node.module:refs=[node.module.split('.')[0]+'.py']
            if isinstance(node,ast.Constant) and type(node.value) is str and re.fullmatch(r'[a-z][a-z0-9_]*64[.]py',node.value):
                refs=[node.value]
            for script in refs:
                if script not in picked and (HOME/script).is_file():pending.add(script)
    return table(HOME/name for name in picked)
def environments():
    pe.require()
    from importlib.metadata import distribution
    dist=[]
    for name,version in pe.VERSIONS.items():
        provider=distribution(name)
        folders=[Path(provider.locate_file(q)) for q in provider.files if q.name in ('METADATA','RECORD') and
                 q.parent.name.endswith('.dist-info') and len(q.parts)==2]
        assert len(folders)==2 and all(pe.SITE in p.parents for p in folders),(name,folders)
        dist.append(dict(name=name,version=version,records=table(folders)))
    interpreters=[]
    code=('import sys,importlib.util,json,zlib,unicodedata,_sre;'
          'print(json.dumps(dict(version=sys.version.split()[0],abi=sys.implementation.cache_tag,platform=sys.platform,'
          'bits=sys.maxsize.bit_length()+1,magic=importlib.util.MAGIC_NUMBER.hex(),unicode=unicodedata.unidata_version,'
          'sre=[_sre.MAGIC,_sre.CODESIZE],zlib=zlib.ZLIB_RUNTIME_VERSION)))')
    for version,py in b.CPYTHONS.items():
        out=subprocess.run([str(py),'-I','-B','-S','-X','utf8','-c',code],cwd=HOME,env=local_env(),capture_output=True,timeout=120,check=True)
        report=json.loads(out.stdout)
        assert report['version']==version and report['bits']==64 and report['platform']=='win32'
        dll=py.parent/('python'+''.join(version.split('.')[:2])+'.dll')
        interpreters.append(dict(**report,binaries=table([py,dll,py.parent/'python3.dll'])))
    assert shafile(exe.BUILDER)==exe.BUILDER_HASH and shafile(exe.ENTRY)==exe.ENTRY_HASH
    assert shafile(pe.CP310)=='3cce33d75d6fdae4e004d0bdf149320b3147482a9caf370079dcb9c191a1b260'
    tools=[exe.BUILDER,exe.ENTRY,pe.READER,pe.PYZ,pe.SITE/'PyInstaller/bootloader/Windows-64bit-intel/run.exe']
    return dict(system=list(sys.getwindowsversion()),interpreters=interpreters,distributions=dist,tools=table(tools),
        zip_stamp=list(b.STAMP),native_epoch=1798243200,native_flags=FLAGS,zip_limit=b.CAP,exe_limit=exe.CAP,
        hashseed='0',cpu_mask=128,job_bytes=3221225472)
def prepare(method):
    if method not in FORM:raise ValueError('Unexpected method')
    mode,unit,tag,*_=FORM[method]
    unit.check_plan()
    pe.require()
    root,tests,meta=anchors(method)
    plugin,full,detail,cfg=numerical(method)
    assert meta['reduction']==json.loads(receipt(detail))
    assert meta['assembly_inputs']=={'spanver/'+name:sha(content) for name,content in plugin.items()}
    assert meta['theta']==sha(json_bytes(full['theta']))
    original=b.initial(b.SOURCE)
    assert meta['source_listing']==sha(b.listing(original))
    controls=[root/b.PACKED,root/'receipt.json',tests,tests.parent/'registration.json',tests.parent/'page-audit.json']
    source=[b.SOURCE/n for n in original]+[b.SOURCE/'Q-18651.json']
    core=W/'xm/transport/spanver'
    model=[core/n for n in xm.xm.SOURCES]+[core/'entry63.py',W/'xm/models/XM-3127.json']
    if method=='XP-2982':
        model.extend([W/'xp/xp64.py',W/'xp/models/XP-2982.json'])
        reference=HOME/'p4-artifacts/XP-2982/P4/standard/app/spanver/product.py'
        assert shafile(reference)==xp.project64.FORM
        controls.append(reference)
    browser=[xp.SCRIPT,xp.COMPAT/'web.py']
    programs=graph(meta)
    plans=table([*HOME.glob('plan*.md'),HOME/'correction-legacy.md'])
    raw=exact_json(cfg)
    candidate=dict(schema=cfg['schema'],method=method,mode=mode,recipe=full['recipe'],version=b.VERSION,
        model_json=sha(raw),theta=sha(json_bytes(full['theta'])),plugin_model=sha(json_bytes(cfg['model'])),full=detail['full'],
        active=detail['active'],reduction=detail,long=cfg['long'],limits=list(b.wrapper.LIMITS),calibration=b.wrapper.CI,
        entry63=b.wrapper.E2_SOURCE,web=xp.RESULT,linked_source=meta['assembly_inputs'],wrapper=plugin['plugin64.py'].decode('ascii'))
    ref=dict(zip=meta['zip'],product=meta['product'],model_json=meta['model_json'],model_packed=meta['model_packed'],
        resource=meta['asset']['payload'],graph=(meta['training_graph'] or {}).get('graph_sha'),controls=table(controls))
    assert candidate['model_json']!=ref['model_json']
    value=dict(schema='release-input.1',procedure=PLAN,root=str(HOME),method=method,configuration=candidate,
        sources=dict(original=table(source),plugin=table(model),browser=table(browser),programs=programs,plans=plans),
        environment=environments(),engineering=ref,acceptance=False,approved_build=False)
    return json.loads(receipt(value))
def verify(data,expected,method,current=None):
    if not re.fullmatch('[0-9a-f]{64}',expected) or sha(data)!=expected:raise ValueError('Untrusted input SHA-256')
    fresh=prepare(method) if current is None else current
    if method not in FORM or fresh['method']!=method or receipt(fresh)!=data:raise ValueError('Input changed or wrong method')
    return fresh
