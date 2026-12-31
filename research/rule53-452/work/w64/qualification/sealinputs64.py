"""Collect exact local evidence without opening any confirmation set or running the product."""
from qpaths64 import *
import qval64 as val
import qsemantic64 as semantic
import qcontrast64 as contrast
import qstorage64 as store
import qbench64 as timer
import standing64
PLAN='98d55be6b02be44555d0e6614cf3ec61304135f65ca744017739d60fc8cd8d94'
HERE=D/'freeze'
R=W/'review'
VERSIONS={'3.10.11','3.12.14'}
assert read(HERE/'registration.json')['plan']==sha(HERE/'plan.md')==PLAN
KNOWN={
'work/repo/docs/protocol.md':'18dcd18d983b12bedc8bbc543315fac909ed509de9f34362f24164c79a7019eb',
'work/w64/review/standing64.py':'1181c972ab6c38b0fe71a8a7297aeb3908d167122aeb8b6b1bba78d0f1f70580',
'work/w64/review/interval64.py':'0f1eab35e74db85027a82f0da222a989bd768fa8df497edc271934fa9cd00293',
'work/w64/review/allnext64.py':'1e22ffb0ad004b7d3524c8a1c574ce98ca510a154b7f26f57f80ef5f98e718cd',
'work/w64/review/plan.md':'93d1b7ba9969f3ba359c1af80ead79946160636abc146a0c9c328a54231d4ca0',
'work/w64/posix/pin.json':'e56226a3e633c7ad88372e95f5e654ce5d15551de4e1656d37e4521924f61fd6',
'work/w64/posix/technical/complete.json':'a5b1e0495f5d2c181a2707e88a81ef839101c42767764ef1907feb778922f1e0',
'work/w64/clients/manifest.json':'2cdd9a01cffa5544cb858424773409946e776975deb6124f656a18c7b5b3a04d',
'work/w64/clientsnext/manifest.json':'a443b7a6a3fd9ac9c122078e3f654b198c4b911380c16e5ceca35ed1009dfd21',
'work/w64/clientsnext/next.json':'1019cf8238f24feeab99a47e5eb49aa5c50079f99dd60fd3d966bab1f8dac0ea',
'work/w64/regression/manifest3.json':'364883c81d3aeb66cacae7f09ba01086a94857df6c534922d3df6152ceca81bf',
'work/w64/calibration/m8_64.py':'24038866faf13bf0a7ca355e5a3f35d118f08c65ec7c9b5e9ddb702c07023265',
'work/w64/qualification/qsemantic64.py':'ab172964cfad7ea5c35817993669c2eac79628c075a80fe28adb8ab27d92838a',
'work/w64/qualification/qval64.py':'5ffd329507bcb7d98b138c4ad96ed59a6f0b4a7d15b50ba2abafaa4136acbd5d',
'work/w64/qualification/qcontrast64.py':'a30eb3f277063e9ff03e4619811b7a03e0978f276f5651184958b923b465b47e',
'work/w64/qualification/qstorage64.py':'ed1dc4868f9de4e0c35a21e750adcfa10d8ec956084f82ef15c23230eac31236',
'work/w64/qualification/qbench64.py':'959fe18dcfc282f5070ee60456f1f18d2c2851fbfc123d5649f8b5e96607b4d0',
'work/w64/qualification/qpaths64.py':'cf867a5185a3b086a4c83f1c6491f5607e9313fca7409f7526529eae2ce97114',
'work/w64/qualification/qchild64.py':'216ad369c1bcdc15aaee43bc4db091dc2e2abe66879e1df267404de7568fba74'}
def add(pins,path,expected=None):
    p=safe_file(path)
    key=p.relative_to(BASE).as_posix()
    assert '..' not in key and not re.search(r'(?i)(?:held351|test301|semantic_acceptance\.json|/extra(?:/|\.jsonl)|\.(?:jsonl|parquet)$)',key)
    if key in pins:
        value=pins[key]
    else:
        value=sha(p);pins[key]=value
    if expected:assert value==expected,(key,value)
    return value
def recheck(pins):
    for n,expected in pins.items():assert sha(safe_file(BASE/n))==expected,n
