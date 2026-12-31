"""Static identities for the R32 controller. Does not package a ZIP or launch a model."""
from pathlib import Path
import sys,ast,os,base64,importlib.util,json,subprocess,re,zipfile,io,zlib
ROOT=Path(__file__).resolve().parent
HOME=ROOT.parent
W=HOME.parent
LEAN=HOME/'light28'
sys.path[:0]=[str(ROOT),str(HOME),str(LEAN)]
import bundle64 as b,pe64 as pe,compactexe64 as exe,release_inputs64 as previous,native32 as native
import p6pack64 as xp,m6pack64 as xm,p3adapter64 as xp_adapter,lossless
from codec64 import exact_json
from budget128 import local_env
from bundle64 import shafile,sha,read,receipt,json_bytes
PLAN=native.PLAN
FORM={
 'XU-4843':('L29','light29','two','06a8ec78563e0a4712952da20d84d48a1b25870ce524b2ea51197bbb8faf8fe4',
    'c51b3b5cde7f870e801097ce72332452e0832445aed324ce158bf3b2a7584e57',
    '5add8ea9bc502050776a33325627ff7b02fafff06b95ea1b09b4bafbe6ac3b4d',
    'b0a275cdc2af536f2116efb41640a7b2517da1d0e0d368ebd1a86c26f140da41'),
 'XM-3127':('L30','light29','one','4fdfe68efcb8f610741c3190f811f1d5da27c921fa4cf6f7f760fbf7d0fbd521',
    '519133501f6ccd7fd4ed38741934edd2471690f743356e0071278dd6ab887fb7',
    '929dde72905a87abc09f65ae11f95ed29c589a5ff237f69c124da7ed077fdae7',
    '929dde72905a87abc09f65ae11f95ed29c589a5ff237f69c124da7ed077fdae7'),
 'XX-1208':('L31','light31','one','28da1730840455abb1db960bc90e21d22f2d9ae684c63cb0c6ed7499959f218d',
    '3cc2e94277874219f7b815c86c42240632132761b3112b2f5031e36e77ec926c',
    '6e2b573a4867e4e2eae5ce92cfdf58e2150189c7f7dd138bbd207e7e4a934756',
    '38ecf5cc8ad2617149c05f9262bc7f296334acffb74a13ad37e7e229dbc30701')}
VERIFY={'light29':'d116667d06a06f65b06abb5c0eaddbd34ae7ea7af208df04380b8e3c61a30655',
        'light31':'a49f8903254a2e2511aeb3e02564eec807aa472f8ff41862bc5de3ca831833dd'}
RECIPE={'XU-4843':[1,12,0,.70,3],'XM-3127':[12,.70,7],'XX-1208':[2,1,1,0,1,1,2]}
SYS=['release32b.py','bind32b.py','container32b.py','native32.py']
VERSIONS=list(b.CPYTHONS)
FLAGS=previous.FLAGS
identity=previous.identity
table=previous.table
def anchors(method):
    mode,family,run,good,rec,full,active=FORM[method]
    lab=HOME/family
    pointer=lab/run/mode/'selected.json'
    data=json.loads(read(pointer))
    root=lab/data['path']
    tests=lab/'audit-a/summary.json'
    location={'L29':'plugin-both','L30':'product','L31':'product'}[mode]
    assert root==lab/run/mode/location/method/mode/'standard'
    assert data['sha256']==good and data['receipt']==rec and data['count']==data['shell']['files_ok']==86
    assert data['deterministic'] and data['checked'] and data['exe_preflight'] and data['shell']['success']
    assert shafile(root/b.PACKED)==good and shafile(root/'receipt.json')==rec and shafile(tests)==VERIFY[family]
    meta=json.loads(read(root/'receipt.json'))
    seen=json.loads(read(tests))
    assert not any(seen[k] for k in ('release','official','speed','exe_launch','full_training'))
    info=seen['report'][mode]
    assert info['archive']==good and info['receipt']==rec and info['fingerprints']
    samples=info['reports']
    assert len(samples)==4 and len({x['sha'] for x in samples.values()})==1
    assert {(v['python'],v['kind']) for v in samples.values()}=={(v,k) for v in VERSIONS for k in ('standard','portable')}
    for key,x in samples.items():
        assert read(tests.parent/mode/(key+'.json'))==receipt(x)
        assert x['checks']['original']==105 and x['checks']['artificial']==16 and x['checks']['channels']==30590
        assert x['checks']['public_units']==2 and x['checks']['length_cases']==4
        assert x['edits']['total']==35 and x['cli']['commands']==5
    assert meta['zip']==good and meta['name']=='TECH-'+method and meta['demo']
    assert meta['web']==xp.RESULT and meta['bytecode']==VERSIONS and meta['identical_rebuild'] and meta['zip_pass']
    assert meta['reduction']['full']==full and meta['reduction']['active']==active
    assert meta['reduction']['recipe']==RECIPE[method] and meta['link']['mode']==mode
    return root,tests,meta
