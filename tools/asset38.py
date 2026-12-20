"""Pin the public neural model and keep the encoder in floating point.
For disk-constrained CPU deployments only the lookup table is stored as
signed 8-bit rows. Restore the standard ONNX file format in memory. The
transformer graph and attention/projection weights are left unchanged.
"""
import hashlib,os,struct,urllib.request,time
from pathlib import Path
import numpy as np
from spanver.fact38 import checksum
REPO='Xenova/mDeBERTa-v3-base-xnli-multilingual-nli-2mil7'
REV='0864ced79bf1ef851bfaf9dd9de0aa54d735d9d0'
SOURCE='a8aa1307f5119d313f4bfe1677db8d99c7eb7cad0a0cb4ef0a2725a74d7d1956'
BYTES=558802560
WIDTH=768

def fetch():
    url=f'https://huggingface.co/{REPO}/resolve/{REV}/onnx/model_fp16.onnx?download=true'
    for _ in range(3):
        try:
            with urllib.request.urlopen(url+'&v='+str(int(time.time())),timeout=100)as resp:
                raw=resp.read(BYTES+1)
            if len(raw)!=BYTES or hashlib.sha256(raw).hexdigest()!=SOURCE:
                raise ValueError('asset checksum')
            return raw
        except Exception as e:
            print(type(e).__name__,getattr(e,'code',''),flush=True)
    raise ValueError('unable to fetch asset')

def var(buf,i):
    out=0
    for shift in range(0,70,7):
        val=buf[i];i+=1
        out+=(val&127)<<shift
        if val<128:return out,i
    raise ValueError('bad integer')

def fields(s,l,r):
    while l<r:
        tag,l=var(s,l)
        field,wire=divmod(tag,8)
        if wire==0:_,l=var(s,l)
        elif wire==1:l+=8
        elif wire==5:l+=4
        elif wire==2:
            size,l=var(s,l)
            assert l+size<=r
            yield field,l,l+size
            l+=size
        else:raise ValueError('wire type')
    assert l==r

def lookup(raw):
    for f,l,r in fields(raw,0,len(raw)):
        if f!=7:continue
        for node,left,right in fields(raw,l,r):
            if node!=5 or right-left<300000000:continue
            desc=list(fields(raw,left,right))
            key=next(raw[i:j] for k,i,j in desc if k==8)
            if b'word_embeddings' not in key:continue
            a,b=next((i,j)for k,i,j in desc if k==9)
            assert 248000<(b-a)/(WIDTH*2)<255000
            return a,b
    raise ValueError('embedding unavailable')

def pack(raw,path):
    a,b=lookup(raw)
    source=np.frombuffer(raw,dtype='<f2',count=(b-a)//2,offset=a).reshape(-1,WIDTH)
    with path.open('xb')as f:
        f.write(struct.pack('<QQ',a,b))
        f.write(raw[:a])
        f.write(raw[b:])
        for start in range(0,len(source),2048):
            x=source[start:start+2048].astype('f4')
            sc=np.maximum(np.max(np.abs(x),axis=1)/127.,1.e-12)
            q=np.clip(np.rint(x/sc[:,None]),-127,127).astype('i1')
            f.write(sc.astype('<f4').tobytes())
            f.write(q.tobytes())
    print('packed',path.stat().st_size,checksum(path),flush=True)

def main():
    from tools.probe38 import diagnose
    raw=fetch()
    print('network file verified',len(raw),flush=True)
    p=Path(os.environ['SPANVER_NLI_HOME'])/'embedding8.data'
    if not p.exists():pack(raw,p)
    diagnose(raw,'float16')
    from spanver.floating38 import unpack
    diagnose(unpack(p),'embed8')

if __name__=='__main__':main()
