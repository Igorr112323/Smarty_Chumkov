"""Static identities for the R40 controller. Does not package a ZIP or launch a model."""
from pathlib import Path
import sys,ast,os,base64,importlib.util,json,subprocess,re,zipfile,io,zlib
ROOT=Path(__file__).resolve().parent
HOME=ROOT.parent
W=HOME.parent
LEAN=HOME/'light28'
sys.path[:0]=[str(ROOT),str(HOME),str(LEAN)]
import bundle64 as b,pe64 as pe,compactexe64 as exe,release_inputs64 as previous,native40 as native
import p6pack64 as xp,m6pack64 as xm,p3adapter64 as xp_adapter,lossless
from codec64 import exact_json
from budget128 import local_env
from bundle64 import shafile,sha,read,receipt,json_bytes
PLAN=native.PLAN
FORM={
    'XGJ-799':['L41','light41','first',
      'e9ca99ae3b8fd10c3574d776799a7209338e7c26102df9bbdc8729d15ce35d4a',
      '363ef8df03a00ec8ac553f522703a6c2a127095659c1b8c928ceddf349c6ab05',
      'c939c0be958239af07027a1ee05df6621a06a25ec84ca74b78cc1ecdb99e47c5',
      '6557db8ad0f577cdf5012206c545bb727a2f21ccb764f4992c8e951de3fd4ae3'],
    'XGI-4215':['L42','light41','first',
      '352c868c38939694095bd21e6ed056fa2fed28145cd60e690d82d5bfd499c98e',
      'aa903c98decd0459ec3bc196c39c69952c60876a2a6a9afb2dc3c3919c662e9e',
      'f11707c656acdff6353a45c155aedc7fcd063dde4f86114d0cee910c02fccc9d',
      '3bd3315b877e113b49c424edb075eaf30bd5bde74b9e6dc833df4ceaa5a851ea']}
PREVIOUS={
    'L41':('L38','light38','d27fe4c092db51601f48ddc1f2de644d196ebb043ffaf40d0740721f796bde6c','97088f50b4c13561d8ab752f497c6daf0f6d71bf9c8b65ffa1513bba49822600'),
    'L42':('L39','light39','50fe9703cf1ad9c74d0469f6a286488cd62af1256754fa9ac25d92c30d55392d','0c4d47ae515604a9cd1156fa6852ee4baff3a434dac903cef23eccc802177279')}
VERIFY={'L41':'dd98c7bb443086b36f7cef8f682e2963a510992e885bb5d182386588792aa96c','L42':'50c0d9652f90f6e647a68a1b69b1622ee8fb5e3e12ed065a3709d61453fd4b1d'}
REPORTS={'L41':{'edges41/edge.json':'eaf3302c717766bb7571007a08fe35dd6b1306a0a01032d550c71edb0f0a37d0'},'L42':{'edges42/edge.json':'cba4c61194fab82905917e3fd6881b167b7e6aa16f268ac1083eaebcff3996d2'}}
ENVELOPES='31dbbc578396f7d9a1ca80cb0838b1c80a1c24ec27e286d92d47bcabd410b1a6'
PREVIOUS37={
 'release37.py':'e23ef2801558fa72a913fcc5684b621426bbb16c043c417b9ef7a49ebfd5d621',
 'bind37.py':'91b0feb54136e7fe0084cbe9c600e6a7f5c43fc41831c67a93368f75a51a7016',
 'container37.py':'cb73a729772ac6a4ddc5084a62f07ecd5dff0d832894d3e77e978283128ee378',
 'native37.py':'752e02f2e2a17f2194e8238c419b2c5fe8e51cb4c620c4c57944918b88006552',
 'plan.md':'8c141bd4e83c2c699f5be5ba48ba8173349728fe9e4d4e8a001858af7651fdcb',
 'control-a/summary.json':'94af5cce6bd5a2be4d00769a2dc13038e048ad4d5a0d86b33e9780d7dc612ba3'}
ANCESTORS={'bind32b.py':'aca4945b2af0d6d077b3ed3e49f5634dfe83507ef0bd26c7b954c8c78d8c15de',
 'container32b.py':'9085aa29ea59de98a0c0f4905c0c76ed244b23a9e6b10755844fbef50f0e3aca',
 'native32.py':'5b9a009362d1ca0a1b525360934582e326ab6629c5e48e61d07cee71753d85df',
 'release32b.py':'7dacca15e968e0845b14769b0c74cd0b5a5130ca1827bdc5500cf82d75bf5220'}
