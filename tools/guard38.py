"""Fetch pinned Apache-2.0 Horizon-Labs Hallucination Guard. CPU-only packaging.
The FP32 graph is retained. Only the embedding table and large weight
matrices are stored in reduced precision on disk, then expanded in memory.
"""
import argparse,hashlib,os,struct,json,zlib,time
from pathlib import Path
from urllib.request import urlopen
import numpy as np
from tools.native38 import initializers
from tools.polarity38 import CASES
from tools.extract38 import enable_runtime
from tools.scoreboard38 import export,sha,REPORT
from spanver.guard38 import expand,Guard,TOKENIZER
from spanver.fact38 import checksum
from spanver.levels38 import logits

RELEASES={
    'small':dict(rev='de598b4cc414e19b3572160b1aa02e874a5b6a82',size=563101474,
         digest='df0903129ded24c145ace2a8e2219b8796f8f150dc59f10098f5cdcadd402f60',
         notice='f776a22c523e165cd841f2315e43374bf202799d',config='746cdc812035bd0a6d5dbe86136be87eb1bea712'),
    'base':dict(rev='f2b5fe364a78f7d4f171c08a534e998f98dc966f',size=1230730152,
         digest='b9847954a62534c3699ee691050eedc6ef83c6465897bd17ea90ec8e9a6e4944',
         notice='f32690a25b6a27bbbd47da54b3e77937c88e96df',config='aabf44305bd818605901c7bbe4c91ad83bd5c3b3')}
REPO='Horizon-Labs/hallucination-guard-'

def download(model,name,key,maximum):
    base=f'https://huggingface.co/{REPO}{model}/resolve/{RELEASES[model]["rev"]}/'
    for _ in range(3):
        try:
            with urlopen(base+name+'?download=true&v='+str(int(time.time())),timeout=135)as src:
                value=src.read(maximum+1)
            if len(value)>maximum:raise ValueError('size')
            if len(key)==64:
                assert sha(value)==key
            else:
                assert hashlib.sha1(('blob '+str(len(value))+'\0').encode()+value).hexdigest()==key
            return value
        except Exception as e:print(type(e).__name__,getattr(e,'code',''),flush=True)
    raise ValueError('failed '+name)

def package(raw,file,width):
    large=[]
    for name,i,j in initializers(raw):
        if (j-i)>=2**18:large.append((i,j,name))
    print('weights',len(large),'largest',max((j-i,k)for i,j,k in large),flush=True)
    assert sum(j-i for i,j,k in large)>len(raw)*.95
    size=0
    with file.open('xb')as f:
        anchor=0
        for i,j,key in sorted(large):
            table=(j-i)>150000000
            count=(j-i)//4
            if table:assert count%width==0
            f.write(struct.pack('<III',i-anchor,count//width if table else count,width if table else 0))
            f.write(raw[anchor:i])
            anchor=j
            source=np.frombuffer(raw,dtype='<f4',count=count,offset=i)
            if not table:
                f.write(source.astype('<f2').tobytes())
                continue
            matrix=source.reshape(-1,width)
            for k in range(0,len(matrix),1024):
                x=matrix[k:k+1024]
                scale=np.maximum(abs(x).max(axis=1)/127.,1.e-12)
                q=np.clip(np.rint(x/scale[:,None]),-127,127).astype('i1')
                f.write(scale.astype('<f4').tobytes());f.write(q.tobytes())
        f.write(struct.pack('<III',len(raw)-anchor,0,0))
        f.write(raw[anchor:])
    print('storage',file.stat().st_size,checksum(file),flush=True)

def bench(model,net):
    matrix=np.zeros((2,2),dtype='i8')
    start=time.monotonic()
    records=[]
    for i,(premise,*cases)in enumerate(CASES):
        for j,claim in enumerate(cases):
            z=net.predict(premise,claim,512)
            p=logits(z)[1]
            y=int(j==0)
            matrix[y,int(p>=.5)]+=1
            records.append(dict(case=i,subcase=j,gold=y,prob=p))
    elapsed=time.monotonic()-start
    print('binary check',model,matrix.tolist(),round(elapsed,2),flush=True)
    return dict(n=36,order=['unsupported','supported'],matrix=matrix.tolist(),time=elapsed,
         correct=int(matrix.trace()),cases=records,abs_error=float(np.mean([abs(e['gold']-e['prob'])for e in records])))

def main():
    p=argparse.ArgumentParser()
    p.add_argument('model',choices=list(RELEASES))
    p.add_argument('--original',action='store_true')
    args=p.parse_args()
    h=enable_runtime()
    root=Path(os.environ['SPANVER_NLI_HOME'])
    model=args.model
    spec=RELEASES[model]
    name='guard-'+model
    for n,digest in [('LICENSE','d645695673349e3947e8e5ae42332d0ac3164cd7'),('NOTICE',spec['notice']),('config.json',spec['config'])]:
        path=root/(name+'-'+n)
        if not path.exists():path.write_bytes(download(model,n,digest,20000))
    cfg=json.loads((root/(name+'-config.json')).read_bytes())
    print(model,cfg['hidden_size'],cfg['id2label'],flush=True)
    assert cfg['id2label']=={'0':'UNSUPPORTED','1':'SUPPORTED'}
    toc=root/'guard.tok'
    if not toc.exists():toc.write_bytes(zlib.compress(download(model,'tokenizer.json',TOKENIZER,34363287),6))
    assert sha(zlib.decompress(toc.read_bytes()))==TOKENIZER
    path=root/(name+'.w')
    if args.original or not path.exists():
        raw=download(model,'onnx/model.onnx',spec['digest'],spec['size'])
        print('verified',len(raw),flush=True)
        if not args.original:
            package(raw,path,cfg['hidden_size'])
            del raw
    if not args.original:raw=expand(path)
    assert len(raw)==spec['size']
    digest=sha(raw)
    print('expanded',digest,flush=True)
    net=Guard(root,raw,3)
    del raw
    print(net.keys,net.tok.encode('Источник.','Утверждение.').tokens,flush=True)
    data=bench(model,net)
    export(REPORT/(name+('-original' if args.original else '')+'.json'),dict(
        repository=REPO+model,license='Apache-2.0',source=spec,script=checksum(__file__),
        assets={p.name:checksum(p)for p in ([toc]if args.original else [toc,path])},
        graph=digest,diagnostic=data))

if __name__=='__main__':main()
