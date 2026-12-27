"""Independent hash-by-hash comparison of the 0.3.0 replay and old aggregate series."""
from pathlib import Path
import os,sys,zipfile,hashlib,json,datetime,platform,csv,io
w=Path(os.environ['WORK63'])
base=Path(os.environ['BASE62'])
p=w/'oldrun/D'
root=Path(os.environ['ROOT_PROJECT'])
def h(data):return hashlib.sha256(data).hexdigest()
def sha(f):return h(f.read_bytes())
def read(f):return json.loads(f.read_bytes())
def j(obj):return json.dumps(obj,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()
def except_keys(obj,keys):return {k:v for k,v in obj.items() if k not in keys}

def comparison():
    zfile=base/'evidence/experiments.zip'
    receipt={'protocol_version':'1.0.0','zip':sha(zfile),'hashes':{},'open_roles':['train','val']}
    with zipfile.ZipFile(zfile) as z:
        for name,drop in [('source_lock',['utc']),('training_P',['utc','end']),('training_P_full',['utc','end']),
                          ('P_lock',['utc','train_sha']),('P_results',['lock','selection']),('full_P_lm',[])]:
            f=p/(name+'.json')
            archive=z.read('D/'+f.name)
            a=json.loads(archive);q=read(f)
            assert except_keys(a,drop)==except_keys(q,drop),name
            if name=='P_lock':
                assert a['train_sha']==h(z.read('D/training_P.json'))
                assert q['train_sha']==sha(p/'training_P.json')
                assert q['grid_sha']==sha(p/'P_grid.g62')
                receipt.update(grid_sha=q['grid_sha'],recipes=q['n'],recipe=q['definitions']['25858'],leaders=q['leaders'])
            if name=='P_results':
                assert a['lock']==h(z.read('D/P_lock.json'))
                assert q['lock']==sha(p/'P_lock.json')
                assert a['selection']==json.loads(z.read('D/P_lock.json')) and q['selection']==read(p/'P_lock.json')
                receipt.update(scopes=sorted(q['metrics']),columns=list(q['metrics']['v7.T']),
                    metrics_sha256=h(j(q['metrics'])),all_metrics_equal=True)
            if name=='training_P':
                assert len(a['fits'])==20
                receipt.update(identical_models=len(a['fits']),folds=len(set((t['scheme'],t['fold']) for t in a['fits'])))
            if name=='training_P_full':
                ts={item['code']:item['sha256'] for item in a['fits']}
                assert ts=={code:sha(p/('full_P_'+code+'.b85')) for code in ('E','F')}
                receipt['full']=ts
            receipt['hashes'][name]=dict(previous=h(archive),fresh=sha(f),common=h(j(except_keys(q,drop))),
                 changes=[k for k in drop if a[k]!=q[k]])
    assert len(receipt['scopes'])==4
    for name in ('baseline','reference','isolation'):
        a=read(p.parent/(name+'.json'));b=read(w/'audit'/(name+'.json'))
        assert except_keys(a,['utc'])==except_keys(b,['utc']),name
    receipt['controls']={s:sha(p.parent/(s+'_control.z')) for s in ['v7','gkf']}
    assert all(sha(w/'audit'/(s+'_control.z'))==u for s,u in receipt['controls'].items())
    receipt['teacher']=read(p.parent/'d1_check.json')
    op=w/'audit/replica62.json'
    if op.exists():assert read(op)==receipt
    else:op.write_bytes(json.dumps(receipt,indent=2,ensure_ascii=False).encode()+b'\n')
    print('replication',sha(op),receipt['identical_models'],receipt['metrics_sha256'],receipt['full'])
if __name__=='__main__':comparison()