RECIPE={'XGJ-799':[1,2,1,1,2,0],'XGI-4215':[1,3,2,2,2,2,2]}
SYS=['release40.py','bind40.py','container40.py','native40.py']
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
    tests=lab/('audit-m41' if mode=='L41' else 'audit-m42b')/'summary.json'
    location='product'
    assert root==lab/run/mode/location/method/mode/'standard'
    assert data['sha256']==good and data['receipt']==rec and data['count']==data['shell']['files_ok']==86
    assert data['deterministic'] and data['checked'] and data['exe_preflight'] and data['shell']['success']
    assert shafile(root/b.PACKED)==good and shafile(root/'receipt.json')==rec and shafile(tests)==VERIFY[mode]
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
        totals=(142,32840,17) if mode=='L41' else (150,33340,15)
        assert tuple(x['checks'][q]for q in ('original','channels','bad_models'))==totals
        assert x['checks']['artificial']==36 and x['checks']['native_programs']==86
        assert x['reference']==PREVIOUS[mode][0] and x['mode']==mode
        assert x['extended']['total']==345 and x['extended']['added']==198
        assert x['extended']['legacy']==x['edits'] and x['extended']['sha']=='128f4a60b4e91182ca980ca9364738065051b8a1004bdeda8cfce252b4f5a611'
        assert x['checks']['public_units']==2 and x['checks']['length_cases']==4
        assert x['edits']['total']==35 and x['cli']['commands']==5
    ledger=info['numerical']
    assert all(ledger[n] for n in ('public_equal','common_equal','cache_equal','exact_by_abi'))
    assert len({v['common_sha'] for v in samples.values()})==1
    assert ledger['intermediate_equal']==(len({v['full_sha'] for v in samples.values()})==1)
    assert bool(ledger['differences'])!=ledger['intermediate_equal']
    for version in VERSIONS:
        assert len({v['full_sha']for v in samples.values()if v['python']==version})==1
    assert meta['zip']==good and meta['name']=='TECH-'+method and meta['demo']
    assert meta['web']==xp.RESULT and meta['bytecode']==VERSIONS and meta['identical_rebuild'] and meta['zip_pass']
    assert meta['reduction']['full']==full and meta['reduction']['active']==active
    assert meta['reduction']['recipe']==RECIPE[method] and meta['link']['mode']==mode
    return root,tests,meta
def note(meta):
    return meta['l41']
def original(meta):
    return meta[note(meta)['source_mode'].lower()]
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
    remove={'letters','tables'} if mode=='L41' else {'joint'}
    assert set(full)==set(reference)|remove|{'law','locator','schema','xz'}
    assert exact_json({k:v for k,v in full.items() if k in reference})==exact_json(dict(reference,recipe=RECIPE[method]))
    parent=dict({k:v for k,v in full.items() if k not in remove},recipe=[0,0,2,0,2,2,3])
    assert exact_json(parent)==read(W/'xgd/models/XGD-523.json')
    assert sha(exact_json(parent))=='6d82573936d05690681ff96a7f49deda1db3db8c55340778a758dd177f3421bc'
    rank,heads=full['locator'][1]
    head=heads[1]
    assert len(rank)==42 and tuple(map(len,head))==(42,42,42)
    assert full['schema']=='xz64.1' and len(full['xz'])==5
    selected=full['xz'][1]
    assert len(selected)==4 and list(map(len,selected))==[52,52,5,5]
    assert all(len(row)==53 for block in selected[2:] for row in block)
    current=dict(core,recipe=RECIPE[method])
    if mode=='L41':
        mean,scale,rows=full['letters'][2]
        assert len(full['letters'])==len(rows)==3 and all(len(v)==32 for v in (mean,scale,*rows))
        assert len(full['tables'])==2 and all(len(t)==4096 for t in full['tables'])
        current.update(letters=[mean,scale,rows[:2]],tables=full['tables'],locator=[None,[rank,[None,head]]],
            xz=[None,selected,None,None,None])
        assert json_bytes(current)==read(W/'transport799/active/full.json')
    else:
        indices=(*range(22),*range(40,87))
        discarded=(*range(22,40),*range(87,111))
        projection=full['joint']['3']
        assert len(projection)==3 and all(len(row)==111 for row in projection)
        assert all(projection[0][i]==0 for i in discarded)
        amp=[[row[i] for i in indices] for row in projection]
        current.update(keep=amp,xx=[rank,head],drop=[selected[0],selected[1],selected[3][0]])
        assert json_bytes({k:v for k,v in current.items() if k!='recipe'})==read(W/'xgi/projection-XGI-4215.json')
    active=dict(sorted(current.items()))
    assert sha(exact_json(active))==active_sha and exact_json(active)==json_bytes(active)
    cfg=b.wrapper.configuration64(active,full['theta'],method)
    return path,full,active,cfg
