"""Rehearsal and release share an offline verifier. Only local files on drive F."""
from pathlib import Path,PurePosixPath
import os,sys,re,collections,zipfile,hashlib,zlib,json,math,itertools,ast,time,subprocess
D=Path(__file__).resolve().parent
W=D.parent
assert D==Path(os.environ['WORK64'])/'qualification' and D.drive.upper()=='F:' and __debug__
sys.path[:0]=[str(D),str(W),str(W/'review')]
from flow64 import *
from funcbase63 import run_process,verify_directory,env_clean,run_rows
from ops63 import new_marker
import recount63 as audit
from common62 import evaluate
from tools.rule39 import metrics as official
import interval64 as ci
V=Path(os.environ['WORK63'])
OUT=Path(os.environ['OUT64'])
BASE=OUT.parents[1]
assert sha(D/'plan.md')==read(D/'registration.json')['plan']=='e1b0c04c394c20070848ff3220c4c4dc10fbe82a89e572beca3abaedb796e30b'
assert sha(W/'plan.md')==read(D/'registration.json')['base'] and sha(W/'review/plan.md')==read(W/'review/registration.json')['plan']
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
def begin_once(file,data):
    assert W in file.parents and file==file.resolve()
    return new_marker(file,dict(utc=now(),**data))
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
def unpack64(src,h,folder):
    files,cfg,info=envelope(src,h)
    assert D in folder.parents and folder.resolve()==folder
    if not folder.exists():
        folder.mkdir(parents=True,exist_ok=False)
        for n,b in files.items():
            p=folder/n
            assert p.resolve()==p and folder in p.parents
            save_bytes(p,b)
    assert verify_directory(src,folder,h)==len(files)
    return cfg,info
def verify_record(r,row,tag,fold=False):
    a=row['model_output'];d=row['document_text']
    assert isinstance(r,dict) and isinstance(r['spans'],list)
    def value(x):return type(x) in (int,float) and math.isfinite(x) and 0.<=x<=1.
    assert value(r['answer_risk']) and value(r['ai_share'])
    stats=r['meta'];items=r['spans']
    assert stats['backend']=='compact' and stats['method']==tag and stats['n_spans']==len(items)
    assert stats['answer_len']==len(a) and stats['doc_len']==len(d)
    if len(a)<=4096 and len(d)<=65536:assert stats['path']=='plugin64'
    else:assert stats['path'].startswith('E2-')
    assert stats['tokens']==len(re.findall(r'\S+',a))>0
    assert len(stats['token_features'])==len(stats['token_feature_means'])==5
    assert all(type(x) in (int,float) and math.isfinite(x) for x in stats['token_feature_means'])
    if fold:
        assert not stats['ai_share_calibrated'] and stats['ai_share_estimator']=='mechanical-fold'
    else:assert stats['ai_share_validation_accepted'] and not stats['ai_authorship_verified']
    prev=-1
    for span in items:
        l,h=span['start'],span['end']
        assert type(l)==type(h)==int and prev<l<=h<len(a)
        assert isinstance(span['type'],str) and span['type'] and value(span['confidence']) and value(span['risk'])
        if 'text' in span:assert span['text']==a[l:h+1]
        prev=h
    assert abs(round(max((s['risk'] for s in items),default=0.),4)-r['answer_risk'])<1e-12
    return stats['tokens']
def counters(rows,records,name,fold=False):
    assert len(rows)==len(records)>0
    tokens=sum(verify_record(rec,row,name,fold) for row,rec in zip(rows,records,strict=True))
    spans=[r['spans'] for r in records]
    result=evaluate(rows,spans)
    mat=audit.matrix(rows,spans)
    vec=audit.total(mat)
    audit.verify_levels(result,vec)
    assert tokens==sum(vec[12:16]) and len(rows)==sum(vec[16:20])
    assert list(vec)==list(total25(result))
    types,n=audit.type_correct(rows,spans)
    assert types==result['type_correct'] and n==result['span_strict']['tp']
    v=list(map(int,vec))
    return dict(pairs=len(rows),tokens=tokens,spans=sum(map(len,spans)),method=name,levels=LEVELS,
        total=v,metrics=result,coord_sha=digest([audit.tos(x) for x in spans]),observations=digest(mat),type_correct=types,
        type_denominator=n,raw=ci.raw(v),gaps=list(ci.targets(v)),accept=common_gate(v)),mat
def qualified(lock_path,h):
    lock_path=safe_file(lock_path)
    assert lock_path==D/'release-lock.json' and sha(lock_path)==h
    cfg=strict(lock_path.read_bytes())
    assert cfg['state']=='frozen' and cfg['protocol_version']=='1.0.0' and cfg['held_authorized'] is False
    assert cfg['val_mode']=='single-confirmation' and cfg['proposal']==sha(D/'plan.md')
    for n,expected in cfg['pinned'].items():
        assert sha(safe_file(BASE/n))==expected,n
    assert 1<=len(cfg['products'])<=2
    for i,item in enumerate(cfg['products']):
        assert item['role']==['primary','comparison'][i]
        path=safe_file(BASE/item['zip'])
        assert sha(path)==item['zip_sha256']
        if i==0:assert sha(safe_file(BASE/item['exe']))==item['exe_sha256']
        folder=D/item['folder']
        assert D in folder.parents and folder.resolve()==folder
        assert verify_directory(path,folder,item['zip_sha256'])==item['entries']
        assert envelope(path,item['zip_sha256'])[2]['name']==item['name']
    return cfg
