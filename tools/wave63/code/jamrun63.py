"""Offline QEMU TCG guest launch and transcript validator. Never mount or expose any host drive."""
from pathlib import Path
import os,sys,json,re
C=Path(__file__).resolve().parent
sys.path.insert(0,str(C))
from jammy63 import BASE,WORK,sha,read,save,execute,check_env,check,addrun,blob,now
REG='809fe1601ccc573ebcb36e0551f3c58075a3e84295b854147f9734d99a21422d'
NAMES=('ENV','TRAIN','MATRIX','FOREST','RESULT')
def parse(data):
    records={}
    for raw in data.splitlines():
        if raw.startswith(b'RECORD_'):
            tag,h,payload=raw.split(b' ',2)
            name=tag.decode().removeprefix('RECORD_')
            assert name in NAMES and name not in records and check(payload)==h.decode()
            records[name]=json.loads(payload)
    return records
def launch(which,stage):
    assert re.fullmatch(r'audit[0-9]{2}',which) and re.fullmatch(r'fit[0-9]{2}',stage)
    env=check_env('lab01')
    root=Path(os.environ['ROOT_PROJECT']).resolve()
    old=Path(os.environ['OLD_DEV']).resolve()
    prepared=BASE/which
    assert root.drive==old.drive==env.drive==prepared.drive=='F:'
    where=WORK/'publication/jammy'
    assert sha(where/'registration.json')==REG
    m=read(where/'registration.json')
    assert m['plan']==sha(where/'plan.md') and m['env']==sha(env/'environment.json')
    orig=read(prepared/'start.json')
    assert orig['reg']==REG and orig['sha256']==sha(prepared/'train.json') and orig['rows']==2584
    assert orig['script']==sha(C/'jaminput63.py')
    assert orig['val_in_guest']==0 and orig['val_train_ancestor_overlap']==0 and not orig['held_access']
    assert m['checks']['code/jammy63.py']==sha(C/'jammy63.py')
    assert m['tests']['exit.json']==sha(env/'smoke01/exit.json')
    test=read(env/'smoke01/exit.json')
    assert test['rc']==0 and test['success'] and test['zero']
    files={}
    for n,h in m['sources'].items():
        if n.endswith('.txt'):continue
        assert (n.startswith('spanver/') or n=='tools/train_detector_ranker.py') and '..' not in n and n.count('/')==1
        assert sha(root/n)==h
        files[n]=(root/n).read_bytes()
    a='tools/detector_augmentation.py'
    assert sha(old/a)==m['aug']
    files[a]=(old/a).read_bytes()
    for n in ('arithmetic63.py','parity63.py'):
        assert sha(C/n)==m['checks']['code/'+n]
        files[n]=(C/n).read_bytes()
    for n in ('train.json','start.json'):files[n]=(prepared/n).read_bytes()
    files['entry.py']=(C/'jamguest63.py').read_bytes()
    reference=json.loads(files['spanver/ranker_weights.json'])
    data={n:reference[n] for n in ['config','training']}
    files['fixed.json']=json.dumps(data,ensure_ascii=False,allow_nan=False).encode()
    spec=dict(registration=REG,files={k:check(v) for k,v in files.items()},driver=sha(Path(__file__)))
    dest=env/stage
    dest.mkdir()
    save(dest/'spec.json',spec)
    files['spec.json']=(dest/'spec.json').read_bytes()
    addrun(dest,{'experiment/'+n:v for n,v in files.items()})
    result=execute(env,dest,seconds=46400)
    recs=parse((dest/'console.txt').read_bytes())
    print('Reached',list(recs),flush=True)
    assert result['rc']==0 and result['success'] and result['zero'] and tuple(recs)==NAMES
    for key,value in recs.items():save(dest/(key+'.json'),value)
    save(dest/'complete.json',dict(utc=now(),program=sha(Path(__file__)),reg=REG,
         summary={k:sha(dest/(k+'.json')) for k in NAMES},
         spec=sha(dest/'spec.json'),begin=sha(dest/'begin.json'),end=sha(dest/'exit.json')))
    print('Assignment',recs['RESULT']['comparison'],'exact bytes',recs['RESULT']['exact_bytes'],
          'proof',sha(dest/'complete.json'),now(),flush=True)
if __name__=='__main__':launch(*sys.argv[1:])
