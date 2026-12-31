"""Read back both real packages against independently checked engineering artifacts."""
from qpaths64 import *
import release_evidence52 as ev
from release_evidence45 import record,identity,generation,LIMIT,VERSION
from sealinputs64 import add,recheck
import seal64
SOURCE='e53b9ca796285de35d77c8033d8862aaa5c9dfdc1376ce8d4b25a3762181c8a8'
def primary(p):
    assert sha(D/'release_evidence52.py')=='2ee0bc29c3fce37260fc8dd4350ab1fdd64683f3ac92a625f1bd47bfe5b199b2'
    r=record(p,D/'admit52/validation52.json','2038cd2c32e9aec0bab7a79806f33554026975c5068b2148eef5a785e96d8461')
    assert r['method']=='XGP-196' and r['input']==SOURCE
    for k,v in r['pinned'].items():add(p,BASE/k,v)
    return r
def stage(pins,g,method,phase,sub,expected,source,bindings):
    assert re.fullmatch('[a-zA-Z0-9_-]+',sub) and phase in LIMIT
    out=generation(g)/sub
    assert not (out/'failure.json').exists()
    add(pins,out/'input.json',source)
    reg=record(pins,out/'registered.json')
    assert reg['operation']==phase and reg['method']==method and reg['plan']==bindings[g][2]
    assert reg['input_sha256']==source and reg['build_version']==VERSION
    assert g=='R52' and phase=='exe' and method=='XGP-196' and sub=='release-exe-xgpb'
    assert reg['script']['sha256']=='95b89b1826a311e64d716e12582799457bc0c814ed7770b966efc91db44ee16d'
    identity(pins,reg['script'],generation(g)/'release52c.py')
    a=record(pins,out/'summary.json',expected)
    assert a['method']==method and a['input_sha256']==source and a['schema']=='release-'+phase+'.2'
    assert a['version']==VERSION and a['generation']==g
    assert a['identical_rebuild'] and len(a['copies'])==2
    assert a[phase+'_pass'] and a['bytes']<=a['limit']==LIMIT[phase]
    for tag in ('executed','accepted','measured'):assert a[tag] is False
    return out,a
def incident(pins,spec,z,path):
    root=generation('R52')
    add(pins,root/'repair52c.md','10f0045612b7cf036a16ad462f57d82ddf77331fd0e27b27344958107fb2e8d0')
    add(pins,root/'check-incident52.py','a74c6976368af12880008f9ac2c1e863af5a977808d716b696af3e5f0df7768a')
    add(pins,D/'issued52.py','b372b015e52992c40c2577b09e819e873f64c06f29fde23f018503046ff2fc81')
    add(pins,D/'admit52/issued-zip.json','d99fa1f378b0162b4f59df18aaa709f5545dee3048b6b319c9fe45b629f16cae')
    old=root/'release-exe-xgp'
    reg=record(pins,old/'registered.json','dbb34db7fa81d7a12598ad3845828c379f6217ce45e3309cb91e5576216065c1')
    assert reg['input_sha256']==SOURCE and reg['script']['sha256']==ev.BIND['R52'][-1]
    add(pins,old/'input.json',SOURCE)
    f=record(pins,old/'failure.json','b77287a7542ecfd733851839342c114110a070685e8bf88c120f429db515dbc3')
    assert f['action']=='exe' and "KeyError: 'manifest'" in f['error']
    assert not (old/'summary.json').exists()
    assert record(pins,old/'source.json','45ba7afb2abc45cfe42f3abea71ff51e0c71256d05bfe32535f99bb9004420a7')['trusted_zip']==z['zip']
    previous=record(pins,old/'native/result.json','fdf72af41a21019a5343053a75436e43cdd616f230fd5379e09789ff5fa0197f')
    assert previous['zip']==z['zip'] and 'manifest' not in previous
    assert previous['exe']==previous['second']==sha(path)
    add(pins,old/'native/spanver-0.4.1.exe',previous['exe'])
    for i,h in enumerate(previous['builds'],1):
        folder=old/'native'/('build-'+str(i))
        t=record(pins,folder/'receipt.json',h)
        assert t['manifest']==z['manifest'] and t['zip']==z['zip']
        assert t['sha256']==previous['exe']
        add(pins,folder/'pyinstaller.log',t['log'])
        add(pins,folder/'dist/spanver.exe',t['sha256'])
        assert (folder/'dist/spanver.exe').read_bytes()==path.read_bytes()
