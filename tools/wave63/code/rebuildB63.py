"""Offline reconstruction of a frozen third-party feature extractor. Open train only."""
from common63 import *
from continuity63 import source
from spanver import semantic62 as sem,evidence62 as ev
from importlib import metadata
import time,zipfile
FOLDER=RUN/'rubert'
BERT='dcfd7583625a80411605ef00093497ddc67d18dbf3ea57eca1a03f48026c58c8'
TRAIN_DIGEST='51f7e562e4c7809e2318b80565e0582a57c5b5f9b2d7b1a046f2956aa121c808'
LEX='2f9be3f6e51a79bd7a3a3c9db163383e594a21503b2340335cd0ed2f9bec36aa'
OLD='8dc3718668fd67621f4d98b9d9ccf0a84340d77c614927e4061c2c74a76cb6c1'
def checked_cache():
    assert plan('bert')==BERT
    assert sha(RUN/'oldrun/A/train_L.z')==LEX
    done=read(FOLDER/'proof.json')
    assert done['all_equal'] and done['start']==sha(FOLDER/'start.json')
    for k in (1,2):assert sha(FOLDER/f'train_B{k}.z')==TRAIN_DIGEST
    return unpack(RUN/'oldrun/A/train_L.z'),unpack(FOLDER/'train_B1.z')
def forbid(name,params):
    if name in ('socket.connect','socket.sendto','socket.getaddrinfo'):
        raise RuntimeError('local mode only')
def go():
    sys.addaudithook(forbid)
    assert plan('bert')==BERT
    assert os.environ['HF_HUB_OFFLINE']==os.environ['TRANSFORMERS_OFFLINE']=='1'
    path=Path(os.environ['BERT63']).resolve()
    manifest=Path(os.environ.get('META63',str(Path(os.environ['COPYFROM63'])/'outputs/evidence/encoders.json')))
    assert sha(manifest)==OLD
    original=read(manifest)['records']['train_B']
    assert original['sha256']==TRAIN_DIGEST and original['role']=='train' and original['n']==551
    assert original['source']==sha(Path(ev.__file__)) and original['encoder']==sha(Path(sem.__file__))
    assert sem.files(path,'B')==original['hashes']
    assert sha(RUN/'oldrun/A/train_L.z')==LEX
    g,_,_,splits,_,receipt=source()
    deps=Path(os.environ['BDEPS63'])
    wheels={}
    for meta in read(deps/'whl.json'):
        p=deps/'wheels'/meta['name']
        assert sha(p)==meta['sha256'].lower()
        assert metadata.version(meta['package'])==meta['version']
        wheels[p.name]=sha(p)
    wheel=deps/'wheels/torch-2.7.1+cpu-cp312-cp312-win_amd64.whl'
    wheels[wheel.name]=sha(wheel)
    assert wheels[wheel.name]=='0bc887068772233f532b51a3e8c8cfc682ae62bef74bf4e0c53526c8b9e4138f' and len(wheels)==21
    runtime=[metadata.version(k) for k in ['torch','transformers','tokenizers']]
    assert runtime==original['versions']
    lock(FOLDER/'start.json',dict(utc=now(),plan=BERT,source=sha(Path(__file__)),wheels=wheels,
         expected=original,train=receipt['receipt'],schemes=receipt['schemes'],lexical=LEX,versions=runtime))
    results=[]
    for j in (1,2):
        clock=time.perf_counter()
        model=sem.Semantic('B',path,1,expected=original['hashes'])
        assert model.versions==runtime
        data=[]
        for i,row in enumerate(g):
            data.append(model.extract(row['model_output'],row['document_text']))
            if i%100==0:print('B',j,i+1,now(),flush=True)
        del model
        target=FOLDER/f'train_B{j}.z'
        if target.exists():assert unpack(target)==data
        else:pack(target,data)
        assert len(data)==551
        results.append(dict(iteration=j,seconds=time.perf_counter()-clock,count=len(data),sha256=sha(target)))
        print(j,results[-1],flush=True)
    equal=all(x['sha256']==TRAIN_DIGEST for x in results)
    lock(FOLDER/'proof.json',dict(utc=now(),results=results,all_equal=equal,start=sha(FOLDER/'start.json')))
    assert equal
    checked_cache()
    print('OK',sha(FOLDER/'proof.json'),now(),flush=True)
if __name__=='__main__':go()
