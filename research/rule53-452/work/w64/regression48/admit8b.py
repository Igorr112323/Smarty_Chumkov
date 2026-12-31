"""R64.8 technical preflights and deliberate in-memory corruptions. No executable products, no pytest."""
import hashlib,io,json,warnings,zipfile,zlib
from pathlib import Path
import format8 as f,page_assertions
def perturb(b,n):
    i=n%len(b)
    return b[:i]+bytes([b[i]^1])+b[i+1:]
def rebuild(files):
    return ''.join(f'{f.sha(files[k])}  {k}\n' for k in sorted(files) if k!=f.INDEX).encode('utf8')
def pack(rows):
    buf=io.BytesIO()
    with warnings.catch_warnings():
        warnings.filterwarnings('ignore',category=UserWarning,message='Duplicate name.*')
        with zipfile.ZipFile(buf,'w',compression=zipfile.ZIP_STORED) as z:
            for key,payload in rows:
                info=zipfile.ZipInfo(key,(2020,1,1,0,0,0))
                z.writestr(info,payload)
    return buf.getvalue()
def challenge(tag,manifest):
    other=next(t for t,p in f.PINS.items() if p['plugin']!=f.PINS[tag]['plugin'] and p['runtime']==f.PINS[tag]['runtime'])
    files,ref,proof=f.material(tag)
    opposite,_,_=f.material(other)
    d,note,compiled=f.validate(files,manifest,technical=tag)
    assert d==ref and len(d)==86 and all(q['equal'] for q in note['pycs'].values())
    page=page_assertions.check(f.HERE/'pinned/tests/test_api.py',f.literal(files['spanver/web.py'],'PAGE'))
    assert page['passed']==10
    note['page_checks']=page['passed']
    note['zip']=f.PINS[tag]['zip']
    note['zip_bytes']=proof['zip_bytes']
    note['receipt']=f.PINS[tag]['receipt']
    note['clientsnext']=f.dag.client_check(f.folder_of(tag)/'spanver-0.4.1.zip',manifest['formats']['clients'],ref,f.PINS[tag],f.WEB,f.PAGE)
    controls=[]
    def reject(name,reason,fn,synthetic_hash=None):
        try:fn()
        except ValueError as exc:
            assert str(exc)==reason,(name,reason,str(exc))
            controls.append(dict(case=name,expected=reason,observed=str(exc),rejected=True,synthetic_sha=synthetic_hash))
        else:raise AssertionError('accepted invalid '+name)
    def archive(name,reason,rows):
        b=pack(rows)
        def check():
            sample=f.unpack(b,manifest['allowlist'])
            f.validate(sample,manifest,technical=tag,compiled=(f.sha(files[f.PROD]),compiled))
        reject(name,reason,check,f.sha(b))
    rows=list(files.items())
    archive('added','member_set',rows+[('spanver/unused_check.py',b'')])
    archive('missing','member_set',[(k,b) for k,b in rows if k!=f.CACHES['312']])
    archive('renamed','member_set',[('spanver/plugin_alt.py' if k==f.PLUGIN else k,b) for k,b in rows])
    archive('duplicate','duplicate',rows+[rows[0]])
    archive('outside','name_path',rows+[('../outside.py',b'')])
    def replace(case,reason,key,b,update=True):
        mutant=dict(files)
        mutant[key]=b
        if update:mutant[f.INDEX]=rebuild(mutant)
        archive(case,reason,list(mutant.items()))
    replace('hash_manifest','member_hash','README.txt',perturb(files['README.txt'],0),False)
    replace('web','web_hash','spanver/web.py',perturb(files['spanver/web.py'],-1))
    replace('api','client_hash','spanver/api.py',perturb(files['spanver/api.py'],-1))
    replace('foreign_plugin','technical_tag',f.PLUGIN,opposite[f.PLUGIN])
    replace('foreign_table','asset_pair',f.RUNTIME,f.paired7.template())
    replace('damaged_table','asset_pair',f.RUNTIME,perturb(files[f.RUNTIME],0))
    replace('damaged_model','model_hash',f.MODEL,perturb(files[f.MODEL],0))
    replace('legacy_resource','reference_files','spanver/share_calibration.json',perturb(files['spanver/share_calibration.json'],0))
    init='spanver/__init__.py'
    assert b'0.4.1' in files[init]
    replace('version','version',init,files[init].replace(b'0.4.1',b'0.4.0',1))
    for v,p in f.CACHES.items():
        for reason,ix in [('magic',0),('flags',4),('source_hash',8),('body',-1)]:
            label=reason+'_'+v
            replace(label,label,p,perturb(files[p],ix))
    reject('damaged_zlib','asset_stream',lambda:f.runtime_table(perturb(files[f.RUNTIME],0)))
    reject('trailing_zlib','asset_stream',lambda:f.runtime_table(files[f.RUNTIME]+b'!'))
    reject('technical_not_release','release_name',lambda:f.release(tag,note['model'],{note['model']}))
    assert len(controls)==25
    source=files[f.PROD]
    plain=f.uncompressed(files[f.MODEL],'model_stream')
    sample=json.loads(plain)
    name=note['model']
    assert sample['name']==name
    replace('new_import','product_graph',f.PROD,source+b'\nimport fractions as regression_unused5\n')
    replace('dynamic_import','dynamic_import',f.PROD,source+b'\ndef unused_import_hook5():\n    return __import__("fractions")\n')
    replace('other_code','product_source',f.PROD,source+b'\nUNUSED_REGRESSION5=True\n')
    token=('NAME = '+repr(name)+'\n').encode()
    assert source.count(token)==1
    replace('hidden_literal_comment','literal_shape',f.PROD,source.replace(token,token[:-1]+b' # extra\n'))
    def agreed(newplain,newname=name):
        packed=zlib.compress(newplain)
        updated=source
        for old,new in [(repr(name),repr(newname)),(ref[f.MODEL],f.sha(packed)),(f.sha(plain),f.sha(newplain))]:
            assert updated.count(old.encode())==1
            updated=updated.replace(old.encode(),new.encode())
        return updated,packed
    def change(label,why,newplain):
        updated,packed=agreed(newplain)
        clone=dict(files)
        clone[f.PROD]=updated
        clone[f.MODEL]=packed
        clone[f.INDEX]=rebuild(clone)
        archive(label,why,list(clone.items()))
    damaged=json.loads(plain)
    damaged['theta'][0]+=1
    damaged['model']['theta'][0]+=1
    change('coordinated_numbers','model_projection',f.dag.js(damaged,sort=False))
    change('coordinated_wrong_name','model_name_binding',f.dag.js(dict(sample,name='CONTROLLER-CHECK-ONLY'),sort=False))
    change('coordinated_extra_space','model_serialization',plain+b' ')
    foreign=json.loads(f.uncompressed(opposite[f.MODEL],'model_stream'))
    change('coordinated_alternate_weights','model_projection',f.dag.js(dict(foreign,name=name),sort=False))
    reject('unapproved_name','release_name',lambda:f.release(tag,'UNREGISTERED-NAME',set()))
    clone=dict(files)
    for key in (f.RUNTIME,f.PLUGIN,f.PROD,f.MODEL,*f.CACHES.values()):clone[key]=opposite[key]
    clone[f.INDEX]=rebuild(clone)
    archive('foreign_asset_composition','technical_tag',list(clone.items()))
    contract=manifest['formats']['identity']
    changed_contract=dict(contract)
    changed_contract[tag]=dict(contract[tag],dag=contract[other]['dag'])
    reject('swapped_dependency_dag','dependency_dag',lambda:f.choose([tag],changed_contract,source,plain,ref[f.MODEL],name,tag))
    unreal=list(f.PINS)
    need_other={k:contract[other] for k in unreal}
    assert len(need_other)==2 and len(unreal)==2
    reject('unregistered_composition','registered_composition',lambda:f.choose(unreal,need_other,source,plain,ref[f.MODEL],name,None))
    # Only in-memory normalisation of the three source literals and the single JSON name. No mock-release archive.
    pin=f.PINS[tag]
    testname=pin['method']
    newplain=f.dag.js(dict(sample,name=testname),sort=False)
    sr,packed=agreed(newplain,testname)
    assert sr!=source and newplain!=plain
    assert f.choose([tag],contract,sr,newplain,f.sha(packed),testname,None)==tag
    assert f.choose(list(f.PINS),contract,sr,newplain,f.sha(packed),testname,None)==tag
    ident=contract[tag]
    f.release(tag,testname,{testname})
    f.carrier(tag,ident,testname,newplain,f.dag.guide(files['README.txt'],testname))
    note['rename_in_memory_only']=True
    assert len(controls)==37
    # Exercise the decoder directly without regenerating a distributable or bypassing ZIP identity checks.
    p=f.paired7
    import lexical7
    leg=proof[tag.lower()]
    active,link=f.dag.active_sources(files,leg,tag,pin)
    assert link==ident['lexical']
    moved=False
    owner=active[f.PLUGIN if moved else f.PROD]
    caller=active[f.PROD] if moved else None
    raw=f.uncompressed(files[f.RUNTIME],'asset_stream')
    (vals,keys,bindings),wire,_=p.prefix(raw)
    n=int.from_bytes(wire[:4],'little')
    assert n==26951 and 0 in wire[4:4+n]
    reject('paired_length','paired_count',lambda:p.decode(perturb(wire,0),keys))
    reject('paired_tail','paired_size',lambda:p.decode(wire+b'!',keys))
    reject('paired_dictionary','paired_words',lambda:p.decode(perturb(wire,n+4),keys))
    changed=[list(row) for row in keys]
    changed[-1][6]+=4
    reject('paired_offset','paired_offsets',lambda:p.decode(wire,changed))
    changed_values=list(vals)
    changed_values[144]+='!'
    reject('f29_expression','slot_expression',lambda:p.placement(owner,changed_values,keys,caller))
    bad_flag=[list(row) for row in keys]
    bad_flag[75][1]^=2
    reject('f29_flag','slot_expression',lambda:p.placement(owner,vals,bad_flag,caller))
    swap=dict(files)
    a,b=f.CACHES['310'],f.CACHES['312']
    swap[a],swap[b]=swap[b],swap[a]
    swap[f.INDEX]=rebuild(swap)
    archive('cross_abi','magic_310',list(swap.items()))
    for abi,path in f.CACHES.items():
        assert opposite[path][8:16]!=files[path][8:16]
        replace('foreign_pyc_'+abi,'source_hash_'+abi,path,opposite[path])
    replace('edited_plugin','asset_pair',f.PLUGIN,perturb(files[f.PLUGIN],-1))
    wrong=f.PINS[other]['method']
    reject('different_registered_id','release_name',lambda:f.release(tag,wrong,{wrong,testname}))
    reject('wrong_guide','release_guide',lambda:f.carrier(tag,ident,testname,newplain,ref['README.txt']))
    reject('wrong_envelope','release_envelope',lambda:f.carrier(tag,ident,testname,plain,ident['guide']))
    reject('missing_release_change','release_delta',lambda:f.complete_delta(ref,ref))
    assert len(controls)==51
    # Authenticator exercised on fabricated in-memory metadata. No release or receipt is read, staged or created.
    url='work/w64/regression/in-memory-example-eight.zip'
    zsha=f.sha(b'static metadata example, not a ZIP')
    key=f.dag.KEYS[tag]
    # Test the binding function only. No package is produced and no real release lock is opened.
    key_hash=manifest['formats']['sealed_sources']['inputs'][tag]
    pin=dict(pin,input_sha256=key_hash,input_path=key)
    row=dict(role='primary',name=testname,zip=url,zip_sha256=zsha,input_sha256=key_hash)
    alt=dict(row,role='comparison',name=wrong,input_sha256=manifest['formats']['sealed_sources']['inputs'][other])
    metadata=dict(pinned={key:key_hash},products=[row,alt])
    def match(record):return f.primary(record,testname,url,zsha,pin)
    assert match(metadata)['input_path']==key
    reject('comparison_first','freeze_primary',lambda:match(dict(metadata,products=[alt,row])))
    reject('two_primary','freeze_primary',lambda:match(dict(metadata,products=[row,row])))
    reject('foreign_input','freeze_input',lambda:match(dict(metadata,products=[dict(row,input_sha256=alt['input_sha256'])])))
    reject('missing_input_path','freeze_reference',lambda:match(dict(metadata,pinned={})))
    reject('misbound_zip','freeze_zip',lambda:match(dict(metadata,products=[dict(row,zip_sha256=pin['zip'])])))
    reject('misbound_name','freeze_name',lambda:match(dict(metadata,products=[dict(row,name=wrong)])))
    reject('no_primary','freeze_products',lambda:match(dict(metadata,products=[])))
    reject('rehearsal','freeze_mode',lambda:match(dict(metadata,mode='rehearsal')))
    reject('misbound_path','freeze_zip',lambda:match(dict(metadata,products=[dict(row,zip=url+'.old')])))
    assert len(controls)==60
    stale=('work/w64/runtime/release45/control-b/inputs/' if tag=='L48' else 'work/w64/runtime/release40/control-a/inputs/')+testname+'.json'
    reject('previous_controller','freeze_reference',lambda:match(dict(metadata,pinned={stale:pin['input_sha256']})))
    incorrect=json.loads(plain)
    incorrect['model']['recipe'][1]+=1
    change('coordinated_recipe','model_projection',f.dag.js(incorrect,sort=False))
    badsource=owner.replace(b'def _many(',b'def _many_corrupt(')
    assert badsource!=owner
    reject('f41_body','edit_recovery',lambda:p.placement(badsource,vals,keys,caller))
    fake=dict(files)
    if tag=='L46':
        fake[f.PLUGIN]=files[f.PLUGIN].replace(('def '+pin['switch']+'(').encode(),b'def altered_switch(')
    else:
        fake[f.PLUGIN]=files[f.PLUGIN].replace(b'switch38=_implementation48.switch38',b'shift38=_implementation48.switch38')
    assert fake[f.PLUGIN]!=files[f.PLUGIN]
    predicted={'imports':note['bridge']['imports']}
    reject('plugin_export','plugin_exports',lambda:f.dag.api_check(tag,pin,fake,predicted))
    assert len(controls)==64
    if pin['lexical'] is None:
        reject('fake_compression','lexical_unexpected',lambda:f.dag.active_sources(files,dict(leg,lexical={}),tag,pin))
    else:
        compact=leg['lexical']
        key=next((k for k,c in compact.items() if c['applied']),None)
        if key is None:
            altered={k:dict(v,source='0'*64) for k,v in compact.items()}
            reject('false_origin','lexical_unused',lambda:f.dag.active_sources(files,dict(leg,lexical=altered),tag,pin))
        else:
            altered=dict(compact)
            altered[key]=dict(compact[key],gaps=compact[key]['gaps']-1)
            reject('false_map','lexical_size',lambda:f.dag.active_sources(files,dict(leg,lexical=altered),tag,pin))
    altered=dict(active)
    altered[f.PLUGIN]=active[f.PLUGIN]+b'\n'
    reject('different_parent','origin_plugin',lambda:f.dag.parent_check(tag,pin,altered))
    note['primary_metadata_only']=True
    note['lexical']=link
    assert len(controls)==66 and len({r['case'] for r in controls})==66
    old=f.dag.gc.strict(f.dag.gc.read(f.HERE/'admissions7.json',f.dag.ATT))
    original=old['results'][f.dag.PRIOR[tag]]['negative']
    assert [(r['case'],r['expected']) for r in original]==[(r['case'],r['expected']) for r in controls]
    note['historical_controls']=len(original)
    if tag=='L48':
        # Verify exact PEP 552 bodies with and without the immutable lexical transformation.
        original_bytes=f.generated(active[f.PROD])
        note['restored_cache_bodies']={}
        for version,path in f.CACHES.items():
            assert original_bytes[version][16:]==files[path][16:] and original_bytes[version][:8]==files[path][:8]
            assert original_bytes[version][8:16]!=files[path][8:16]
            note['restored_cache_bodies'][version]=f.sha(original_bytes[version][16:])
            assert note['restored_cache_bodies'][version]==leg['body_sha256'][path]
        guard=f.dag.binding
        code,bridge=active[f.PROD],active[f.PLUGIN]
        role=bridge.replace(b'from .product import _runtime48,',b'from .other import _runtime48,')
        assert role!=bridge
        reject('false_owner','plugin_owner',lambda:guard(tag,code,role))
        substitute=bridge.replace(b'_implementation48=_runtime48()',b'_implementation48=other()')
        assert substitute!=bridge
        reject('missing_factory','plugin_api',lambda:guard(tag,code,substitute))
        stale=code+b'\nfrom .plugin64 import switch38\n'
        reject('dynamic_edge','runtime_import',lambda:guard(tag,stale,bridge))
        link=b'switch38=_runtime48().switch38'
        assert code.count(link)==2
        mislink=code.replace(link,b'switch38=_runtime48().other',1)
        reject('incorrect_reference','binding_name',lambda:guard(tag,mislink,bridge))
        fewer=code.replace(link,b'pass',1)
        reject('missing_reference','binding_count',lambda:guard(tag,fewer,bridge))
        altered=code.replace(b'def _runtime48():',b'def another():')
        reject('missing_namespace','plugin_factory',lambda:guard(tag,altered,bridge))
        poison=f.dag.gc
        for case,k in [('legacy_version',poison.V26),('legacy_unpack',poison.TREE),('shared_q',poison.ENTRY)]:
            replace(case,'reference_files',k,perturb(files[k],-1))
        assert len(controls)==75
    return dict(positive=note,negative=controls,accepted=1,rejected=len(controls),unexpected=0,technical_only=True)
def matrix(manifest,manifest_sha):
    report={tag:challenge(tag,manifest) for tag in f.PINS}
    assert len(report)==2
    assert len({x['positive']['source'] for x in report.values()})==2
    assert len({x['positive']['legacy_routes'] for x in report.values()})==2
    assert len({x['positive']['bridge']['sha256'] for x in report.values()})==2
    for v in f.CACHES:
        assert len({x['positive']['pycs'][v]['source_hash'] for x in report.values()})==2
    return dict(revision='R64.8',manifest=manifest_sha,control='static admissions only',
                totals={'technical_passed':len(report),'negative_rejected':sum(x['rejected'] for x in report.values()),'unexpected':0},
                pytest_runs=0,product_executions=0,release_runs=0,client_runs=0,results=report,
                test_scope=manifest['formats']['test_scope']['counts'],issuer={'L46':'R45','L48':'R52'},
                issuer_bindings=manifest['formats']['sealed_sources']['inputs'],
                cache_count=4,restored_body_count=2)
