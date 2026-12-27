"""Open development stress on new package families. No official timing fixtures."""
from ship63 import *
from fasteng63 import run
def main(directory,items):
    f=RUN/'engineering'/directory
    f.mkdir(parents=True,exist_ok=False)
    cases=[(1017,1025,'same',5),(1017,1025,'changes',5),(4703,49317,'changes',2),
           (49231,49231,'changes',2),(216017,216017,'changes',1)]
    lock(f/'start.json',dict(utc=now(),test_conditions='concurrent open training and parity, not acceptance',
        plan=plan('speed'),probe=sha(CODE/'engworker63.py'),launcher=sha(Path(__file__)),cases=cases,items=items))
    for s in items.split(','):
        stage,_,number=s.partition('-')
        prefix=RUN/('ship-later' if stage=='N' else 'ship' if stage in FIRSTBATCH else 'ship-deep' if stage=='S' else 'ship-final')
        idx=book(stage)['chosen']['S'] if not number else int(number)
        index=read(prefix/stage/'index.json')
        item=next(r for r in index['items'] if r['index']==idx)
        payload=getpath(stage,idx,prefix).read_bytes()
        assert rawhash(payload)==item['sha256']
        path=f/item['name']
        extract(payload,path)
        print('asset',item['name'],item['bytes'],flush=True)
        times=run(path,item,cases)
        lock(f/(item['name']+'.json'),dict(utc=now(),metadata=item,results=times))
if __name__=='__main__':main(*sys.argv[1:])
