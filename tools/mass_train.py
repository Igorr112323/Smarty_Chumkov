"""Refit the three bag members, keeping the specialist D1 and extent prior fixed."""
import json,hashlib,argparse,time,gzip
from pathlib import Path
from tools.claim_bag import train,train_pool
from tools.window_data import data
from tools.claim_fit import folds
from tools.mass_source import BASE

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--wait',action='store_true')
    p.add_argument('--release',action='store_true')
    args=p.parse_args()
    rows=data()
    out=BASE/'mass-train.jsonl'
    indexes=list(folds(rows))
    cache={}
    ids=list(range(551))+list(range(701,len(rows)))
    for i in range(0,len(ids),100):
        train_pool(rows,ids[i:i+100],cache)
        print('training vectors',len(cache),flush=True)
    if args.wait:
        while not (BASE/'mass-approved.json').exists():
            time.sleep(3)
    manifest=json.loads((BASE/'mass-approved.json').read_text('utf8'))
    sha=hashlib.sha256(out.read_bytes()).hexdigest()
    assert manifest['sha256']==sha
    extra=[json.loads(s) for s in out.read_text('utf8').splitlines()]
    assert len(extra)==manifest['pairs'] and all(r['split']=='train' for r in extra)
    new=list(range(len(rows),len(rows)+len(extra)))
    rows+=extra
    for i in range(0,len(new),100):
        train_pool(rows,new[i:i+100],cache)
        print('new vectors',len(cache)-len(ids),flush=True)
    config=json.loads(Path('spanver/ranker_weights.json').read_text('utf8'))
    if args.release:
        indexes=[('all',ids,[],[],[])]
    for k,a,c,t,aux in indexes:
        used=a+aux+new
        assert not set(used)&set(t+c+list(range(551,701)))
        states=train(rows,used,cache,config)
        payload=dict(states=states,training=[rows[i]['pair_id'] for i in used],sha256=sha)
        buf=json.dumps(payload,separators=(',',':')).encode()
        (BASE/f'mass-bag-{k}.json.gz').write_bytes(gzip.compress(buf,compresslevel=5,mtime=0))
        print('saved bag',k,len(a),len(aux),len(new),flush=True)
if __name__=='__main__':
    main()
