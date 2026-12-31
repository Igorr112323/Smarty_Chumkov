"""R64.3 technical preflights and deliberate in-memory corruptions. No executable products, no pytest."""
import hashlib,io,json,warnings,zipfile
from pathlib import Path
import format3 as f,page_assertions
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
    other='P6' if tag=='M6' else 'M6'
    files,ref=f.material(tag)
    opposite,_=f.material(other)
    d,note,compiled=f.validate(files,manifest,technical=tag)
    assert d==ref and len(d)==86 and all(q['equal'] for q in note['pycs'].values())
    page=page_assertions.check(f.HERE/'pinned/tests/test_api.py',f.literal(files['spanver/web.py'],'PAGE'))
    assert page['passed']==10
    note['page_checks']=page['passed']
    note['zip']=f.PINS[tag]['zip']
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
    assert len(controls)==25 and len({r['case'] for r in controls})==len(controls)
    return dict(positive=note,negative=controls,accepted=1,rejected=len(controls),unexpected=0,technical_only=True)
def matrix(manifest):
    report={tag:challenge(tag,manifest) for tag in f.PINS}
    return dict(revision='R64.3',manifest=f.sha((f.HERE/'manifest3.json').read_bytes()),control='static admissions only',
                totals={'technical_passed':len(report),'negative_rejected':sum(x['rejected'] for x in report.values()),'unexpected':0},
                pytest_runs=0,product_executions=0,release_runs=0,results=report)
