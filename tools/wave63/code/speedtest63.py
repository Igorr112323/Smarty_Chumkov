from weave63 import *
from fasteng63 import run
def make_dev(stage,fast=True):
    obj=spec(stage,book(stage)['chosen']['S'])
    raw,meta=product(obj)
    src,pycs=compiled(stage,fast)
    assert genpyc(src)==pycs
    assert assembly(stage,fast)==src
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        code={n:z.read(n) for n in z.namelist() if not n.endswith('63.py') or n.endswith('release63.py')}
    code.update(src)
    code.update(pycs)
    res=signed(code)
    meta.update(dev_bytes=len(res),dev_sha=rawhash(res))
    return res,meta
def main(outfolder,stages):
    out=RUN/'engineering'/outfolder
    out.mkdir(parents=True,exist_ok=False)
    for stage in stages.split(','):
        for fast in ([True,False] if stage=='G' else [True]):
            raw,meta=make_dev(stage,fast)
            token=stage+('-pre' if fast else '-source')
            folder=out/token
            extract(raw,folder)
            print('code',token,len(raw),meta['bytes'],flush=True)
            cases=[(1001,1001,'same',5),(1001,1007,'changes',5),(4873,13202,'changes',2)]
            sample=run(folder,meta,cases)
            lock(out/(token+'.json'),dict(utc=now(),metadata=meta,results=sample))
if __name__=='__main__':main(*sys.argv[1:])