def note(meta):
    return meta['l31' if meta['link']['mode']=='L31' else 'l29']
def numerical(method):
    mode,family,run,good,rec,full_sha,active_sha=FORM[method]
    folder=W/method.split('-')[0].lower()
    path=folder/'models'/(method+'.json')
    raw=read(path)
    assert sha(raw)==full_sha
    full=json.loads(raw)
    assert exact_json(full)==raw and full['recipe']==RECIPE[method]
    if mode=='L30':
        active,old=xp_adapter.xm.check(full)
    else:
        k='joint' if mode=='L29' else 'locator'
        prior=dict(full,recipe=[12,0,.70,3])
        pair=prior.pop(k)
        assert len(pair)==2 and sha(exact_json(prior))==xp_adapter.WEIGHTS
        core,old=xp_adapter.check(prior,'P3')
        if mode=='L29':
            assert all(list(map(len,row))==[54,54,55,55,69,69,70] for row in pair)
            projection=[None,pair[1]]
        else:
            for rank,heads in pair:
                assert len(rank)==42 and len(heads)==2 and all(list(map(len,h))==[42]*3 for h in heads)
            projection=[None,[pair[1][0],[None,pair[1][1][1]]]]
        active=dict(full,forest=core['forest'],**{k:projection})
        assert exact_json(dict(active,forest=full['forest'],**{k:pair}))==raw
    assert sha(exact_json(active))==active_sha
    cfg=b.wrapper.configuration64(active,full['theta'],method)
    return path,full,active,cfg
def binding(method,meta):
    """Bind the virtual caller of the P6/M6 template separately from the actual exported plugin."""
    mode,family,run,*_=FORM[method]
    lab=HOME/family
    record=note(meta)
    assert record['mode']==mode and record['edits']==native.F29
    assert shafile(lab/'plan.md')==record['plan']
    assert all(shafile(lab/k)==v for k,v in record['implementation'].items())
    assert record['tests']==shafile(W/'edits/edcheck.py')
    assert record['deflate']==lossless.setup()
    assert shafile(LEAN/'encode.cjs')=='018b70fccaa878d7dd19bec3560a062519ef92b0dd6da511c604e6711985a1f6'
    if mode=='L29':
        assert record['location_plan']==shafile(lab/'plan-c.md') and record['location_program']==shafile(lab/'layout_c2.py')
    t='xm' if mode=='L30' else 'xp'
    virtual=('from .'+t+'64 import infer64\n').encode('ascii')
    folder=W/method[:2].lower()/('transport' if mode=='L30' else 'core')/'spanver'
    paths=[folder/n for n in sorted(record['scripts'])]
    assert all(shafile(folder/n)==h for n,h in record['scripts'].items())
    if mode=='L30':paths.append(folder/'entry63.py')
    assert shafile(folder/'entry63.py')==meta['entry63']
    paths.extend([native.EDITS,W/'edits/edcheck.py'])
    for key,expected in meta['assembly_inputs'].items():
        name=key.split('/')[1]
        if name=='plugin64.py':assert expected==sha(virtual)
        elif name=='adjust.py':assert expected==native.F29
        else:assert expected==shafile(folder/name)
    if mode!='L30':
        paths.extend([W/'xp/models/XP-2982.json',W/method[:2].lower()/(method[:2].lower()+'64.py')])
        assert shafile(paths[-2])==xp_adapter.WEIGHTS and shafile(paths[-1])==shafile(folder/paths[-1].name)
    paths.append(W/'xm/models/XM-3127.json')
    assert shafile(paths[-1])==xp_adapter.xm.WEIGHTS
    return paths,virtual.decode()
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
        out=subprocess.run([str(py),'-I','-B','-S','-X','utf8','-c',code],cwd=ROOT,env=local_env(ROOT/'scratch'),capture_output=True,timeout=120,check=True)
        report=json.loads(out.stdout)
        assert report['version']==version and report['bits']==64 and report['platform']=='win32'
        dll=py.parent/('python'+''.join(version.split('.')[:2])+'.dll')
        interpreters.append(dict(**report,binaries=table([py,dll,py.parent/'python3.dll'])))
    assert shafile(exe.BUILDER)==exe.BUILDER_HASH and shafile(exe.ENTRY)==exe.ENTRY_HASH
    assert shafile(pe.CP310)=='3cce33d75d6fdae4e004d0bdf149320b3147482a9caf370079dcb9c191a1b260'
    tools=[exe.BUILDER,exe.ENTRY,pe.READER,pe.PYZ,pe.SITE/'PyInstaller/bootloader/Windows-64bit-intel/run.exe']
    tools.extend([lossless.NODE,pe.SITE/'PyInstaller/archive/writers.py',pe.SITE/'PyInstaller/building/utils.py'])
    return dict(system=list(sys.getwindowsversion()),interpreters=interpreters,distributions=dist,tools=table(tools),
        zip_stamp=list(b.STAMP),native_epoch=1798243200,native_flags=FLAGS,zip_limit=b.CAP,exe_limit=exe.CAP,
        hashseed='0',cpu_mask=128,job_bytes=3221225472)
