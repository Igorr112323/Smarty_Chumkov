"""Recheck numerical projection, filenames, both artifacts and all controller receipts offline."""
from sealinputs64 import add,recheck
from qpaths64 import *
PROOF={
 "runtime/release40/plan.md": "9f5ee7347b274fd7eebf28d914c6e25a4227d109f66a8d4875b1b83ff4f4534d",
 "runtime/release40/release40.py": "aceb62a2bd6efb4f9fe07d72593c42279f2dea292f0332c654e8ee95b8554269",
 "runtime/release40/trusted-checks.txt": "1a6535cf967c0232e203ac1f621ba17686462fbbcf00f2d06994a2aa3fccd136",
 "runtime/release40/control-a/summary.json": "1d4cc50ab03da9f3ce1cdf93dc18c99cd53828fc860bb72ab390e33c1f51c2fe",
 "runtime/release40/control-a/inputs/XGI-4215.json": "e43a568621b860975e0629d2694d93bcddf8edc3cb3884b35644d101b8238be9",
 "runtime/release40/control-a/inputs/XGJ-799.json": "49690ea5931d33165c300b7d61e62c50b9ad9ab8f170776e201222be15b5e12a",
 "qualification/release_evidence64.py": "db5e8a57c2623bdbaec3a38a62c0ce9d9ba0b300a0468107ae76fa8433361dd1",
 "qualification/sealinputs64.py": "1a09912bb56b8391d67a23b5f9735fa63f99dc0e9732ef7f8847ff17fd56fc02",
 "qualification/qfold41.py": "24a7ce8802b937669d9985eda965c12f604db6df0b33266711d11dbc9255bef9",
 "qualification/port41/techgj02-complete.json": "28a5c42a848ef306b2357ff931d8f909958c6a15cf152d84d3b4fe9b6a9c5dd4",
 "qualification/port41/techgi02-complete.json": "17c50d5e8c76be6ec54e17cb1c1f52c24a960a600c6d7ab38d2944c3f22b3aaf",
 "qualification/freeze/tech41.json": "dc489cbb0b6fa3466d53523f8ccf2c14001d28cf840cfc74764401484fb16535",
 "runtime/light41/audit-m42b/summary.json": "50c0d9652f90f6e647a68a1b69b1622ee8fb5e3e12ed065a3709d61453fd4b1d",
 "runtime/light41/audit-m41/summary.json": "dd98c7bb443086b36f7cef8f682e2963a510992e885bb5d182386588792aa96c"
}
REFS={'XGJ-799':('techgj02','L41'),'XGI-4215':('techgi02','L42')}
BIND={
 'R40':('control-a','1d4cc50ab03da9f3ce1cdf93dc18c99cd53828fc860bb72ab390e33c1f51c2fe',
   '9f5ee7347b274fd7eebf28d914c6e25a4227d109f66a8d4875b1b83ff4f4534d',
   'aceb62a2bd6efb4f9fe07d72593c42279f2dea292f0332c654e8ee95b8554269'),
 'R37':('control-a','94af5cce6bd5a2be4d00769a2dc13038e048ad4d5a0d86b33e9780d7dc612ba3',
   '8c141bd4e83c2c699f5be5ba48ba8173349728fe9e4d4e8a001858af7651fdcb',
   'e23ef2801558fa72a913fcc5684b621426bbb16c043c417b9ef7a49ebfd5d621')}
LIMIT={'zip':600000,'exe':9000000}
VERSION='0.4.1'
MUTABLE={'README.txt','SHA256SUMS.txt','spanver/product.py','spanver/model64.json.z',
          'spanver/__pycache__/product.cpython-310.pyc','spanver/__pycache__/product.cpython-312.pyc'}
def pathcheck(path):
    path=safe_file(path)
    assert path.suffix.lower() in {'.py','.json','.md','.zlib','.txt','.pyc','.z','.exe','.zip','.log',
          '.js','.cjs','.dat','.bin','.toml','.ts','.ini','.cfg','.ps1','.html','.css','.spec','.psm1','.svg'},path.name
    return path
