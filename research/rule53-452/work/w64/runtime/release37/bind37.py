"""Static identities for the R37 controller. Does not package a ZIP or launch a model."""
from pathlib import Path
import sys,ast,os,base64,importlib.util,json,subprocess,re,zipfile,io,zlib
ROOT=Path(__file__).resolve().parent
HOME=ROOT.parent
W=HOME.parent
LEAN=HOME/'light28'
sys.path[:0]=[str(ROOT),str(HOME),str(LEAN)]
import bundle64 as b,pe64 as pe,compactexe64 as exe,release_inputs64 as previous,native37 as native
import p6pack64 as xp,m6pack64 as xm,p3adapter64 as xp_adapter,lossless
from codec64 import exact_json
from budget128 import local_env
from bundle64 import shafile,sha,read,receipt,json_bytes
PLAN=native.PLAN
FORM={
  "XGD-523": [
    "L33",
    "light33",
    "first",
    "67d18cffb4c836a3c2baf538fd2ba1265a2c1d4ffbbca2faa434ab3059d70e1c",
    "c939f173f50de6911cba48e25e63f9ea0fd5ea7c13e5768a93652efc71b85c04",
    "6d82573936d05690681ff96a7f49deda1db3db8c55340778a758dd177f3421bc",
    "a2322bad9fc763a844220849af754b3eb21dde9812bed87b2bd08c7e1e0dfe7b"
  ],
  "XZ-2901": [
    "L34",
    "light33",
    "first",
    "f38f3087f9fdea3d0ec1b88793805cd0219b1ceb484897c20d9ff57e07f03682",
    "1ee4ddb3a949c93f2a952bd5b14f6c809e14a23b6401b32a5a46e40696d66568",
    "4d15bff53f19b2d75562f2902f91668e59f20d0fe2a0f073410a06bb9a92dc59",
    "4d15bff53f19b2d75562f2902f91668e59f20d0fe2a0f073410a06bb9a92dc59"
  ],
  "XGA-159": [
    "L35",
    "light33",
    "first",
    "03bf040e2d06fea72fdba9edd40a10bf286f0574f04b72a7659082d09feea20a",
    "38201a96ad27a085d54ab38090af930f64dc56c3224e0d7f3c862f018a9a788f",
    "81c25b16f326b530c50d845b4d8107d3cd5796f9f6a672e69f6ba4f59438545e",
    "3b0f9fecb631e4bf3bf406f0821a9500fb2345207fa8854eab642bedd90fbafc"
  ],
  "XGE-15": [
    "L36",
    "light36",
    "first",
    "a10a0dddf72cc1e71515ca4ff017b6550950a767643cf8f295dd98f34771e381",
    "ce2b7ff6f11c8807e0b26118261d3fb81b4909f88950a9816e0b43081ed402f3",
    "fb9f3847b621bb2ad312af5659b9147e52bb0a11b975ee7a87cbb84ed776fd8a",
    "8e5af322749fb37e18f1bc9a547864425fcbbd78b6cbef0e976fca3f7c93a7a8"
  ]
}
VERIFY={'light33':'709e8c62fc4ebef34ad7ebb4c540b2fb6619b7f985d1c746c27cdb437905cbec',
        'light36':'899b2895f50f7112ec7acc7354b9f98ed8cda56b7e5c48fbe29e1a3cb4287e87'}
REPORTS={'light33':{
 'edges/edge.json':'04924c8e327e2d4abe32ee80c894b732a2811e53331a485200a43b3dbd822bb7',
 'a3/coding.json':'610c9b3e5039d53dba2709a267b8589001edef7015596b13b005a81b468c3415',
 'compliance/envelopes.json':'64ce56659e8398987a297365b04091f9b3087103b854a6d370aa7fdcc962a5fe',
 'perfos1/work.json':'efe3c4ed622fc23cabe3d13148c18e93d5c0f72e731b0b1eb34fcc4a156095c9'},
 'light36':{
 'edges/edge.json':'85bbec09d24b3ae9a8724b71d304d98fe2c8abeb0eb0baf5e0b26a9275211826',
 'a1/coding.json':'44aad10e05fa590285a86b30a7e04ea4eb07de7546f26fb7a309d25cab84173c',
 'g1/geometry.json':'e8440c9ae73e61f1a8263d50fea6c167bf66190745901cba47dc6c5e903d19a1',
 'compliance/envelopes.json':'c106636df06a035e21034640e683b06edfb087feb937216201d19e054016660c',
 'counts_b/work.json':'719c030382995445bb04c16e3beaf19d2b5ebb11f6c559a383bd29ec63c6ec89'}}
ANCESTORS={'bind32b.py':'aca4945b2af0d6d077b3ed3e49f5634dfe83507ef0bd26c7b954c8c78d8c15de',
 'container32b.py':'9085aa29ea59de98a0c0f4905c0c76ed244b23a9e6b10755844fbef50f0e3aca',
 'native32.py':'5b9a009362d1ca0a1b525360934582e326ab6629c5e48e61d07cee71753d85df',
 'release32b.py':'7dacca15e968e0845b14769b0c74cd0b5a5130ca1827bdc5500cf82d75bf5220'}
