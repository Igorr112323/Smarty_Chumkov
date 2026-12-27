from bundle63 import *
from fasteng63 import run
from bytecheck63 import candidate
def main():
    out=RUN/'engineering'/'dev03'
    out.mkdir(parents=True,exist_ok=False)
    for stage in 'GCLJ':
        raw,meta=product(spec(stage,book(stage)['chosen']['S']))
        with zipfile.ZipFile(io.BytesIO(raw)) as z:code={n:z.read(n) for n in z.namelist()}
        extra=candidate(code)
        assert extra==candidate(code)
        code.update(extra)
        code.pop('SHA256SUMS.txt')
        code['SHA256SUMS.txt']=manifest(code)
        data=zipped(code)
        folder=out/stage
        extract(data,folder)
        print('code',stage,len(data),len(raw),len(extra),flush=True)
        samples=run(folder,meta,[(993,993,'same',4),(997,1001,'changes',4),(1452,2048,'changes',2)])
        lock(out/(stage+'.json'),dict(utc=now(),metadata=meta,bytes=len(data),bytecode_sizes={k:len(v) for k,v in extra.items()},results=samples))
if __name__=='__main__':main()