def tools_pin():
    pins={}
    for table in (KNOWN,val.static(),contrast.fixed(),store.fixed(),read(W/'posix/pin.json')['files']):
        for name,h in table.items():add(pins,BASE/name,h)
    sem=semantic.pin()
    performance=timer.fixed()
    for name,h in performance['old']['pins'].items():add(pins,ROOT/name,h)
    for name in ['funcworker63.py','ops63.py','bench63.py','job63.py','benchalt63.py','semantic63.py','common63.py','recount63.py','validation63.py','continuity63.py']:
        add(pins,V/'code'/name)
    for p in [Path(__file__),HERE/'plan.md',HERE/'registration.json',D/'plan.md',D/'registration.json',W/'review/registration.json',
              W/'plan.md',W/'registration.json',W/'data64.py',W/'flow64.py',W/'edits/adjust.py',W/'edits/edcheck.py',
              ROOT/'tools/wave62/functional62.py',ROOT/'tests/test_semantic_acceptance.py',BASE/'outputs/wave63/context.ps1']:
        add(pins,p)
    for group in ('clientsnext','calibration'):
        for p in sorted((W/group).glob('*.py')):add(pins,p)
    for filename in ('plan.md','plan-next.md','browser64.cjs'):
        add(pins,W/'clientsnext'/filename)
    for name in ('plan.md','registration.json','test-start.json','tested.json','admit.py'):
        add(pins,W/'edits'/name)
    for s in ('first20','third21','second24'):
        z=W/'edits'/(s+'-complete.json')
        v=read(z)
        assert v['rows']==551 and v['signals']==v['changed']==0 and v['admissible'] is True
        add(pins,z);add(pins,W/'edits'/(s+'-start.json'),v['start'])
    return pins,dict(timer={k:v for k,v in performance.items() if k!='machine'},semantic=sem,
                calibration=sha(W/'calibration/m8_64.py'),clients=sha(W/'clientsnext/manifest.json'),
                prior_technical_only=True,linux=sha(W/'posix/pin.json'))
def ordering(pins,tag,strict_round):
    order,table=standing64.check_round(tag)
    score=R/'standings'/tag
    order['csv']=add(pins,score/'order.csv')
    assert jbytes(order)==jbytes(read(score/'order.json'))
    add(pins,score/'order.json')
    check=R/tag
    for n in ('input.json','recount.json','receipt.json','open-counts.csv','open-gaps.csv'):add(pins,check/n)
    for n,d in read(check/'receipt.json')['ci'].items():add(pins,check/'ci'/n,d)
    state=read(check/'input.json')
    assert set(state['folders'])=={v.lower() for v in order['families']}
    if strict_round:
        # Retain the original interrupted XT provenance. XTB is its completed recovery.
        registered={q.parent.name for q in W.glob('*/registration.json') if re.fullmatch('[a-z]{2,4}',q.parent.name)
             and ((q.parent/'menu.json').exists() or q.parent.name.startswith(('x','y','z')))}
        assert registered-{'xt'}==set(state['folders']) and 'xtb' in registered,registered^set(state['folders'])
        assert not (W/'xt/complete.json').exists() and (W/'xtb/repair.json').is_file()
    for n,h in state['snapshots'].items():add(pins,W/n,h)
    for fam,v in order['families'].items():
        base=W/fam.lower()
        add(pins,base/'complete.json',v['receipt'])
        for p in sorted(base.glob('*.py')):add(pins,p)
        if not v['diagnostic']:
            add(pins,base/'full.json',v['full'])
            for name,wgt in v['models'].items():add(pins,base/'models'/(name+'.json'),wgt['sha256'])
    gate=order['threshold_0372']
    names=[v for v in (order['recommendation']['primary'],order['recommendation']['comparison']) if v]
    assert len(set(names))==len(names) and names[0]==order['ordered']['fixed_C'][0]
    assert gate['nested']['passed'] and gate['primary_fixed']['passed'] and gate['primary_M_nested']['passed']
    if len(names)==2:assert names[1]==order['protocol']['v7']['strict']['fixed']
    else:assert names[0]==order['protocol']['v7']['strict']['fixed']
    return order,names
