"""Counter and export step after all four held-fixed synthetic inferences. No predictor, no registry."""
from paircalc63 import *
from copy import deepcopy
from collect63 import w,k,ev,copy,put,forbidden
from common63 import evaluate,total25,ROOT,lock,now
from tools import rule53
def get(base):
    data={}
    for app in APPS:
        data[app]=[]
        for i,g in enumerate(gen.GROUPS):
            files=[base/app/'fields'/('%04d.z'%j) for j in range(i*192,i*192+192)]
            group=read(base/app/(g+'.json'))
            assert digest([filehash(p) for p in files])==group['ordered']
            records=[json.loads(zlib.decompress(p.read_bytes())) for p in files]
            assert digest(records)==group['fields']
            data[app].extend(records)
    return data
def score():
    path=w.parent/'contrasts63-01'
    dest=w/'publication/contrasts'
    meta,f=readbatch(dest,path)
    rows=gen.cases()
    assert meta['sample']==gen.audit(rows)
    for key in ('tools/rule53.py','spanver/evaluate.py','spanver/protocol_candidates.py','tools/rule39.py'):
        assert filehash(ROOT/key)==meta['approved'][key]
    assert filehash(path/'complete.json')=='818d3ce49ac2976c8d5050c0e27624398ee2bbfda844dc7eb742865086b103b8'
    body=get(path)
    body['rule53']=[rule53.transform(deepcopy(item['spans']),r['model_output'],r['document_text'])
                  for item,r in zip(body['base'],rows,strict=True)]
    outputs=input_records(rows,path,body)
    receipt,views=compute(rows,body,outputs,evaluate)
    artificial=path/'artificial.z'
    data=raw(body)
    assert not any(name in data for name in forbidden)
    if artificial.exists():assert zlib.decompress(artificial.read_bytes())==data
    else:
        with artificial.open('xb') as f:f.write(zlib.compress(data,9))
    lock(path/'score.json',dict(utc=now(),reg=REG,complete=filehash(path/'complete.json'),
        scripts={name:filehash(w/'code'/name) for name in ('pairscore63.py','paircalc63.py')},
        audit=receipt,artificial=filehash(artificial)))
    print('Recounted',receipt,filehash(path/'score.json'),flush=True)
    for row in views['contrast-pairs.csv']:
        if row['kind']==row['form']=='all':print(row,flush=True)
def install():
    path=w.parent/'contrasts63-01'
    target=ev/'contrasts'
    for name in ('registration.json','plan.md'):copy(w/'publication/contrasts'/name,target/name)
    for name in ['complete.json','start.json','score.json','artificial.z',*[f'{app}/{item}.json'
                   for app in APPS for item in ('begin','complete',*gen.GROUPS)]]:
        p=path/name
        if p.suffix=='.json':assert not any(term in p.read_bytes() for term in forbidden)
        copy(p,target/name)
    stats=prove(ev,w,k)
    for fn,t in stats.items():put(k/'tables'/fn,csvbytes(t))
    copy(w/'code/paircalc63.py',k/'tools/paircalc63.py')
    print('Synthetic scores verified',filehash(target/'score.json'))
if __name__=='__main__':
    assert sys.argv[1:] in (['score'],['install']) and __debug__
    if sys.argv[1]=='score':score()
    else:install()
