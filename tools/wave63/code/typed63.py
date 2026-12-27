"""Artifact address map. No dataset or model fitting code is run on import."""
from ship63 import *
from pathlib import Path
import zlib
STARTERS=FIRSTBATCH+tuple('NOQRSTUVWX')
PREFLIGHT='dfdf9dd1196e44f25a3515cfc3b3f2ff014b860b3816b085358024af3b36cd43'
INSPECTOR=CODE/'technical63.py'
TECH=RUN/'preflight'
def suffix(stage):
    assert stage.isascii() and stage.isalpha() and len(stage)<=4
    if stage in FIRSTBATCH:return ''
    if stage=='N':return '-later'
    if stage=='S':return '-deep'
    return '-final'
def outlet(stage):return RUN/('ship'+suffix(stage))
def verification(stage):return RUN/('cross'+suffix(stage))/stage
def index(stage):return outlet(stage)/stage/'index.json'
def archive(it):return getpath(it['stage'],it['index'],outlet(it['stage']))
def unpacked(it):return TECH/it['stage']/it['name']
def smoke(it):return TECH/it['stage']/(it['name']+'.json')
def catalog(stage):
    i=read(index(stage))
    assert i['stage']==stage and i['identical'] and i['release']==VERSION
    assert [x['index'] for x in i['items']]==book(stage)['frozen']
    for x in i['items']:
        assert all(x[k]==v for k,v in spec(stage,x['index']).items())
    return i['items']
def verify_bytes(it,raw):
    assert rawhash(raw)==it['sha256'] and len(raw)==it['bytes']
    assert it['zip_ok']==(len(raw)<=600000) and it['baseline']==BASE
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        names=z.namelist()
        assert not z.testzip() and len(names)==len(set(names))==it['files']
        parts={n:z.read(n) for n in names}
    assert it['internal_bytes']==sum(map(len,parts.values()))
    assert it['executable_code']==digest({k:rawhash(v) for k,v in parts.items() if k.endswith(('.py','.pyc'))})
    assert rawhash(parts['SHA256SUMS.txt'])==it['manifest']
    labels={name:h for h,name in (line.split('  ',1) for line in parts['SHA256SUMS.txt'].decode('ascii').splitlines())}
    assert labels=={k:rawhash(v) for k,v in parts.items() if k!='SHA256SUMS.txt'}
    files=baseline_files()
    for n,field in [('web.py','web'),('share_calibration.json','share_calibration')]:
        name='spanver/'+n
        assert parts[name]==files[name] and rawhash(parts[name])==it[field]
    assert it['selection']==sha(RUN/it['stage']/'lock.json')
    assert it['shared_inference']==rawhash(parts['spanver/entry63.py'])
    blob=parts['spanver/compact63.dat']
    assert it['model_sha256']==rawhash(blob) and it['model_bytes']==len(blob)
    model=decode(blob)
    assert encode(model)==blob
    assert model['name']==it['name'] and model['schema']==it['compact_schema']
    assert model['recipe']==it['recipe'] and model['stage']==it['stage']
    assert digest(model)==it['numerical_config']
    assert digest(model['weights'])==it['raw_weights'] and digest(model['weights']['theta'])==it['theta']
    assert digest({k:v for k,v in model.items() if k!='weights'})==it['config']
    assert preamble(it,blob,parts['spanver/share_calibration.json']) in parts['spanver/product.py']
def child(exe,script,it,*args,source=None,timeout=180):
    work=unpacked(it)
    cmd=[exe,'-I','-B','-S','-X','utf8',str(script),it['name'],*args]
    job=subprocess.run(cmd,capture_output=True,input=source,timeout=timeout,cwd=work,env=env_clean())
    if job.returncode:raise RuntimeError(it['name']+' '+job.stderr.decode('utf8','replace')[-1250:])
    return job.stdout
def integrity(it):
    raw=archive(it).read_bytes()
    verify_bytes(it,raw)
    extract(raw,unpacked(it))
    return dict(name=it['name'],sha256=it['sha256'],plan=plan('preflight'),
                worker=sha(INSPECTOR),code=sha(CODE/'typed63.py'))
def run_tech(stage):
    assert plan('preflight')==PREFLIGHT
    count=cases=0
    for it in catalog(stage):
        info=integrity(it)
        path=smoke(it)
        if path.exists():
            earlier=read(path)
            assert all(earlier[k]==v for k,v in info.items())
            record=earlier
        else:
            both=[json.loads(child(exe,INSPECTOR,it)) for exe in [os.environ['PY10'],sys.executable]]
            assert [o['version'] for o in both]==['3.10.11','3.12.14']
            assert all(o['name']==it['name'] and o['inputs']==12 for o in both)
            same={k:both[0][k]==both[1][k] for k in ['inputs','tokens','spans','coord','pred','response']}
            record=lock(path,dict(info,utc=now(),measurements=both,equal=same))
        assert record['equal']['coord'] and record['equal']['tokens']
        count+=1
        cases+=sum(i['inputs'] for i in record['measurements'])
    print('technical',stage,count,cases,'inputs',now(),flush=True)
if __name__=='__main__':
    for stage in (sys.argv[1].split(',') if len(sys.argv)>1 else ('E','PE')):run_tech(stage)
