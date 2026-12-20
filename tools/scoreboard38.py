"""Protocol 1.0.0. Fast count path only for development grid search.
Published experiment totals are checked against spanver.evaluate.metrics.
"""
from bisect import bisect_left,bisect_right
from collections import Counter
from functools import lru_cache
from pathlib import Path
import hashlib,json
import numpy as np
from spanver import evaluate as ev
from spanver.protocol_candidates import candidate_spans
from tools.replay34 import development
from tools.data_quality import document_keys


LEVELS=('span','token','answer','candidate')
NATIVE=('span_level','token_level','pair_existence','fragment_candidate_level')
ROOT=Path('out/transfer38')
REPORT=Path('docs/reports/release38')


def sha(b):
    return hashlib.sha256(b).hexdigest()


def export(path,obj):
    path.parent.mkdir(exist_ok=True,parents=True)
    b=(json.dumps(obj,allow_nan=False,ensure_ascii=False,sort_keys=True,indent=1)+'\n').encode()
    path.write_bytes(b)
    return sha(b)


def data():
    r,v,f=development()
    # Re-use the historic, annotation-blind grouping of 150 development rows.
    from spanver.v7_inputs import document_keys as mk,digest
    groups=[]
    for i,x in enumerate(r+v):
        keys=mk(x)|{'pair:'+x['pair_id']}
        ids={i}
        kept=[]
        for sources,ind in groups:
            if keys & sources:
                keys.update(sources);ids.update(ind)
            else:
                kept.append((sources,ind))
        groups=kept+[(keys,ids)]
    n=len(r)
    assert all(max(g)<n or min(g)>=n for _,g in groups)
    assert all(len({f[i]for i in g})==1 for _,g in groups if max(g)<n)
    vs=[g for _,g in groups if min(g)>=n]
    halves=[[],[]]
    for g in sorted(vs,key=lambda g:(-len(g),digest(['release34-validation-halves',sorted(g)]))):
        h=int(len(halves[0])>len(halves[1]))
        halves[h].extend(sorted(g))
    assert len(vs)==131 and len(halves[0])==len(halves[1])==75
    return r,v,np.array(f),[np.asarray(sorted(h))-n for h in halves]


def as_spans(boxes):
    return [dict(start=int(i),end=int(j),type='unsupported_addition') for i,j in boxes]


def counts(row,boxes):
    return CounterRow(row).counts(boxes)


class CounterRow:
    def __init__(self,row):
        a=row['model_output']
        self.gold=row.get('spans',[])
        self.n=len(a)
        self.ends=[u for pair in ev.token_positions(a) for u in pair]
        self.reference=self.mask([(s['start'],s['end'])for s in self.gold])
        self.universe={(i,j) for i,j,_ in candidate_spans(a)}
        self.positive={box for box in self.universe if any(ev.iou(*box,g['start'],g['end'])>=.5 for g in self.gold)}

    def mask(self,boxes):
        value=0
        for i,j in boxes:
            left=bisect_left(self.ends,i)
            right=bisect_right(self.ends,j)
            if left<right:
                value|=((1<<((right-1)//2-left//2+1))-1)<<(left//2)
        return value

    def counts(self,boxes):
        b=[(int(i),int(j)) for i,j in boxes]
        if any(not 0<=i<=j<self.n for i,j in b) or len(set(b))!=len(b):
            raise ValueError('invalid or duplicate interval')
        hits=ev.match_spans(as_spans(b),self.gold)[0]
        g=self.reference
        p=self.mask(b)
        selected=set(b)&self.universe
        t=len(selected&self.positive)
        fp=len(selected)-t
        return (hits,len(b)-hits,len(self.gold)-hits,0,
                (g&p).bit_count(),(p&~g).bit_count(),(g&~p).bit_count(),len(self.ends)//2-(g|p).bit_count(),
                int(bool(b and self.gold)),int(bool(b and not self.gold)),int(bool(not b and self.gold)),int(not self.gold and not b),
                t,fp,len(self.positive)-t,len(self.universe)-len(self.positive)-fp,len(b)-len(selected))


def totals(c):
    c=list(map(int,c))
    result={'n':sum(c[8:12]),'outside':c[-1]}
    for j,k in enumerate(LEVELS):
        vals=c[4*j:4*j+4]
        if j==0:vals[3]=None
        item=ev.confusion(*vals)
        del item['denominators']
        result[k]=item
    return result


def native(rows,boxes):
    assert len(rows)==len(boxes)
    it=iter(boxes)
    calc=ev.metrics(rows,lambda r: as_spans(next(it)))
    return {'n':len(rows),'outside':calc[NATIVE[-1]]['out_of_universe_predictions'],
            **{a:{k:v for k,v in calc[b].items() if k in ('tp','fp','fn','tn','precision','recall','f1','fpr')}
               for a,b in zip(LEVELS,NATIVE)}}


def rates(matrix):
    """Order is span, token, answer F1, then token, answer, candidate FPR."""
    x=np.asarray(matrix,dtype=float)
    def ratio(a,b):return a/np.maximum(b,1)
    res=[]
    for j in (0,4,8):
        res.append(ratio(2*x[...,j],2*x[...,j]+x[...,j+1]+x[...,j+2]))
    for j in (4,8,12):
        res.append(ratio(x[...,j+1],x[...,j+1]+x[...,j+3]))
    return np.stack(res,axis=-1)


def report(rows,boxes,f=None,domains=True,check=True):
    counts=np.asarray([CounterRow(r).counts(b)for r,b in zip(rows,boxes,strict=True)])
    overall=totals(counts.sum(0))
    if check:
        protocol=native(rows,boxes)
        if overall!=protocol:
            raise ValueError('metric disagreement')
    obj={'total':overall}
    if f is not None:
        obj['folds']=[totals(counts[np.asarray(f)==k].sum(0))for k in sorted(set(f))]
    if domains:
        groups=np.array([r.get('domain','n/a')for r in rows])
        obj['domains']={k:totals(counts[groups==k].sum(0))for k in sorted(set(groups))}
    return obj


def concise(x):
    return ' '.join(f"{x[k]['f1']:.4f}"for k in LEVELS[:3])+' / '+' '.join(f"{x[k]['fpr']:.4f}"for k in LEVELS[1:])+f" [{x['span']['tp']} {x['span']['fp']} {x['span']['fn']}]"


if __name__=='__main__':
    import random
    rng=random.Random(38)
    r,v,f,h=data()
    rows=r+v
    for mode in ('truth','empty','random','mixed'):
        hyp=[]
        for row in rows:
            n=len(row['model_output'])
            gold=[(g['start'],g['end'])for g in row['spans']]
            randoms={tuple(sorted((rng.randrange(n),rng.randrange(n))))for i in range(rng.randrange(1,6))}
            proposal={'truth':gold,'empty':[],'random':sorted(randoms),'mixed':sorted(randoms|set(gold))}[mode]
            hyp.append(proposal)
        print(mode,concise(report(rows,hyp)['total']))
    print('verified',len(rows),Counter(f),list(map(len,h)))