def portable(pins,name,role,tag,tech):
    assert re.fullmatch('[a-z0-9-]+',tag)
    folder=D/'portable'/tag
    ready=read(folder/'complete.json')
    original=read(folder/'start.json')
    complete=add(pins,folder/'complete.json')
    add(pins,folder/'start.json',ready['begin'])
    assert ready['source_model']==original['source_model']==name and ready['train_only'] is True
    assert not ready['rehearsal'] and not original['smoke'] and ready['full_fit_not_loaded']
    assert ready['n_calls_per_runtime']==2204 and ready['tokens_per_runtime']==83344 and ready['features_per_runtime']==416720
    assert set(ready['reports'])==VERSIONS and len(set(ready['reports'].values()))==1
    assert len(ready['configs'])==10 and len(set(r['theta'] for r in ready['configs'].values()))==10
    product=ready['model']
    assert product==original['info'] and product['name']==('TECH-' if tech else '')+name
    src,num=name.split('-');family=W/src.lower()
    model=family/'models'/(name+'.json')
    add(pins,model,ready['source_sha'])
    assert read(model)['recipe']==read(family/'menu.json')['menu'][int(num)]==product['recipe']
    assert ready['source_sha']==read(family/'full.json')['models'][name]
    train=read(family/'training.json')['folds']
    for code,item in ready['configs'].items():
        add(pins,family/'models'/(code+'.json'),item['sha'])
        assert item['sha']==train[code]['sha256'] and item['fit']==train[code]['fit_rows']
    for v,q in ready['reports'].items():
        proof=folder/(v+'.json')
        add(pins,proof,q)
        for key,k in read(proof).items():
            m=read(family/'results.json')['metrics'][key][num]
            assert k['total']==m['total'] and k['coord_sha']==m['coords'] and k['folds']==m['folds']
    for n,h in original['files'].items():add(pins,BASE/n,h)
    paths=[BASE/n for n,h in original['files'].items() if n.endswith('.zip') and h==product['zip_sha256']]
    assert len(paths)==1
    path=paths[0]
    unpacked=D/ready['directory']
    assert unpacked==folder/'package' and verify_directory(path,unpacked,product['zip_sha256'])==product['entries']
    files,cfg,actual=envelope(path,product['zip_sha256'])
    assert jbytes(actual)==jbytes(product)
    assert product['entries']==86
    assert H(files['spanver/web.py'])=='0eaefdc4466b3dc37241bd7691a7e7c863ba4a2b35d8d6083ca0459ecf1d6605'
    for member,data in files.items():add(pins,unpacked/member,H(data))
    return dict(role=role,name=product['name'],zip=path.relative_to(BASE).as_posix(),zip_sha256=product['zip_sha256'],
       entries=product['entries'],folder=ready['directory'],portable=complete,weights=ready['source_sha'],fold_weights=ready['configs'],
       active=product['plugin_model'],envelope=product['model_decoded'],zipped_model=product['model_resource'],
       config=product['model_json'],detector=product['product'],theta=product['theta'],calibration=product['calibration'],
       recipe=product['recipe'],version='0.4.1',zip_bytes=product['bytes'],zip_limit=600000,zip_ok=product['bytes']<=600000)
def gather(tag,folders,technical):
    pins,plugins=tools_pin()
    print('Static dependencies',len(pins),flush=True)
    order,names=ordering(pins,tag,not technical)
    assert len(folders)==len(names)
    print('Confirmed ranking',names,len(pins),flush=True)
    entries=[portable(pins,n,r,folder,technical) for n,r,folder in zip(names,('primary','comparison'),folders)]
    recheck(pins)
    return dict(mode='rehearsal' if technical else 'research-release',base_commit=read(W/'registration.json')['base'],
       protocol_version='1.0.0',state='preview',review=tag,proposal=sha(D/'plan.md'),val_mode='single-confirmation',
       held_authorized=False,allow_ci=False,products=entries,pinned=pins,procedures=plugins,
       selection=sha(R/'standings'/tag/'order.json'),policies=order['threshold_0372'],recommendation=order['recommendation'])
def demo():
    assert sys.argv[1]=='preview' and re.fullmatch('[a-z0-9]+',sys.argv[2])
    content=gather(sys.argv[3],sys.argv[4:],True)
    print('Technical inventory',len(content['pinned']),write_json(HERE/(sys.argv[2]+'.json'),content))
if __name__=='__main__':demo()