def identity(pins,info,path=None):
    p=Path(info['path'])
    if path is not None:assert p==path
    add(pins,pathcheck(p),info['sha256'])
    assert p.stat().st_size==info['bytes']
    return p
def record(pins,path,expected=None):
    add(pins,pathcheck(path),expected)
    return strict(path.read_bytes())
def formats(tech,files,info,q,official):
    name=q['method']
    assert info['name']==(name if official else 'TECH-'+name)
    assert info['entries']==86==len(files) and info['bytes']<=LIMIT['zip']
    assert info['short']==(4096,65536) and q['limits']==[4096,65536] and info['long']==q['long']
    assert q['version']==VERSION and q['recipe']==info['recipe']
    assert H(files['spanver/web.py'])==q['web']=='0eaefdc4466b3dc37241bd7691a7e7c863ba4a2b35d8d6083ca0459ecf1d6605'
    assert H(files['spanver/plugin64.py'])==q['plugin']
    assert H(files['spanver/share_calibration.json'])==q['calibration']==info['calibration']
    assert H(files['spanver/entry63.py'])==q['entry63']
    numeric=zlib.decompress(files['spanver/model64.json.z'])
    assert H(numeric)==info['model_decoded']
    cfg=strict(numeric)
    assert numeric==(json.dumps(cfg,ensure_ascii=False,allow_nan=False,separators=(',',':'))+'\n').encode()
    assert H(jbytes(cfg['theta'])+b'\n')==q['theta']
    assert H(jbytes(cfg['model'])+b'\n')==q['active']==q['plugin_model']
    assert digest(cfg['model'])==info['plugin_model']
    if official:
        assert H(numeric)==q['model_json']
        assert tech['name']=='TECH-'+name
        assert jbytes(dict(cfg,name=tech['name']))==jbytes(tech)
    else:
        assert cfg==tech and numeric.count(('TECH-'+name).encode())==1
        assert H(numeric.replace(('TECH-'+name).encode(),name.encode()))==q['model_json']
    return cfg
def inventory(pins,inv,files,info,official):
    if isinstance(inv,Path):inv=record(pins,inv)
    for key in ('checked_hash','crc','exact_rebuilt_caches'):assert inv[key] is True
    assert set(inv['changed_from_technical'])==(MUTABLE if official else set())
    assert inv['count']==len(files)==len(inv['members'])==86
    for name,blob in files.items():
        m=inv['members'][name]
        assert H(blob)==m['sha256'] and len(blob)==m['bytes'] and '%08x'%zlib.crc32(blob)==m['crc32']
    assert inv['manifest']==info['sha_list'] and inv['model_json']==info['model_decoded']
    assert inv['zip']['sha256']==info['zip_sha256'] and inv['product']==info['product']
    assert inv['model_packed']==info['model_resource']
    zp=identity(pins,inv['zip'])
    rp=identity(pins,inv['receipt'],zp.parent/'receipt.json')
    return record(pins,rp)
def shell(r):
    assert r['success'] and r['files_ok']==r['total']==86 and not r['failures']
def generation(g):
    assert re.fullmatch('R[1-9][0-9]+',g)
    return W/'runtime'/('release'+g[1:])
