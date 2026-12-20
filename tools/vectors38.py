"""Reproducible development evidence extraction, native CPU provider."""
import os,time,json,argparse
from pathlib import Path
from tools.extract38 import enable_runtime,inputs,key,HOME
from tools.encode38 import encode,destination
from spanver.native38 import EMBEDDING,native,Native
from spanver.fact38 import ASSETS,checksum,Source
from tools.scoreboard38 import sha

LAYOUT='b8376d36db323e40755ba5e721edd11ec49fcf20593a508a274133cacce358cb'
NATIVE='95743d9dedaa6e26190b7c2ca67b7edc2fbfe07618e83b4d1788b03fe478d1cc'
FILES={'native.layout':LAYOUT,'embedding8.data':EMBEDDING,'tokenizer.json':ASSETS['tokenizer.json']}

def engine(threads):
    home=Path(os.environ['SPANVER_NLI_HOME'])
    assert all(checksum(home/k)==v for k,v in FILES.items())
    graph=native(home/'embedding8.data',home/'native.layout')
    assert sha(graph)==NATIVE
    return Native(home,graph,threads)


def process(net,group,kind,limit,threads):
    begin=time.monotonic()
    tag=kind+'-'+str(limit)+'n'
    rows=inputs(group)
    path=HOME/(group+'-'+tag+'.ndjson')
    config=dict(source=checksum('spanver/fact38.py'),script=checksum(__file__),engine=checksum('spanver/native38.py'),
      weights=FILES,native=NATIVE,group=group,kind=kind,max_tokens=limit,threads=threads)
    if not path.exists():
        with path.open('x',encoding='utf-8',newline='\n')as f:print(json.dumps(config,sort_keys=True),file=f)
    lines=path.read_bytes().splitlines()
    assert json.loads(lines[0])==config
    old=net.calls
    with path.open('a',encoding='utf-8',newline='\n')as f:
        for i,r in enumerate(rows):
            a,d=r['model_output'],r['document_text']
            digest=key(a,d)
            if i+1<len(lines):
                assert json.loads(lines[i+1])[0]==digest
                continue
            result=net.run(a,Source(d),kind,limit)
            print(json.dumps([digest,result],separators=(',',':'),allow_nan=False),file=f,flush=True)
            if i%30==0 or i+1==len(rows):print(group,kind,i+1,len(rows),net.calls-old,round(time.monotonic()-begin,1),flush=True)
    print(path,checksum(path),flush=True)
    if not destination(group,[tag]).exists():encode(group,[tag])


def main():
    p=argparse.ArgumentParser()
    p.add_argument('groups',nargs='+')
    p.add_argument('--kind',choices=['top','context','second'],default='top')
    p.add_argument('--limit',type=int,default=224)
    p.add_argument('--threads',type=int,default=3)
    args=p.parse_args()
    h=enable_runtime()
    at=time.monotonic()
    assert 80<=args.limit<=512
    net=engine(args.threads)
    print('loaded',round(time.monotonic()-at,2),flush=True)
    for g in args.groups:process(net,g,args.kind,args.limit,args.threads)

if __name__=='__main__':main()
