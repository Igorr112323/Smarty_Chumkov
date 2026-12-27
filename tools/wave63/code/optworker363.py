"""Non-discriminator technical test. Access only the designated dependency directory."""
import sys,os,hashlib,json,time,math
from pathlib import Path
root=Path(sys.argv[1]).resolve()
layers=Path(sys.argv[2]).resolve()
weights=Path(sys.argv[3]).resolve()
assert sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode
assert sys.version.split()[0]=='3.12.14'
sys.path[:0]=[str(root),str(layers)]
def offline(k,args):
    if k in ('socket.connect','socket.getaddrinfo','socket.sendto'):raise RuntimeError('offline test')
sys.addaudithook(offline)
from spanver import product,model_features
assert root in Path(product.__file__).resolve().parents
sha=model_features.weights_sha(weights)
assert sha=='0c9bc782f0395f436c3de02adf16e91db3d2ae4240831b1bcf59af3f62862cf0'
cases=[('Сверку запланировали на ноябрь.','Сверку запланировали на октябрь.'),
       ('Схема утверждена.','Новый порядок принят. Схема утверждена.')]
times=[];pred=[]
for a,d in cases:
    t=time.perf_counter()
    v=product.verify(a,d,backend='model',weights=str(weights))
    times.append(time.perf_counter()-t)
    assert v['meta']['backend']=='ensemble' and v['meta']['weights_key']==sha[:16] and 0<=v['answer_risk']<=1 and 0<=v['ai_share']<=1
    assert all(0<=s['start']<=s['end']<len(a) and 0<=s['risk']<=1 and 0<=s['confidence']<=1 for s in v['spans'])
    pred.append([v['spans'],v['answer_risk'],v['ai_share']])
versions={}
for key in ['torch','tokenizers','transformers','numpy']:
    module=sys.modules[key]
    assert layers in Path(module.__file__).resolve().parents
    versions[key]=module.__version__
assert versions==dict(torch='2.7.1+cpu',transformers='4.53.3',tokenizers='0.21.4',numpy='2.5.5')
print(json.dumps(dict(inputs=len(cases),backend=v["meta"]["backend"],weights=sha,versions=versions,seconds=times,offline=True,
     predictions_hash=hashlib.sha256(json.dumps(pred,sort_keys=True,allow_nan=False).encode()).hexdigest())))
