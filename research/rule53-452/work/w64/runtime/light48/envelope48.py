import ast,os,sys,hashlib,re,zipfile,math,json,zlib
from pathlib import Path
import bundle64 as b
BASE=b.BASE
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