def anchor(pins,g,name,bindings=BIND):
    area=generation(g)
    sub,summary,plan,controller=bindings[g]
    ctrl=area/sub
    add(pins,area/'plan.md',plan)
    add(pins,area/('release'+g[1:]+'.py'),controller)
    s=record(pins,ctrl/'summary.json',summary)
    assert s['generation']==g and s['plan']==plan and s['schema']=='release-control.2'
    for tag in ('release_built','executed','measured','accepted'):assert s[tag] is False
    admission=s['methods'][name]
    assert admission['unchanged'] and all(admission['rejected'].values()) and len(admission['rejected'])>=10
    inp=identity(pins,admission['input'],ctrl/'inputs'/(name+'.json'))
    t=record(pins,inp)
    assert not t['acceptance'] and not t['approved_build']
    assert t['generation']==g and t['schema']=='release-input.2' and t['procedure']==plan and Path(t['root'])==area
    assert t['method']==name==t['configuration']['method']
    assert admission['source_count']=={k:len(v) for k,v in t['sources'].items()}
    assert all(t['environment'][k+'_limit']==n for k,n in LIMIT.items())
    assert t['environment']['native_epoch']==1798243200
    for seq in [*t['sources'].values(),t['engineering']['controls']]:
        for item in seq:identity(pins,item)
    q=t['configuration']
    assert q['model_json']==admission['model_json']
    if g=='R37':
        add(pins,W/'edits/adjust.py',q['edits'])
    else:
        assert g=='R40' and name in REFS and source_check(pins,name,q,t,sha(inp))
    m=W/name.split('-')[0].lower()
    add(pins,m/'models'/(name+'.json'),q['full'])
    assert read(m/'full.json')['models'][name]==q['full']
    a=record(pins,identity(pins,admission['audit']))
    shell(a['shell'])
    assert a['rejected']==admission['rejected']
    tech=identity(pins,admission['existing_zip'])
    files,cfg,info=envelope(tech,t['engineering']['zip'])
    formats(cfg,files,info,q,False)
    inv=a['technical']
    assert inv['zip']==admission['existing_zip']
    receipt=inventory(pins,inv,files,info,False)
    assert receipt['demo'] is True and receipt['zip']==t['engineering']['zip']
    assert receipt['name']=='TECH-'+name and receipt['reduction']['active']==q['active']
    return t,files,cfg,info,sha(inp)
def stage(pins,g,method,phase,sub,expected,source,bindings):
    assert re.fullmatch('[a-zA-Z0-9_-]+',sub) and phase in LIMIT
    out=generation(g)/sub
    assert not (out/'failure.json').exists()
    add(pins,out/'input.json',source)
    reg=record(pins,out/'registered.json')
    assert reg['operation']==phase and reg['method']==method and reg['plan']==bindings[g][2]
    assert reg['input_sha256']==source and reg['build_version']==VERSION
    identity(pins,reg['script'],generation(g)/('release'+g[1:]+'.py'))
    a=record(pins,out/'summary.json',expected)
    assert a['method']==method and a['input_sha256']==source and a['schema']=='release-'+phase+'.2'
    assert a['version']==VERSION and a['generation']==g
    assert a['identical_rebuild'] and len(a['copies'])==2
    assert a[phase+'_pass'] and a['bytes']<=a['limit']==LIMIT[phase]
    for tag in ('executed','accepted','measured'):assert a[tag] is False
    return out,a
def zip_stage(pins,product,spec,bindings=BIND):
    g=spec['generation'];name=product['name']
    t,old,tech,prior,source=anchor(pins,g,name,bindings)
    q=t['configuration']
    out,a=stage(pins,g,name,'zip',spec['zip'],spec['zip_summary'],source,bindings)
    assert a['identical_metadata']
    path=out/'build-1/spanver-0.4.1.zip'
    assert path==BASE/product['zip'] and a['zip']==product['zip_sha256']
    files,cfg,info=envelope(path,a['zip'])
    assert set(old)==set(files) and {k for k,v in files.items() if v!=old[k]}==MUTABLE
    assert a['bytes']==info['bytes']==product['zip_bytes'] and product['zip_ok']
    formats(tech,files,info,q,True)
    assert product['weights']==q['full'] and product['active']==info['plugin_model']
    assert product['config']==info['model_json'] and product['envelope']==q['model_json']
    assert a['theta']==q['theta'] and a['manifest']==info['sha_list'] and a['web']==q['web']
    assert a['asset']==t['engineering']['resource']==H(files['spanver/runtime64.z'])
    assert a['product']==info['product'] and a['model_json']==q['model_json'] and a['model_packed']==info['model_resource']
    for i,item in enumerate(a['copies'],1):
        tag='build-'+str(i);folder=out/tag
        z=identity(pins,item['zip'],folder/path.name)
        assert z.read_bytes()==path.read_bytes()
        rp=identity(pins,item['receipt'],folder/'receipt.json')
        assert sha(rp)==a['copies'][0]['receipt']['sha256']
        inv=record(pins,identity(pins,item['inventory'],folder/'inventory.json'))
        details=inventory(pins,inv,files,info,True)
        assert inv['receipt']==item['receipt'] and inv['zip']==item['zip']
        assert details['identical_rebuild'] and details['name']==name and not details['demo']
        assert details['reduction']==q['reduction'] and inv['manifest']==item['manifest']==info['sha_list']
        bind=details['release'+g[1:]]
        assert bind['generation']==g and bind['input']==source and bind['engineering']==prior['zip_sha256']
        assert bind['procedure']==bindings[g][2] and set(bind['delta'])==MUTABLE
        att=record(pins,out/('attempt-'+str(i)+'.json'))
        assert att['sha256']==a['zip'] and att['bytes']==a['bytes']
        assert att['meta']==read(out/'attempt-1.json')['meta']
        res=record(pins,identity(pins,item['streams'],out/(tag+'-streams.json')))
        assert res==item['shell']
        shell(res)
        for k,v in files.items():add(pins,out/'streams'/tag/k,H(v))
    product.update(input_sha256=source,generation=g,build_summary=spec['zip_summary'],manifest=info['sha_list'],
         zip_rebuilt=True,release_technical=prior['zip_sha256'],packed_active=q['active'],mode=q['mode'])
    return out,a
