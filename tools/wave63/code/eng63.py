from compiler63 import *
import subprocess
def run(folder,meta,cases):
    outcomes=[]
    for case in cases:
        cmd=[os.environ['PY10'],'-I','-S','-B','-X','utf8',str(CODE/'engworker63.py'),*map(str,case)]
        p=subprocess.run(cmd,cwd=folder,env=env_clean(),capture_output=True,timeout=260)
        if p.returncode:raise RuntimeError(p.stderr.decode('utf8',errors='replace')[-1300:])
        result=json.loads(p.stdout)
        assert result['name']==meta['name']
        print(result['name'],result['n'],result['q'],result['path'],round(1000*result['cold'],3),
              [round(t*1000,2) for t in result['warm']],flush=True)
        outcomes.append(result)
    return outcomes
def main(prefix,lst):
    out=RUN/'engineering'/prefix
    out.mkdir(parents=True,exist_ok=False)
    for st in lst.split(','):
        raw,meta=product(spec(st,book(st)['chosen']['S']))
        folder=out/st
        print(st,len(raw),meta['model_bytes'],meta['omitted_legacy'],meta['sha256'][:12],flush=True)
        extract(raw,folder)
        cases=[(1021,1021,'same',4),(1021,1037,'changes',5),(4321,23567,'changes',2)]
        receipts=run(folder,meta,cases)
        lock(out/(st+'.json'),dict(utc=now(),metadata=meta,results=receipts))
if __name__=='__main__':main(*sys.argv[1:])