def binding(method,meta):
    """Prove F29 -> F41 by exact source substitution and an unchanged numerical ZIP payload."""
    import textwrap
    from release_archive64 import files_from,CACHES
    mode,family,run,*_=FORM[method]
    lab=HOME/family
    record=note(meta)
    base=original(meta)
    old_mode,old_lab,pin,proof=PREVIOUS[mode]
    owner=HOME/old_lab
    f29=owner/'first'/old_mode/'product'/method/old_mode/'standard'
    f41=lab/run/mode/'product'/method/mode/'standard'
    assert record['mode']==mode and record['source']==old_lab and record['source_mode']==old_mode
    assert record['reference']==pin==shafile(f29/b.PACKED)
    assert record['receipt']==proof==shafile(f29/'receipt.json')
    old=exe.validate(f29,pin)
    assert old['demo'] and old['identical_rebuild'] and old['zip_pass']
    assert old[old_mode.lower()]==base
    before=files_from(read(f29/b.PACKED))[0]
    after=files_from(read(f41/b.PACKED))[0]
    assert len(before)==86 and before.keys()==after.keys()
    changed={k for k in before if before[k]!=after[k]}
    assert changed=={'README.txt','SHA256SUMS.txt','spanver/product.py',*CACHES}==set(record['changed'])
    assert record['reused']==81 and record['prior_product']==old['product']
    assert before['README.txt'].decode().replace('Техническая сборка с F29.','Техническая сборка с F41.')==after['README.txt'].decode()
    legacy=read(native.EDITS).decode()
    updated=read(native.EDITS41).decode()
    def tail(code,key):return textwrap.indent(code[code.index(key):],'    ')
    previous=tail(legacy,'def adjust64(')
    current=tail(updated,'def _many(')
    program=before['spanver/product.py'].decode()
    assert program.count(previous)==1 and program.replace(previous,current)==after['spanver/product.py'].decode()
    for k in ('entry63','theta','model_json','model_packed','content_sha','calibration','plugin','plugin_model','asset','reduction','web'):
        assert meta[k]==old[k],k
    assert record['edits']==native.F41 and record['prior_edits']==base['edits']==native.F29
    assert record['tests']==shafile(W/'edits41/edcheck2.py') and record['prior_tests']==base['tests']==shafile(W/'edits/edcheck.py')
    for src,folder in ((record,lab),(base,owner)):
        assert shafile(folder/'plan.md')==src['plan']
        assert all(shafile(folder/k)==v for k,v in src['implementation'].items())
        assert src['deflate']==lossless.setup() and src['placement']=='product' and src['table']==native.NATIVE
    assert set(record['implementation'])=={'adapter41.py','build41.py'}
    assert set(base['implementation'])==({'project38.py','switch38.py','adapter38.py','build38.py','geometry36.py'} if mode=='L41' else
        {'project39.py','switch39.py','adapter39.py','build39.py','geometry36.py','struct39.py'})
    assert all(shafile(W/'edits41'/name)==pin for name,pin in record['approvals'].items())
    assert shafile(LEAN/'encode.cjs')=='018b70fccaa878d7dd19bec3560a062519ef92b0dd6da511c604e6711985a1f6'
    family_name=method.split('-')[0].lower()
    folder=W/family_name/'core/spanver'
    paths=[folder/n for n in sorted(record['scripts'])]
    assert {p.name:shafile(p)for p in folder.glob('*.py')}==record['scripts']==base['scripts']
    assert shafile(folder/'entry63.py')==meta['entry63']
    paths.extend([native.EDITS,W/'edits/edcheck.py'])
    paths.extend(W/'edits41'/n for n in record['approvals'])
    virtual=b'from .xp64 import infer64\n'
    expected={'spanver/'+k:v for k,v in record['scripts'].items()}
    expected['spanver/plugin64.py']=sha(virtual)
    assert old['assembly_inputs']=={**expected,'spanver/adjust.py':native.F29}
    assert meta['assembly_inputs']=={**expected,'spanver/adjust.py':native.F41}
    area=W/('transport799' if mode=='L41' else 'xgi')
    assert all(shafile(area/k)==v for k,v in base['transport'].items())
    paths.extend(area/k for k in base['transport'])
    if mode=='L42':paths.append(W/'transport799/verify799.py')
    paths.extend([W/'xgd/models/XGD-523.json',W/'xp/models/XP-2982.json',W/'xm/models/XM-3127.json'])
    assert shafile(paths[-2])==xp_adapter.WEIGHTS and shafile(paths[-1])==xp_adapter.xm.WEIGHTS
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
    old_mode,old_lab,_,_=PREVIOUS[mode]
    before=HOME/old_lab
    source29=before/'first'/old_mode/'product'/method/old_mode/'standard'
    controls.extend([source29/b.PACKED,source29/'receipt.json',before/'first'/old_mode/'selected.json'])
    stamps=REPORTS[mode]
    assert all(shafile(lab/k)==v for k,v in stamps.items())
    controls.extend(lab/k for k in stamps)
    folder=lab/('edges'+mode[1:])
    edges=json.loads(read(folder/'edge.json'))
    assert len(edges['jobs'][mode])==4
    edge_cases=edges['jobs'][mode]
    assert len({entry['sha'] for entry in edge_cases.values()})==1
    for key,item in edge_cases.items():
        f=folder/(mode+'-'+key+'.json')
        assert read(f)==receipt(item)
        controls.append(f)
        got=item['results']
        assert got['bad_resources']==3 and got['stdlib_regular_expressions']==got['lexical']==5
        assert got['low']==got['high']==got['boundary']==got['comparisons']//3
        if mode=='L41':
            assert got['comparisons']==576 and got['activation']==80 and got['deactivation']==160
            assert all(got[c+a+d]>0 for c in 'pf'for a in '01'for d in '01')
        else:
            assert got['comparisons']==960 and min(got[k] for k in ('fixed','below','confirmed','deactivation','veto','tie_kept'))>0
    path_report=lab/'compliance/envelopes.json'
    assert shafile(path_report)==ENVELOPES
    controls.append(path_report)
    envelope=json.loads(read(path_report))['outputs'][mode]
    assert (envelope['zip_sha256'],envelope['entries'],envelope['model_decoded'])==(meta['zip'],86,meta['model_json'])
    assert envelope['exact_model']==meta['reduction']['active'] and envelope['bundle_model_sorted_lf']==meta['plugin_model']
    assert envelope['plugin_model']==sha(json_bytes(active)[:-1])
    starts=json.loads(read(tests.parent/'start.json'))
    probe=lab/('probe41.py' if mode=='L41' else 'probe42b.py')
    test=lab/('test41.py' if mode=='L41' else 'test41b.py')
    prior_probe=lab/('probe'+mode[1:]+'.py')
    if mode=='L42':
        assert shafile(prior_probe)=='44db8c774443e1576c6aee3f58b63a7a82f0c9d5c33e656e9e4f84b320cfc70b'
        before_fix=read(prior_probe).decode()
        fix=before_fix.replace('            ref=(((),(),ids[0]),spans,{(1,1,0):truth})','            matrix_ref=(((),(),ids[0]),spans,{(1,1,0):truth})')
        fix=fix.replace('            value=xx._decision(ref,XXRECIPE)','            value=xx._decision(matrix_ref,XXRECIPE)')
        assert fix.encode()==read(probe)
        assert shafile(lab/'audit-m42-failure.txt')=='0bf1c3a95bd56fc48c9bd3b6d984e86928253cd2b028ec1fbabc45153d00190c'
        controls.extend([lab/'audit-m42/start.json',lab/'audit-m42-failure.txt',lab/'repair42.md'])
    edge=lab/('edge'+mode[1:]+'.py')
    assert starts['program']==shafile(test) and starts['probe']==shafile(probe) and edges['probe']==shafile(prior_probe)
    assert starts['plans']==[shafile(lab/p) for p in ('plan.md','numeric.md')]
    assert edges['program']==shafile(edge)
    source=[b.SOURCE/n for n in original]+[b.SOURCE/'Q-18651.json']
    browser=[xp.SCRIPT,xp.COMPAT/'web.py']
    stages=[ROOT/k for k in SYS]+[LEAN/k for k in ('lossless.py','encode.cjs','pack.py','packm.py')]
    stages.extend([test,probe,edge,lab/'qstatic41.py',HOME/'p6proof64.py',HOME/'light31/adapter.py',HOME/'light29/adapter.py'])
    if mode=='L42':stages.extend([prior_probe,lab/'test41.py'])
    stages.append(HOME/'light33/template/runtime64.z')
    stages.extend(lab/k for k in note(meta)['implementation'])
    record=meta[old_mode.lower()]
    stages.extend(before/k for k in record['implementation'])
    lineage=record['ancestors']
    assert all(shafile(HOME/'light33'/k)==h for k,h in lineage.items())
    stages.extend(HOME/'light33'/k for k in lineage)
    assert all(shafile(HOME/'release32'/k)==h for k,h in ANCESTORS.items())
    stages.extend(HOME/'release32'/k for k in ANCESTORS)
    assert all(shafile(HOME/'release37'/k)==h for k,h in PREVIOUS37.items())
    stages.extend(HOME/'release37'/k for k in PREVIOUS37)
    inherited={}
    linked={family:{},old_lab:{}}
    for name,expected in meta['link_programs'].items():
        if '/'in name:
            tag,relative=name.split('/',1)
            assert tag in linked and shafile(HOME/name)==expected
            linked[tag][relative]=expected
        else:inherited[name]=expected
    assert linked[family]==note(meta)['implementation'] and linked[old_lab]==record['implementation']
    programs=previous.graph(dict(meta,link_programs=inherited))+table(stages)
    plans=table([*HOME.glob('plan*.md'),HOME/'correction-legacy.md',ROOT/'plan.md',lab/'plan.md',lab/'numeric.md',
                 before/'plan.md',HOME/'light33/plan.md',HOME/'light33/plan-operations.md',HOME/'release32/plan.md'])
    candidate=dict(schema=cfg['schema'],method=method,mode=mode,recipe=full['recipe'],version=b.VERSION,
        model_json=sha(exact_json(cfg)),theta=sha(json_bytes(full['theta'])),plugin_model=sha(json_bytes(active)),
        full=meta['reduction']['full'],active=meta['reduction']['active'],reduction=meta['reduction'],
        long=cfg['long'],limits=list(b.wrapper.LIMITS),calibration=b.wrapper.CI,entry63=b.wrapper.E2_SOURCE,
        web=xp.RESULT,linked_source=meta['assembly_inputs'],template_wrapper=virtual,edits=native.F41,legacy_edits=native.F29,
        plugin=meta['plugin']['spanver/plugin64.py'],placement=note(meta)['placement'])
    ref=dict(template29=note(meta)['reference'],zip=meta['zip'],product=meta['product'],model_json=meta['model_json'],model_packed=meta['model_packed'],
        resource=meta['asset']['payload'],graph=meta['training_graph']['graph_sha'],controls=table(controls))
    assert candidate['model_json']!=ref['model_json']
    value=dict(schema='release-input.2',generation='R40',procedure=PLAN,root=str(ROOT),method=method,configuration=candidate,
        sources=dict(original=table(source),plugin=table(model),browser=table(browser),programs=programs,plans=plans),
        environment=environments(),engineering=ref,acceptance=False,approved_build=False)
    return json.loads(receipt(value))
def verify(data,expected,method,current=None):
    if not re.fullmatch('[0-9a-f]{64}',expected) or sha(data)!=expected:raise ValueError('Untrusted input SHA-256')
    fresh=prepare(method) if current is None else current
    if method not in FORM or fresh['method']!=method or receipt(fresh)!=data:raise ValueError('Input changed or wrong method')
    return fresh