def exe_stage(pins,product,spec,zipout,z,bindings=BIND):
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
    product.update(exe=path.relative_to(BASE).as_posix(),exe_sha256=a['exe'],exe_ok=True,exe_bytes=a['bytes'],
                exe_limit=LIMIT['exe'],native_versions=a['versions'],exe_rebuilt=True,exe_summary=spec['exe_summary'])
def source_check(pins,name,q,t,source):
    tag,mode=REFS[name]
    for rel,want in PROOF.items():add(pins,W/rel,want)
    assert q['mode']==mode
    assert source==PROOF['runtime/release40/control-a/inputs/'+name+'.json']
    add(pins,W/'edits/adjust.py',q['legacy_edits'])
    add(pins,W/'edits41/adjust.py',q['edits'])
    e=record(pins,W/'edits41/all37-complete.json')
    assert e['code']==q['edits'] and e['admissible'] and e['signals']==e['changed']==e['changed_legacy']==0
    for s in ('tested2','all37-start','test2-start','test-failure','test-start','registration'):
        add(pins,W/'edits41'/(s+'.json'))
    evidence=record(pins,D/'port41'/(tag+'-complete.json'))
    begin=record(pins,D/'port41'/(tag+'-start.json'),evidence['begin'])
    for f,hh in begin['files'].items():add(pins,W/f,hh)
    assert evidence['source']==q['full'] and evidence['zip']==t['engineering']['zip']
    assert evidence['models']==10 and evidence['features']==416720 and evidence['calls']==2204
    assert evidence['technical'] and evidence['train_only'] and evidence['equal_counters'] and evidence['equal_weights']
    assert begin['name']==name and begin['tech'] and begin['zip_sha256']==evidence['zip']
    assert set(begin['different'])==MUTABLE-{'spanver/model64.json.z'}
    assert begin['script']==PROOF['qualification/qfold41.py']
    add(pins,D/'portable'/begin['old_tag']/'complete.json',evidence['before'])
    product=record(pins,D/'portable'/tag/'complete.json',evidence['after'])
    assert product['model']['name']=='TECH-'+name and product['reports']==evidence['reports']
    assert product['source_model']==name and product['source_sha']==q['full']
    for v,hh in product['reports'].items():add(pins,D/'portable'/tag/(v+'.json'),hh)
    return True
def test():
    assert sys.argv[1:]==['check40']
    pins={}
    rows={}
    for name in REFS:
        a,b,c,d,e=anchor(pins,'R40',name)
        rows[name]=dict(zip=d['zip_sha256'],size=d['bytes'],input=e,model=d['model_decoded'],release=a['configuration']['model_json'])
        print(name,d['bytes'],d['model_decoded'],e,len(pins),flush=True)
    add(pins,Path(__file__).resolve())
    recheck(pins)
    print('R40 static evidence',len(pins),write_json(D/'freeze/R40-static.json',dict(rows=rows,pins=pins,release=False,verified=True,executed=False,protocol_version='1.0.0')))
if __name__=='__main__':test()
