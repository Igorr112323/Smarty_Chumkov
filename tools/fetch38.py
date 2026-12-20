"""Optional, online dependency preparation. Not imported by offline verification.
No benchmark data are accepted or downloaded. Only the named public training
shards and public model artifacts are requested. Verify every payload.
"""
import argparse,os,time
from pathlib import Path
import urllib.request,hashlib
from tools.corpus38 import DATASET,SHARDS,REVISION
from spanver.fact38 import ASSETS,MODEL_ID,REVISION as NLI,checksum

def fetch(url,target,expected):
    target.parent.mkdir(parents=True,exist_ok=True)
    if target.exists():
        if checksum(target)!=expected:raise ValueError('existing file checksum')
        return
    for i in range(3):
        try:
            with urllib.request.urlopen(url+'?download=true&v='+str(int(time.time())),timeout=120)as r:
                value=r.read(400_000_001)
            if len(value)>400000000 or hashlib.sha256(value).hexdigest()!=expected:
                raise ValueError('asset verification failed')
            with target.open('xb')as f:f.write(value)
            print(target.name,len(value),expected,flush=True)
            return
        except Exception as e:
            if target.exists():raise
            print(type(e).__name__,getattr(e,'code',''),flush=True)
    raise ValueError('public asset unavailable: '+target.name)

def main():
    p=argparse.ArgumentParser()
    p.add_argument('stage',choices=['sources','vocabulary','int8'])
    opt=p.parse_args()
    if opt.stage=='sources':
        for key,digest in SHARDS.items():
            fetch(DATASET+'/resolve/'+REVISION+'/'+key+'/train-00000-of-00001.parquet',
                  Path(os.environ['SPANVER_BENCH_HOME'])/(key+'.parquet'),digest)
    else:
        for key,digest in ASSETS.items():
            if opt.stage=='vocabulary' and key!='tokenizer.json':continue
            name=('onnx/' if key.endswith('.onnx')else '')+key
            fetch('https://huggingface.co/'+MODEL_ID+'/resolve/'+NLI+'/'+name,
                  Path(os.environ['SPANVER_NLI_HOME'])/key,digest)

if __name__=='__main__':main()