RECIPE={'XGD-523':[0,0,2,0,2,2,3],'XZ-2901':[1,2,2,0,2,1,1],'XGA-159':[0,12,0,.70,2,3],'XGE-15':[2,-1,0,0,0]}
SYS=['release37.py','bind37.py','container37.py','native37.py']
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
    tests=lab/('audit-b' if mode=='L36' else 'audit-a')/'summary.json'
    location='product'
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
        assert x['checks']['original']==125 and x['checks']['artificial']==36 and x['checks']['channels']==31890
        assert x['checks']['native_programs']==86 and x['checks']['bad_models']==9 and x['checks']['initial_off_forced']>0
        assert x['checks']['public_units']==2 and x['checks']['length_cases']==4
        assert x['edits']['total']==35 and x['cli']['commands']==5
    assert meta['zip']==good and meta['name']=='TECH-'+method and meta['demo']
    assert meta['web']==xp.RESULT and meta['bytecode']==VERSIONS and meta['identical_rebuild'] and meta['zip_pass']
    assert meta['reduction']['full']==full and meta['reduction']['active']==active
    assert meta['reduction']['recipe']==RECIPE[method] and meta['link']['mode']==mode
    return root,tests,meta
def note(meta):
    return meta['l36' if meta['link']['mode']=='L36' else 'l33']