def exe_stage(pins,product,spec,zipout,z,bindings=ev.BIND):
    g=spec['generation'];name=product['name']
    out,a=stage(pins,g,name,'exe',spec['exe'],spec['exe_summary'],product['input_sha256'],bindings)
    assert product['role']=='primary' and a['zip']==z['zip'] and z['manifest']==a['manifest']
    assert a['versions']==['3.10.11','6.11.1','80.10.2','2026.11'] and a['identical_inventory']
    src=record(pins,out/'source.json')
    assert src['trusted_zip']==z['zip']
    identity(pins,src['summary'],zipout/'summary.json')
    nat=out/'native'
    detail=record(pins,identity(pins,a['native_receipt'],nat/'result.json'))
    path=identity(pins,a['executable'],nat/'spanver-0.4.1.exe')
    assert detail['exe']==detail['second']==a['exe']==sha(path)
    assert detail['identical_rebuild'] and not detail['verified_execution']
    assert detail['exe_bytes']==a['bytes']==path.stat().st_size
    assert detail['name']==name and detail['versions']==a['versions'] and detail['zip']==a['zip']
    assert path.read_bytes()[:2]==b'MZ'
    for i,item in enumerate(a['copies'],1):
        tag='build-'+str(i);folder=nat/tag
        e=identity(pins,item['exe'],folder/'dist/spanver.exe')
        assert e.read_bytes()==path.read_bytes()
        doc=record(pins,identity(pins,item['receipt'],folder/'receipt.json'))
        assert sha(folder/'receipt.json')==detail['builds'][i-1]
        assert doc['sha256']==a['exe'] and doc['bytes']==a['bytes'] and doc['zip']==z['zip']
        assert doc['manifest']==z['manifest'] and doc['versions']==a['versions'] and doc['source_date_epoch']==1798243200
        identity(pins,item['log'],folder/'pyinstaller.log')
        assert doc['log']==item['log']['sha256']
        add(pins,folder/'exe_entry.py',doc['entry'])
        inventory_file=identity(pins,item['inventory'],out/(tag+'-inventory.json'))
        assert sha(inventory_file)==a['copies'][0]['inventory']['sha256']
        assert record(pins,inventory_file)['counts']==item['counts']
    assert a['exe']=='05aa7d82ce1240e116d8962e99e1b047fe4227c434ded730d33452c4a00ee349' and a['bytes']==6483346
    assert a['manifest']=='5a02a2a830971b2eb907c18d1e837bec56de63b520189b0a647a513a5a90e651' and a['zip']=='f95dfa624be8dab5b98bcaeaf7aab2606c91d5a4e8219be35230187fa1bc647b'
    assert a['copies'][0]['inventory']['sha256']=='c8529eb2896343dcf8956d509c561f15cd7ad7deace629da4892cbaf7fc69eab'
    assert a['copies'][0]['counts']==dict(carchive=34,pyz=163,base_library=151,core=54,resources=12)
    add(pins,nat/'registered.json')
    incident(pins,spec,z,path)
    product.update(exe=path.relative_to(BASE).as_posix(),exe_sha256=a['exe'],exe_ok=True,exe_bytes=a['bytes'],
                exe_limit=LIMIT['exe'],native_versions=a['versions'],exe_rebuilt=True,exe_summary=spec['exe_summary'])
def check(phase,sub,key,zip_hash,folder=None,receipt=None):
    assert phase=='exe'
    pins={}
    t=primary(pins)
    a=ev.generation('R52')/sub/'build-1/spanver-0.4.1.zip'
    _,cfg,z=envelope(a,zip_hash)
    assert z['name']==t['method']
    w=read(W/'xgp/full.json')['models'][z['name']]
    pr=dict(name=t['method'],role='primary',zip=a.relative_to(BASE).as_posix(),weights=w,active=z['plugin_model'],
        zip_sha256=zip_hash,config=z['model_json'],zip_bytes=z['bytes'],zip_ok=z['bytes']<=600000,envelope=z['model_decoded'])
    spec=dict(generation='R52',zip=sub,zip_summary=key)
    base,summary=ev.zip_stage(pins,pr,spec)
    assert pr['input_sha256']==SOURCE and t['technical']==pr['release_technical']
    if phase=='exe':
        assert folder and receipt
        spec.update(exe=folder,exe_summary=receipt)
        exe_stage(pins,pr,spec,base,summary,ev.BIND)
    add(pins,Path(__file__).resolve())
    recheck(pins)
    print('Verified',phase,len(pins),pr['zip_bytes'],pr.get('exe_bytes'),write_json(
        D/'admit52'/('issued-'+phase+'.json'),dict(inputs=pins,build=pr,spec=spec,preliminary=True)))
if __name__=='__main__':check(*sys.argv[1:])
