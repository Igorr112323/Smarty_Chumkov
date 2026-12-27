from static63 import *
from fasteng63 import run
def main(outfolder,stages):
    out=RUN/'engineering'/outfolder
    out.mkdir(parents=True,exist_ok=False)
    for stage in stages.split(','):
        for fast in [True]:
            raw,meta=pack_dev(stage,fast)
            token=stage+('-pre' if fast else '-source')
            folder=out/token
            extract(raw,folder)
            print('code',token,len(raw),meta['bytes'],flush=True)
            cases=[(1009,1009,'same',5),(1011,1019,'changes',5),(4873,13202,'changes',2)]
            sample=run(folder,meta,cases)
            lock(out/(token+'.json'),dict(utc=now(),metadata=meta,results=sample))
if __name__=='__main__':main(*sys.argv[1:])