def prepare(method):
    if method not in FORM:raise ValueError('Unexpected method')
    mode,family,run,*_=FORM[method]
    native.require()
    xp.check_plan()
    xm.check_plan()
    root,tests,meta=anchors(method)
    path,full,active,cfg=numerical(method)
    model,virtual=binding(method,meta)
    model.append(path)
    assert meta['theta']==sha(json_bytes(full['theta']))
    assert meta['plugin_model']==sha(json_bytes(active))
    assert meta['model_json']==sha(exact_json(dict(cfg,name='TECH-'+method)))
    original=b.initial(b.SOURCE)
    assert meta['source_listing']==sha(b.listing(original))
    lab=HOME/family
    controls=[root/b.PACKED,root/'receipt.json',tests,tests.parent/'start.json',lab/run/mode/'selected.json',
              LEAN/'review-one/complete.json',LEAN/'plan-a.md',LEAN/'plan.md',LEAN/'plan-m.md']
    controls.extend((tests.parent/mode).glob('*.json'))
    assert shafile(LEAN/'review-one/complete.json')=='eb3171153c8f1356f4e14b2b5ed9f467f6ae8f29a538ada88425bc7c7652edd2'
    assert shafile(tests.parent/'start.json')==json.loads(read(tests))['start']
    if mode=='L31':
        assert shafile(tests.parent/'extra.json')=='b03f02cfe1db6e83a235f0670aec17bcad4e4d1d066aceb20100b6d3886fa64c'
        controls.append(tests.parent/'extra.json')
    source=[b.SOURCE/n for n in original]+[b.SOURCE/'Q-18651.json']
    browser=[xp.SCRIPT,xp.COMPAT/'web.py']
    stages=[ROOT/k for k in SYS]+[LEAN/k for k in ('lossless.py','encode.cjs','pack.py','packm.py')]
    stages.extend(lab/p for p in ('adapter.py','build.py','probe.py','test.py'))
    if mode=='L29':stages.append(lab/'layout_c2.py')
    if mode=='L31':stages.extend([lab/'extra.py',HOME/'light29/adapter.py'])
    programs=previous.graph(meta)+table(stages)
    plans=table([*HOME.glob('plan*.md'),HOME/'correction-legacy.md',ROOT/'plan.md',*lab.glob('plan*.md')])
    candidate=dict(schema=cfg['schema'],method=method,mode=mode,recipe=full['recipe'],version=b.VERSION,
        model_json=sha(exact_json(cfg)),theta=sha(json_bytes(full['theta'])),plugin_model=sha(json_bytes(active)),
        full=meta['reduction']['full'],active=meta['reduction']['active'],reduction=meta['reduction'],
        long=cfg['long'],limits=list(b.wrapper.LIMITS),calibration=b.wrapper.CI,entry63=b.wrapper.E2_SOURCE,
        web=xp.RESULT,linked_source=meta['assembly_inputs'],template_wrapper=virtual,edits=native.F29,
        plugin=meta['plugin']['spanver/plugin64.py'],placement=note(meta)['placement'])
    ref=dict(zip=meta['zip'],product=meta['product'],model_json=meta['model_json'],model_packed=meta['model_packed'],
        resource=meta['asset']['payload'],graph=meta['training_graph']['graph_sha'],controls=table(controls))
    assert candidate['model_json']!=ref['model_json']
    value=dict(schema='release-input.2',procedure=PLAN,root=str(ROOT),method=method,configuration=candidate,
        sources=dict(original=table(source),plugin=table(model),browser=table(browser),programs=programs,plans=plans),
        environment=environments(),engineering=ref,acceptance=False,approved_build=False)
    return json.loads(receipt(value))
def verify(data,expected,method,current=None):
    if not re.fullmatch('[0-9a-f]{64}',expected) or sha(data)!=expected:raise ValueError('Untrusted input SHA-256')
    fresh=prepare(method) if current is None else current
    if method not in FORM or fresh['method']!=method or receipt(fresh)!=data:raise ValueError('Input changed or wrong method')
    return fresh
