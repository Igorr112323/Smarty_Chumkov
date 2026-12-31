"""Read only the new synthetic ZIPs. No imports of the qualification harness or access to data."""
import ast,os,sys,hashlib,re,zipfile,math,json,zlib
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from test47 import b,task_limits,BUNDLES
from adapter47b import PLAN,NAME,RECIPE,ACTIVE_SHA,W,exact_json,active
BASE=W.parents[1]
assert BASE==Path(r'F:\Smarty_Chumkov_work')
def sha(src):return b.shafile(src)
def jbytes(x):
    return json.dumps(x,sort_keys=True,ensure_ascii=False,allow_nan=False,separators=(',',':')).encode()
def digest(x):
    return hashlib.sha256(jbytes(x)).hexdigest()
def safe_file(file):
    p=Path(file)
    assert p.is_absolute() and BASE in p.parents and p.resolve(strict=True)==p and p.is_file() and not p.is_symlink()
    return p
def H(data):return hashlib.sha256(data).hexdigest()
def strict(p):
    def pairs(seq):
        r=dict(seq)
        assert len(r)==len(seq)
        return r
    def invalid(x):raise ValueError('non-finite')
    return json.loads(p,object_pairs_hook=pairs,parse_constant=invalid)
def envelope(src,h):
    safe_file(src)
    assert sha(src)==h
    with zipfile.ZipFile(src) as bundle:
        names=bundle.namelist()
        assert len(set(name.lower() for name in names))==len(names) and len(names)<1000
        for x in bundle.infolist():
            key=x.filename
            assert (re.fullmatch(r'[A-Za-z0-9_./+\-]+',key) and ':' not in key and not key.startswith('/')
              and all(s not in ('','.','..') for s in key.split('/')) and not x.is_dir())
            assert not any(k in key.lower() for k in ['splits.json','held','semantic_acceptance.json','train.jsonl','val.jsonl'])
            assert (x.external_attr>>16)&0o170000!=0o120000
        assert sum(q.file_size for q in bundle.infolist())<110*1024*1024
        assert not bundle.testzip()
        files={n:bundle.read(n) for n in names}
    lines=files['SHA256SUMS.txt'].decode().splitlines()
    listed={n:d for d,n in (l.split('  ',1) for l in lines)}
    assert len(lines)==len(listed)==len(files)-1
    assert {n:H(blob) for n,blob in files.items() if n!='SHA256SUMS.txt'}==listed
    assert files['spanver/__init__.py'].decode().strip()=='__version__ = "0.4.1"'
    encoded=files['spanver/model64.json.z']
    raw=zlib.decompress(encoded)
    cfg=strict(raw)
    assert set(cfg)=={'name','theta','model','long','schema'} and cfg['schema']=='compact64.1'
    assert cfg['theta']==cfg['model']['theta'] and len(cfg['theta'])==10
    assert cfg['long']=={'name':'Q-18651','stage':'Q','schema':'compact63.1','recipe':[1,3,3,.7,.25,3]}
    assert all(type(i) in (int,float) and math.isfinite(i) for i in cfg['theta'])
    meta={}
    for t in ast.parse(files['spanver/product.py'].decode('utf8')).body:
        if isinstance(t,ast.Assign) and isinstance(t.targets[0],ast.Name) and t.targets[0].id in ['NAME','MODEL_SHA','CALIBRATION_SHA','NUMERIC_SHA','ROUTE_LIMITS']:
            meta[t.targets[0].id]=ast.literal_eval(t.value)
    assert meta['MODEL_SHA']==H(encoded) and meta['NUMERIC_SHA']==H(raw)
    assert meta['NAME']==cfg['name'] and tuple(meta['ROUTE_LIMITS'])==(4096,65536)
    assert meta['CALIBRATION_SHA']==H(files['spanver/share_calibration.json'])
    info=dict(name=cfg['name'],zip_sha256=h,bytes=src.stat().st_size,unpacked=sum(map(len,files.values())),
        sha_list=H(files['SHA256SUMS.txt']),entries=len(files),model_resource=H(encoded),model_decoded=H(raw),
        model_json=digest(cfg),plugin_model=digest(cfg['model']),theta=digest(cfg['theta']),calibration=meta['CALIBRATION_SHA'],
        product=H(files['spanver/product.py']),short=meta['ROUTE_LIMITS'],long=cfg['long'],recipe=cfg['model']['recipe'])
    return files,cfg,info

def source_parts(path,keys):
    raw=b.read(path).decode('utf8')
    return {fn.name:ast.dump(fn) for fn in ast.parse(raw).body if isinstance(fn,ast.FunctionDef) and fn.name in keys}
def check(folders):
    original=W/'qualification/qpaths64.py'
    common=W.parent/'repo/tools/wave62/common62.py'
    pins={original:'cf867a5185a3b086a4c83f1c6491f5607e9313fca7409f7526529eae2ce97114',
          common:'8f64fb130d5d20a96d8feba518e28ade90e2dd5f4ff41e2bc93f2b3d1b499f91'}
    script=Path(__file__).resolve()
    for path,keys in [(original,('safe_file','H','strict','envelope')),(common,('digest','jbytes'))]:
        assert sha(path)==pins[path]
        assert len(source_parts(path,keys))==len(keys)
        assert source_parts(path,keys)==source_parts(script,keys)
    outputs={}
    for k,(sub,pin) in folders.items():
        expected=active(k)[0]
        s=json.loads(b.read(HERE/sub/k/'selected.json'))
        assert s['sha256']==pin
        src=HERE/s['path']/b.PACKED
        files,cfg,report=envelope(src,pin)
        rec=json.loads(b.read(src.parent/'receipt.json'))
        assert len(files)==86 and report['name']=='TECH-'+NAME[k]
        assert report['recipe']==RECIPE[k] and exact_json(cfg['model'])==exact_json(expected)
        assert H(exact_json(cfg['model']))==ACTIVE_SHA[k]
        assert report['model_decoded']==rec['model_json']==s['model']
        # common62.digest has no final LF. bundle64.json_bytes always appends LF.
        assert report['plugin_model']==digest(expected) and report['theta']==digest(expected['theta'])
        assert H(jbytes(expected)+b'\n')==rec['plugin_model'] and H(jbytes(expected['theta'])+b'\n')==s['theta']
        report.update(bundle_model_sorted_lf=rec['plugin_model'],bundle_theta_sorted_lf=s['theta'])
        assert report['model_resource']==s['packed'] and report['bytes']<=600000
        outputs[k]=dict(report,exact_model=ACTIVE_SHA[k])
    return dict(outputs=outputs,plan=PLAN,sha=sha(script),checked={p.name:v for p,v in pins.items()},
       technique='function AST identity, no imports of qualification code or evaluator, SHA via bundle64, BASE via absolute W')
if __name__=='__main__':
    usage=task_limits()
    verified=check(BUNDLES)
    dest=HERE/'compliance/envelopes.json'
    b.write(dest,b.receipt(dict(verified,job=usage())))
    print('Envelopes',sha(dest),{k:v['name'] for k,v in verified['outputs'].items()})
