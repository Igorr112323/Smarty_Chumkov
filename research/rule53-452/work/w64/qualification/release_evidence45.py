"""Recheck numerical projection, filenames, both artifacts and all controller receipts offline."""
from sealinputs64 import add,recheck
from qpaths64 import *
PROOF={
 "runtime/release45/plan.md": "c937c47e56dbc7fcc79b22d0dbe924f5f147e372b5e26397929debda5877d4eb",
 "runtime/release45/repair45.md": "c882e244addd9364880c5971dc958eb23b839bbc70f81ed201d0cd145c70b195",
 "runtime/release45/control-a/failure.json": "b6cfd3902d968e44c02378ce42af53147a90a905dc419b25f4e8a8fdfcb79777",
 "runtime/release45/bind45b.py": "bdaed93ee4b98afa5d1eff0e747cddd6068c2c9e0479dc7f22ac670468c7dff7",
 "runtime/release45/container45b.py": "c5b0a193ab3676e86397852fb7e949227f6c17ced2ea45571f592e0a255fe362",
 "runtime/release45/native45.py": "01114f2cf867ca00223e379b254f64a46d3dedc4720c27bd82a2dcf56899d45b",
 "runtime/release45/release45b.py": "844c19a0c76a054f4f2437acc8faae55dc33479047bec344a5b3ded37d237600",
 "runtime/release45/control-b/summary.json": "62eb2b1fbb6de1b8f456a7dd2ae3d90edebf3d1d5cb36db1bd889594e358c698",
 "runtime/release45/control-b/inputs/XGO-5.json": "3db89f9df09104756988f2b03b08ab92b71015e47777eb60ed6a14b8be0f5c82",
 "runtime/release45/control-b/inputs/XGP-196.json": "e7cacc11d89a3336b43f2c8c8cb3ba059b5aaee56969daac6d68ed267d70d530",
 "qualification/sealinputs64.py": "1a09912bb56b8391d67a23b5f9735fa63f99dc0e9732ef7f8847ff17fd56fc02",
 "qualification/quality_refs64.py": "7fe279990d13adeb544f8c179a5be507232cf1e97213876cda9ec03e8182f46c",
 "qualification/qfold46c.py": "1fd8307f4b66d7e04ca277d0d1ac58c92dd70dc8f0d914f77de2d67e86953661",
 "qualification/qfold47b.py": "554b670eebeb6fd9f83a2b94b18a15591eaada665e654240a7618f3b5d9ff95a",
 "qualification/metapair.py": "0b66bfb1b1f4c6e01e423e17ff5c23d66c56f3bca66eb23e03a831d4a2d02528",
 "qualification/names/plan.md": "8c7dd4ceb9f8b93172cb602d44a1967ce45a8532d6a4eda44a93ca3df58d1598",
 "qualification/port46/projections.json": "09492d8a8a2558ddfed50f99c68d1c764aa3af8b6a9b0ba7716e462544fae796",
 "qualification/port47/projections.json": "6116df446c865158439f1b17095cbf5c69b28f8e4d8c2fb0b1c43283c84012f0",
 "runtime/light47/audit-main/summary.json": "7e510edee330ed096c23b3b29bb3f48ecfb796b3bf540f40e4504c22d401cf33",
 "runtime/light47/edges/edge.json": "f39560fe58d2a7388c9c3b95952bcfebd53886ccf8858db1842d12896cfbf201",
 "runtime/light46/audit-repeat/summary.json": "d5b9c59a92ec22561a045bcbd245ffd4efe4f19a87ca17b8c5989c33204f1687",
 "runtime/light46/edges/edge.json": "08c66ab7416350955495cffb84cb1fe654aeed555196ce38cd21d351dc205e93",
 "runtime/release45/trusted-checks.txt": "986ecb4ecd9bb3432920f424082aeff4ad77d53cb924c172c518ebc64d224ba6",
 "runtime/release45/README.md": "45890d47426ddbdee14ea4e828790404b8ebf2bbd9394818d39d7229d395216d",
 "runtime/release45/TECHNICAL.md": "d8263cea03109b17d2d9700b6802a4f903e6a43312ba2611b890c8ce7b61a50c",
 "qualification/portable/techgo03/complete.json": "14d6868c2d996ea7cfaa13e42b0e12c9d42afc13c53e988e0b052e4e9a598a2e",
 "review/retrain47/xgp-run01/complete.json": "ac5c2c04cf0354bc750c598db46bf83cbef99d79b1d6721fa0fc81bd071e2511",
 "review/retrain/xgo-run01/complete.json": "e282a328fd050a61cc2d78cf3768ef066b5237cf066cb184ac942e1365441172",
 "qualification/portable/techgp02/complete.json": "8f0179635ac61ff3491f7bc04e3508bf9a6f5276ff53c2a51331c060df63e3a7"
}
REFS={'XGP-196':('techgp02','L47'),'XGO-5':('techgo03','L46')}
BIND={'R45':('control-b',PROOF['runtime/release45/control-b/summary.json'],PROOF['runtime/release45/plan.md'],PROOF['runtime/release45/release45b.py'])}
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
    add(pins,area/('release'+g[1:]+'b.py'),controller)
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
    assert g=='R45' and name in REFS and source_check(pins,name,q,t,sha(inp))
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
    identity(pins,reg['script'],generation(g)/('release'+g[1:]+'b.py'))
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
    from sealinputs64 import portable
    tag,mode=REFS[name]
    for rel,want in PROOF.items():add(pins,W/rel,want)
    assert q['mode']==mode and q['placement']==('plugin' if mode=='L47' else 'product')
    assert source==PROOF['runtime/release45/control-b/inputs/'+name+'.json']
    add(pins,W/'edits/adjust.py',q['legacy_edits'])
    add(pins,W/'edits41/adjust.py',q['edits'])
    for group,suffix in [('edits','tenth42' if mode=='L47' else 'ninth41'),('edits41','right42' if mode=='L47' else 'conv41')]:
        f=W/group
        e=record(pins,f/(suffix+'-complete.json'))
        assert e['code']==sha(f/'adjust.py') and e['admissible'] and e['signals']==e['changed']==e.get('changed_legacy',0)==0
        r=record(pins,f/(suffix+'-start.json'),e['start'])
        for rel,hh in r['files'].items():add(pins,W/rel,hh)
        assert e['decisions']==41876 and e['rows']==551
    arm=name.split('-')[0].lower()
    prod=portable(pins,name,'technical',tag,True)
    ref=t['engineering']
    assert prod['zip_sha256']==ref['zip'] and prod['weights']==q['full']
    assert prod['detector']==ref['product'] and prod['zipped_model']==ref['model_packed'] and prod['envelope']==ref['model_json']
    a=D/'portable'/tag
    result=read(a/'complete.json')
    entry=read(a/'start.json')
    assert result['model']['name']=='TECH-'+name and result['source_model']==name
    port=D/('port'+mode[1:])
    active=port/'active/full.json'
    add(pins,active,q['active'])
    assert digest(read(active))==prod['active']
    projected=record(pins,port/'projections.json')
    assert len(projected['rows'])==11
    lab=W/'review'/('retrain47' if mode=='L47' else 'retrain')/(arm+'-run01')
    witness=record(pins,lab/'complete.json')
    assert witness['confirmed'] and witness['source']=='train' and not witness['metrics'] and 'full' in witness['evidence']
    record(pins,lab/'start.json',witness['start'])
    for n,d in witness['evidence'].items():
        obj=record(pins,lab/(n+'.json'),d)
        add(pins,W/arm/'models'/(n+'.json'),obj['weights'])
    previous=record(pins,D/'portable/techgj03/complete.json')
    for v,hh in result['reports'].items():
        checks=record(pins,a/(v+'.json'),hh)
        earlier=record(pins,D/'portable/techgj03'/(v+'.json'),previous['reports'][v])
        for scope,r in checks.items():
            assert r['method']=='TECH-'+name and r['vector_hash']==earlier[scope]['vector_hash']
            if scope=='v7.T' or mode=='L46':
                assert r['matches_techgj03']==earlier[scope]['output']
                assert r['total']==earlier[scope]['total'] and r['coord_sha']==earlier[scope]['coord_sha']
    return True
def test():
    assert sys.argv[1:]==['check45']
    pins={}
    rows={}
    for name in REFS:
        a,b,c,d,e=anchor(pins,'R45',name)
        rows[name]=dict(zip=d['zip_sha256'],size=d['bytes'],input=e,model=d['model_decoded'],release=a['configuration']['model_json'])
        print(name,d['bytes'],d['model_decoded'],e,len(pins),flush=True)
    add(pins,Path(__file__).resolve())
    recheck(pins)
    print('R45 static evidence',len(pins),write_json(D/'freeze/R45-static.json',dict(rows=rows,pins=pins,release=False,verified=True,executed=False,protocol_version='1.0.0')))
if __name__=='__main__':test()
