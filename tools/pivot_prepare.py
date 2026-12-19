"""Freeze the input-only views. Error membership is written separately, for reporting only."""
from tools.swap_eval import Meter,rows,lockfile,OUT,read
from tools.swap_curve import bags_for
from tools.claim_fit import folds
from tools.window_data import data
from spanver.pivot_base import describe
import gzip,json,csv
from collections import Counter
def dump(path,r):
    path.write_text(json.dumps(r,ensure_ascii=False,indent=1)+'\n','utf8')
def store(tag,r):
    with gzip.open(OUT/('pivot-'+tag+'.gz'),'wt',encoding='utf8',compresslevel=2) as f:
        json.dump(r,f,ensure_ascii=False,allow_nan=False,separators=(',',':'))
def cache(tag):
    with gzip.open(OUT/('pivot-'+tag+'.gz'),'rt',encoding='utf8') as f:
        return json.load(f)
def main():
    ds=rows()
    groups=list(folds(data()))
    dump(OUT/'22-split.json',[dict(k=k,train=a,c=c,t=t,extra=len(x)) for k,a,c,t,x in groups])
    meter=Meter(ds)
    nli=[json.loads(l) for l in (OUT/'prec-nli.jsonl').read_text('utf8').splitlines()]
    budget={n:r['cfg'] for n,r in read(lockfile('budget'))['validation'].items()}
    cover=read(lockfile('cover'))['validation']['unanimous']['cfg']
    for tag in ('v','c','t'):
        bags=bags_for(meter,tag)
        out=[]
        for k,i,z,c,_,f,a,o in bags:
            s=ds[i]
            assert s['pair_id']==nli[i][0] and len(c)==len(nli[i][1])
            if tag!='v':
                assert i in groups[k][2 if tag=='c' else 3]
            b=describe(s['model_output'],s['document_text'],c,z,f,o,nli[i][1],budget,cover,k)
            out.append((k,i,b))
        store(tag,out)
        m,h=meter.measure(bags,[b['base'] for k,i,b in out],True)
        if tag=='v':
            assert m['raw']==read(lockfile('cover'))['validation']['unanimous']['raw']
        print(tag,len(out),m['raw'],flush=True)
    assert m['raw']==read(OUT/'21-cover-final.json')['results']['unanimous']['raw']
    before=read(OUT/'21-cover-coords.json')['unanimous']
    fp={int(r['i']):r for r in csv.DictReader((OUT/'21-fp.csv').open(encoding='utf8')) if r['cause']=='wide'}
    fn={(int(r['i']),int(r['j'])) for r in csv.DictReader((OUT/'21-fn.csv').open(encoding='utf8')) if r['cause']=='only_cut'}
    stats=Counter()
    for k,i,b in cache('t'):
        p=b['base']
        assert p==before[i]
        if i in fp:
            ok=(k,i,int(fp[i]['gold_j'])) in h
            stats['wide_fixed' if ok else 'wide_missed']+=1
            if not ok:
                stats['wide_still_full' if p==[[0,len(ds[i]['model_output'])-1]] else 'wide_cropped' if p else 'wide_silent']+=1
        for j in range(len(ds[i]['spans'])):
            if (i,j) in fn:
                stats['top_fixed' if (k,i,j) in h else 'top_wrong' if p else 'top_silent']+=1
        if p==[[0,len(ds[i]['model_output'])-1]]:
            stats['full_now']+=1
            stats['full_fp_now']+=int(not any(key[:2]==(k,i) for key in h))
    stats['top_total']=len(fn)
    stats['wide_total']=len(fp)
    dump(OUT/'22-start.json',stats)
    print(dict(stats))
if __name__=='__main__':
    main()