def numerical(method):
    mode,family,run,good,rec,full_sha,active_sha=FORM[method]
    folder=W/method.split('-')[0].lower()
    path=folder/'models'/(method+'.json')
    raw=read(path)
    assert sha(raw)==full_sha
    full=json.loads(raw)
    assert exact_json(full)==raw and full['recipe']==RECIPE[method]
    common=W/'xp/models/XP-2982.json'
    assert shafile(common)==xp_adapter.WEIGHTS
    reference=json.loads(read(common))
    core,old=xp_adapter.check(reference,'P3')
    if mode=='L34':
        assert full['schema']=='xz64.1'
        assert set(full)==set(core)|{'switch','schema','xx'}
        assert exact_json({k:v for k,v in full.items() if k in core})==exact_json(dict(core,recipe=RECIPE[method]))
        rank,head=full['xx']
        selected=full['switch']
        active=full
    else:
        omitted={'L33':{'law','schema','xz'},'L35':{'qda'},'L36':{'benefit','law','schema','xz'}}[mode]
        assert set(full)==set(reference)|omitted|{'locator'}
        assert exact_json({k:v for k,v in full.items() if k in reference})==exact_json(dict(reference,recipe=RECIPE[method]))
        rank,heads=full['locator'][1]
        head=heads[1]
        active={k:v for k,v in full.items() if k not in omitted}
        active.update(forest=core['forest'],locator=[None,[rank,[None,head]]])
        if mode!='L35':
            assert full['schema']=='xz64.1' and len(full['xz'])==5
            selected=full['xz'][1]
            active['xz']=[None,selected,None,None,None]
    assert len(rank)==42 and tuple(map(len,head))==(42,42,42)
    if mode!='L35':
        assert len(selected)==4 and list(map(len,selected))==[52,52,5,5]
        assert all(len(row)==53 for block in selected[2:] for row in block)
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
    assert record['placement']=='product' and record['table']==native.NATIVE
    assert set(record['implementation'])==({'adapter36.py','project36.py','build36.py','switch36.py','geometry36.py'} if mode=='L36' else
           {'adapter.py','project33.py','build.py','switch33.py','patterns.py'})
    virtual=b'from .xp64 import infer64\n'
    family_name=method.split('-')[0].lower()
    folder=W/family_name/('transport' if mode=='L34' else 'core')/'spanver'
    paths=[folder/n for n in sorted(record['scripts'])]
    assert {p.name:shafile(p)for p in folder.glob('*.py')}==record['scripts']
    assert shafile(folder/'entry63.py')==meta['entry63']
    paths.extend([native.EDITS,W/'edits/edcheck.py'])
    expected={'spanver/'+k:v for k,v in record['scripts'].items()}
    expected.update({'spanver/plugin64.py':sha(virtual),'spanver/adjust.py':native.F29})
    assert meta['assembly_inputs']==expected
    paths.extend([W/'xp/models/XP-2982.json',W/'xm/models/XM-3127.json'])
    assert shafile(paths[-2])==xp_adapter.WEIGHTS and shafile(paths[-1])==xp_adapter.xm.WEIGHTS
    if mode=='L36':
        assert shafile(W/'xgd/models/XGD-523.json')==FORM['XGD-523'][5]
        paths.append(W/'xgd/models/XGD-523.json')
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
    stamps=REPORTS[family]
    assert all(shafile(lab/k)==v for k,v in stamps.items())
    controls.extend(lab/k for k in stamps)
    edges=json.loads(read(lab/'edges/edge.json'))
    assert len(edges['jobs'][mode])==4
    edge_cases=edges['jobs'][mode]
    assert len({entry['sha'] for entry in edge_cases.values()})==1
    for key,item in edge_cases.items():
        f=lab/'edges'/(mode+'-'+key+'.json')
        assert read(f)==receipt(item)
        controls.append(f)
        got=item['results']
        assert got['bad_resources']==3 and got['comparisons']==96 and got['boundary']==32
        assert got['low']==got['high']==32 and got['stdlib_regular_expressions']==got['lexical']==5
    envelope=json.loads(read(lab/'compliance/envelopes.json'))['outputs'][mode]
    assert (envelope['zip_sha256'],envelope['entries'],envelope['model_decoded'])==(meta['zip'],86,meta['model_json'])
    assert envelope['exact_model']==meta['reduction']['active'] and envelope['bundle_model_sorted_lf']==meta['plugin_model']
    assert envelope['plugin_model']==sha(json_bytes(active)[:-1])
    starts=json.loads(read(tests.parent/'start.json'))
    probe=lab/('probe36b.py'if mode=='L36'else 'probe.py')
    test=lab/('test36.py'if mode=='L36'else 'test.py')
    edge=lab/('edge36.py'if mode=='L36'else 'edge.py')
    assert starts['program']==shafile(test) and starts['probe']==shafile(probe)==edges['probe']
    assert edges['program']==shafile(edge)
    source=[b.SOURCE/n for n in original]+[b.SOURCE/'Q-18651.json']
    browser=[xp.SCRIPT,xp.COMPAT/'web.py']
    stages=[ROOT/k for k in SYS]+[LEAN/k for k in ('lossless.py','encode.cjs','pack.py','packm.py')]
    stages.extend([test,probe,edge,HOME/'p6proof64.py',HOME/'light31/adapter.py',HOME/'light29/adapter.py'])
    stages.extend(HOME/'light33'/k for k in ['adapter.py','project33.py','switch33.py','patterns.py','template/runtime64.z'])
    stages.extend(lab/k for k in note(meta)['implementation'])
    stages.extend(lab/k for k in (('switchcheck36.py','gcheck36.py','operations36b.py','qstatic36.py') if mode=='L36' else
                 ('switchcheck4.py','operations.py','qstatic2.py')))
    if mode=='L36':
        old_note=note(meta)['ancestors']
        assert all(shafile(HOME/'light33'/k)==h for k,h in old_note.items())
        stages.extend(HOME/'light33'/k for k in old_note)
    assert all(shafile(HOME/'release32'/k)==h for k,h in ANCESTORS.items())
    stages.extend(HOME/'release32'/k for k in ANCESTORS)
    inherited={}
    linked={}
    for name,expected in meta['link_programs'].items():
        if '/'in name:
            assert name.split('/',1)[0]==family and shafile(HOME/name)==expected
            linked[name.split('/',1)[1]]=expected
        else:inherited[name]=expected
    assert linked==note(meta)['implementation']
    programs=previous.graph(dict(meta,link_programs=inherited))+table(stages)
    plans=table([*HOME.glob('plan*.md'),HOME/'correction-legacy.md',ROOT/'plan.md',*lab.glob('plan*.md'),
                 HOME/'light33/plan.md',HOME/'light33/plan-operations.md',HOME/'release32/plan.md'])
    candidate=dict(schema=cfg['schema'],method=method,mode=mode,recipe=full['recipe'],version=b.VERSION,
        model_json=sha(exact_json(cfg)),theta=sha(json_bytes(full['theta'])),plugin_model=sha(json_bytes(active)),
        full=meta['reduction']['full'],active=meta['reduction']['active'],reduction=meta['reduction'],
        long=cfg['long'],limits=list(b.wrapper.LIMITS),calibration=b.wrapper.CI,entry63=b.wrapper.E2_SOURCE,
        web=xp.RESULT,linked_source=meta['assembly_inputs'],template_wrapper=virtual,edits=native.F29,
        plugin=meta['plugin']['spanver/plugin64.py'],placement=note(meta)['placement'])
    ref=dict(zip=meta['zip'],product=meta['product'],model_json=meta['model_json'],model_packed=meta['model_packed'],
        resource=meta['asset']['payload'],graph=meta['training_graph']['graph_sha'],controls=table(controls))
    assert candidate['model_json']!=ref['model_json']
    value=dict(schema='release-input.2',generation='R37',procedure=PLAN,root=str(ROOT),method=method,configuration=candidate,
        sources=dict(original=table(source),plugin=table(model),browser=table(browser),programs=programs,plans=plans),
        environment=environments(),engineering=ref,acceptance=False,approved_build=False)
    return json.loads(receipt(value))
def verify(data,expected,method,current=None):
    if not re.fullmatch('[0-9a-f]{64}',expected) or sha(data)!=expected:raise ValueError('Untrusted input SHA-256')
    fresh=prepare(method) if current is None else current
    if method not in FORM or fresh['method']!=method or receipt(fresh)!=data:raise ValueError('Input changed or wrong method')
    return fresh
