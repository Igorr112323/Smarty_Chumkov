"""Descriptive audit only. Predictions are read back and both baselines are checked."""
from pathlib import Path
import gzip,json,csv
from collections import Counter
from spanver.swap_policy import table,endpoint,active,overlap
from tools.cause_verify import count
OUT=Path('out')
def read(path):
    return json.loads(path.read_text('utf8'))
def load(tag):
    with gzip.open(OUT/f'swap-{tag}.gz','rt',encoding='utf8') as f:
        return json.load(f)
def rows():
    def part(k):
        return [json.loads(line) for line in (OUT/f'data/{k}.jsonl').read_text('utf8').splitlines()]
    gold=[r for r in part('train') if r['source_dataset'] in ('gold_v3','mfava_train_v3')]
    assert len(gold)==551
    return gold+part('val')
def export(name,header,values):
    with (OUT/('21-'+name+'.csv')).open('w',encoding='utf8',newline='') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(header.split())
        w.writerows(values)
def save(name,x):
    (OUT/('21-'+name+'.json')).write_text(json.dumps(x,indent=1,allow_nan=False)+'\n','utf8')
def metrics(tag):
    for k,i,z,p,u,v,t,f,a in load(tag):
        cells=table(z,p,u,v,t)
        assert endpoint(z,cells,0)==list(map(tuple,f))
        assert endpoint(z,cells,1)==list(map(tuple,a))
        yield k,i,z,cells,t,f,a
def main():
    data=rows()
    fp=[];fn=[]
    info=Counter()
    for k,i,z,c,t,f,a in metrics('t'):
        r=data[i]
        targets=[(s['start'],s['end']) for s in r['spans']]
        raw,ok=count(r,f)
        _,two=count(r,a)
        best=active(c)
        gap=best['margin'] if best else None
        if raw[1]:
            assert len(f)==1
            l,h=f[0]
            b,ref=max(((overlap((l,h),g),j) for j,g in enumerate(targets)),default=(0.,None))
            left=right=None
            if ref is None:
                mode='clean'
            else:
                ll,hh=targets[ref]
                left=ll-l;right=hh-h
                mode=('disjoint' if not b else 'wide' if ll>=l and hh<=h else
                      'short' if ll<=l and hh>=h else 'shift')
            info[mode]+=1
            if b>0:
                info['iou_bin_'+str(int(10*b))]+=1
                info['whole_FP']+=int(l==0 and h==len(r['model_output'])-1)
            fp.append([k,i,l,h,mode,b,ref,left,right,t,gap,int(bool(two))])
        for j,target in enumerate(targets):
            if j in ok:
                continue
            ranked=sorted(c,key=lambda x:x['rank0'],reverse=True)
            pairs=[(n,q) for n,q in enumerate(ranked,1) if overlap(q['lr'],target)>=.5]
            if pairs:
                n,q=pairs[0]
                right=q['margin']
                loc=q['lr']
            else:
                right=n=None;loc=(None,None)
            if z['direct'] is not None or best is None:
                mode='direct'
            elif f:
                mode='already_hit_other' if ok else 'wrong_piece'
            elif n==1:
                mode='only_cut'
            else:
                mode='cut_and_rank'
            info['FN_'+mode]+=1
            if n==1 and mode=='only_cut':
                for cap in (.01,.02,.05,.1):
                    info['within_'+str(cap)]+=int(gap>=-cap)
            fn.append([k,i,j,*target,mode,n,*loc,t,right,gap,int(j in two)])
    assert len(fp)==111 and len(fn)==139
    export('fp','fold i start end cause max_iou gold_j left_delta right_delta threshold margin a_correct',fp)
    export('fn','fold i j gold_l gold_h cause first_rank candidate_l candidate_h threshold correct_margin chosen_margin a_correct',fn)
    save('audit',info)
    print(dict(info))
if __name__=='__main__':
    main()
