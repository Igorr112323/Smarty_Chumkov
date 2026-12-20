"""CPU development extraction using the pinned partially compressed FP16 graph."""
import os,time,argparse,json
from pathlib import Path
from spanver.floating38 import Engine,unpack
from spanver.fact38 import Source,ASSETS,checksum
from tools.extract38 import inputs,key,enable_runtime,HOME

EMBEDDING='b27122439556ca836eef0a134e3bc28de4654988c979e13657f2261c65c0a7cc'
ASSET={'embedding8.data':EMBEDDING,'tokenizer.json':ASSETS['tokenizer.json']}

def run(group,threads=4,kind='top',limit=224,tag='f',n=0):
    h=enable_runtime()
    start=time.time()
    root=Path(os.environ['SPANVER_NLI_HOME'])
    rows=inputs(group)
    version=dict(assets=ASSET,source=checksum('spanver/fact38.py'),engine=checksum('spanver/floating38.py'),
        kind=kind,max_tokens=limit,threads=threads,group=group,script=checksum(__file__))
    target=HOME/(group+'-'+kind+'-'+str(limit)+tag+'.ndjson')
    if not target.exists():
        with target.open('x',encoding='utf8',newline='\n')as f:print(json.dumps(version),file=f)
    lines=target.read_bytes().splitlines()
    assert json.loads(lines[0])==version
    saved=[json.loads(t)for t in lines[1:]]
    for i,(digest,out) in enumerate(saved):
        assert digest==key(rows[i]['model_output'],rows[i]['document_text'])
    if len(saved)==len(rows):return
    assert checksum(root/'embedding8.data')==EMBEDDING
    net=Engine(root,unpack(root/'embedding8.data'),threads)
    print('ready',group,len(rows),len(saved),'elapsed',round(time.time()-start,2),flush=True)
    with target.open('a',encoding='utf8',newline='\n')as f:
        for i,row in enumerate(rows):
            if i<len(saved):continue
            if n and i>=n:break
            a,d=row['model_output'],row['document_text']
            out=net.run(a,Source(d),kind,limit)
            print(json.dumps([key(a,d),out],allow_nan=False,separators=(',',':')),file=f,flush=True)
            if i%20==0 or i+1==len(rows):print(group,kind,i+1,len(rows),net.calls,round(time.time()-start,2),flush=True)
    print(target,checksum(target),flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('group')
    p.add_argument('--threads',default=4,type=int)
    p.add_argument('--kind',default='top',choices=['top','context','second'])
    p.add_argument('--limit',default=224,type=int)
    p.add_argument('--tag',default='f')
    p.add_argument('--n',default=0,type=int)
    run(**vars(p.parse_args()))
