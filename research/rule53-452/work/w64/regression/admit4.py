"""R64.4 technical preflights and deliberate in-memory corruptions. No executable products, no pytest."""
import hashlib,io,json,warnings,zipfile,zlib
from pathlib import Path
import format4 as f,page_assertions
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
    other=next(t for t,p in f.PINS.items() if p['plugin']!=f.PINS[tag]['plugin'] and p['runtime']!=f.PINS[tag]['runtime'])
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
    replace('foreign_plugin','asset_pair',f.PLUGIN,opposite[f.PLUGIN])
    replace('foreign_table','asset_pair',f.RUNTIME,opposite[f.RUNTIME])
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
    replace('new_import','product_graph',f.PROD,source+b'\nimport fractions as regression_unused4\n')
    replace('dynamic_import','dynamic_import',f.PROD,source+b'\ndef unused_import_hook4():\n    return __import__("fractions")\n')
    replace('other_code','product_source',f.PROD,source+b'\nUNUSED_REGRESSION4=True\n')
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
    clone[f.RUNTIME]=opposite[f.RUNTIME]
    clone[f.PLUGIN]=opposite[f.PLUGIN]
    clone[f.INDEX]=rebuild(clone)
    archive('foreign_asset_composition','technical_tag',list(clone.items()))
    contract=manifest['formats']['identity']
    changed_contract=dict(contract)
    changed_contract[tag]=dict(contract[tag],dag=contract[other]['dag'])
    reject('swapped_dependency_dag','dependency_dag',lambda:f.choose([tag],changed_contract,source,plain,ref[f.MODEL],name,tag))
    unreal=[k for k in f.PINS if k!=tag]
    reject('unregistered_composition','registered_composition',lambda:f.choose(unreal,contract,source,plain,ref[f.MODEL],name,None))
    # Only in-memory normalisation of the three source literals and the single JSON name. No mock-release archive.
    testname='IN-MEMORY-TEST-'+tag
    newplain=f.dag.js(dict(sample,name=testname),sort=False)
    sr,packed=agreed(newplain,testname)
    assert sr!=source and newplain!=plain
    assert f.choose([tag],contract,sr,newplain,f.sha(packed),testname,None)==tag
    assert f.choose(list(f.PINS),contract,sr,newplain,f.sha(packed),testname,None)==tag
    note['rename_in_memory_only']=True
    assert len(controls)==37 and len({r['case'] for r in controls})==len(controls)
    return dict(positive=note,negative=controls,accepted=1,rejected=len(controls),unexpected=0,technical_only=True)
def matrix(manifest):
    report={tag:challenge(tag,manifest) for tag in f.PINS}
    return dict(revision='R64.4',manifest=f.sha((f.HERE/'manifest4.json').read_bytes()),control='static admissions only',
                totals={'technical_passed':len(report),'negative_rejected':sum(x['rejected'] for x in report.values()),'unexpected':0},
                pytest_runs=0,product_executions=0,release_runs=0,results=report)
