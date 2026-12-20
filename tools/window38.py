"""Alternative evidence windows for development only, with contextual links.
Re-use logits only if both actual NLI input strings coincide exactly.
"""
import argparse,json,time
from tools.vectors38 import FILES,NATIVE,engine
from tools.extract38 import HOME,enable_runtime,inputs,key
from tools.encode38 import read_view,encode,destination
from spanver.fact38 import Source,checksum
from spanver.context38 import retrieve

def process(net,group,threads,budget):
    rows=inputs(group)
    old=read_view(rows,group,'top-224n')
    tag='context-224n'+str(budget)
    output=HOME/(group+'-'+tag+'.ndjson')
    version=dict(source=checksum('spanver/fact38.py'),script=checksum(__file__),engine=checksum('spanver/native38.py'),
        context=checksum('spanver/context38.py'),cache=checksum(HOME/(group+'-top-224n.ndjson')),
        native=NATIVE,weights=FILES,group=group,max_tokens=224,budget=budget,threads=threads)
    if not output.exists():
        with output.open('x',encoding='utf8',newline='\n')as f:print(json.dumps(version,sort_keys=True),file=f)
    lines=output.read_bytes().splitlines()
    assert json.loads(lines[0])==version
    start=time.monotonic()
    reuse=0
    first=net.calls
    with output.open('a',encoding='utf8',newline='\n')as f:
        for i,row in enumerate(rows):
            d=row['document_text']
            a=row['model_output']
            ident=key(a,d)
            if i+1<len(lines):
                assert json.loads(lines[i+1])[0]==ident
                continue
            src=Source(d)
            block=[]
            for (x,y,p,h),(l,r,*logits) in zip(src.tasks(a,'top'),old[i],strict=True):
                assert x==l and y==r
                alt=retrieve(src,h,budget)
                if alt==p:reuse+=1
                else:logits=net.predict(alt,h,224)
                block.append([l,r,*logits])
            print(json.dumps([ident,block],allow_nan=False,separators=(',',':')),file=f,flush=True)
            if i%40==0 or i==len(rows)-1:print(group,i+1,len(rows),net.calls-first,reuse,round(time.monotonic()-start,1),flush=True)
    print(output,checksum(output),flush=True)
    if not destination(group,['top-224n',tag]).exists():encode(group,['top-224n',tag])


def main():
    p=argparse.ArgumentParser()
    p.add_argument('groups',nargs='+')
    p.add_argument('--threads',type=int,default=3)
    p.add_argument('--budget',type=int,default=420)
    a=p.parse_args()
    handle=enable_runtime()
    net=engine(a.threads)
    for name in a.groups:process(net,name,a.threads,a.budget)
if __name__=='__main__':main()
