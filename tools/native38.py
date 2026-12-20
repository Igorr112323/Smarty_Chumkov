"""Build only a small ONNX CPU graph layout file. Do not store a second vocabulary."""
import io,struct,zlib,hashlib,time,os
from urllib.request import urlopen
from pathlib import Path
import numpy as np
from tools.asset38 import fields,REPO,REV
from spanver.native38 import SIZE,EMBEDDING,Native,native
from spanver.floating38 import unpack
from spanver.fact38 import checksum
from tools.polarity38 import evaluate
from tools.extract38 import enable_runtime

SHA="425210a8a917c6a5e7c5b6b33d0f942d5137a634755e0f916d822ba894163794"

def fetch32():
    url=f'https://huggingface.co/{REPO}/resolve/{REV}/onnx/model.onnx?download=true'
    for _ in range(2):
        try:
            with urlopen(url+'&v='+str(int(time.time())),timeout=135)as src:
                raw=src.read(SIZE+1)
            assert len(raw)==SIZE and hashlib.sha256(raw).hexdigest()==SHA
            return raw
        except Exception as e:print(type(e).__name__,getattr(e,'code',''),flush=True)
    raise ValueError("failed graph download")

def initializers(raw):
    for t,i,j in fields(raw,0,len(raw)):
        if t!=7:continue
        for node,lo,hi in fields(raw,i,j):
            if node!=5:continue
            d=list(fields(raw,lo,hi))
            name=next(raw[k:l] for a,k,l in d if a==8)
            for a,k,l in d:
                if a==9:
                    yield name,k,l

def create32(src,target,path):
    out=io.BytesIO()
    last=0
    index={name:(start,end)for name,start,end in initializers(src)}
    used=0
    for name,i,j in initializers(target):
        if j-i<262144:continue
        if name not in index:
            print('unmapped parameter',name,j-i,flush=True)
            continue
        a,b=index[name]
        assert j-i==2*(b-a)
        # Match weights by key, shape, order and multiple numerical probes.
        f16=np.frombuffer(src,dtype='<f2',count=(b-a)//2,offset=a)
        f32=np.frombuffer(target,dtype='<f4',count=(j-i)//4,offset=i)
        delta=np.abs(f16[::2047].astype('f4')-f32[::2047])
        if delta.max()>.019:raise ValueError('tensor mismatch')
        out.write(struct.pack('<III',i-last,a,b-a))
        out.write(target[last:i])
        last=j
        used+=1
    out.write(struct.pack('<III',len(target)-last,0,0))
    out.write(target[last:])
    if out.tell()>20000000:raise ValueError('too many unmapped tensors')
    path.write_bytes(zlib.compress(out.getvalue(),9))
    print('layout',used,path.stat().st_size,checksum(path),flush=True)

def main():
    handle=enable_runtime()
    root=Path(os.environ['SPANVER_NLI_HOME'])
    layout=root/'native.layout'
    p=root/'embedding8.data'
    assert checksum(p)==EMBEDDING
    if not layout.exists():
        full=fetch32()
        print('native verified',len(full),flush=True)
        create32(unpack(p),full,layout)
        del full
    rebuilt=native(p,layout)
    print('expanded',len(rebuilt),hashlib.sha256(rebuilt).hexdigest(),flush=True)
    engine=Native(root,rebuilt,3)
    del rebuilt
    evaluate(engine,'native')
    for r in [1,3,7,1,3,7]:
        from tools.polarity38 import CASES
        premise,_,_,hyp=CASES[4]
        t=time.monotonic()
        score=engine.predict((premise+' ')*r,hyp,224)
        print('latency',r,round(time.monotonic()-t,3),score,flush=True)

if __name__=='__main__':main()
