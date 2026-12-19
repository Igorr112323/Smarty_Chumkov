"""Recompute all 11 counts from exported coordinates, without invoking the predictors."""
from pathlib import Path
from collections import Counter
import json,re

def overlap(a,b):
    return max(0,min(a[1],b[1])-max(a[0],b[0])+1)

def count(row,pred):
    ref=[(s['start'],s['end']) for s in row['spans']]
    text=row['model_output']
    pairs=[]
    for a in pred:
        assert 0<=a[0]<=a[1]<len(text)
        possible=[]
        for j,b in enumerate(ref):
            if j in pairs:
                continue
            intersection=overlap(a,b)
            union=a[1]-a[0]+b[1]-b[0]+2-intersection
            if 2*intersection>=union:
                possible.append((intersection/union,-j))
        if possible:
            pairs.append(-max(possible)[1])
    flags=Counter()
    for token in re.finditer(r'\S+',text):
        edges=(token.start(),token.end()-1)
        def hit(intervals):
            return any(l<=i<=r for i in edges for l,r in intervals)
        flags[hit(ref),hit(pred)]+=1
    t=len(pairs)
    binary=(bool(ref),bool(pred))
    order=[(True,True),(False,True),(True,False),(False,False)]
    return [t,len(pred)-t,len(ref)-t]+[flags[k] for k in order]+[int(k==binary) for k in order],sorted(pairs)

def main():
    rows=[json.loads(s) for s in Path('out/data/train.jsonl').read_text('utf8').splitlines()]
    rows=[r for r in rows if r['source_dataset'] in ('gold_v3','mfava_train_v3')]
    table=json.loads(Path('out/cause-rows.json').read_text('utf8'))
    saved=json.loads(Path('out/cause-final.json').read_text('utf8'))
    assert {int(k) for k in table}==set(range(len(rows)))==set(range(551))
    folds=[[0]*11 for _ in range(5)]
    n=Counter()
    for i,r in enumerate(rows):
        rec=table[str(i)]
        got,pairs=count(r,rec['coords'])
        assert got==rec['raw'] and pairs==rec['trace'][-1][1]
        for j,x in enumerate(got):
            folds[rec['fold']][j]+=x
        subset=[j for j,z in enumerate(r['spans']) if z.get('type_src') in ('Partial','Missing')]
        if subset:
            n['pairs']+=1
            n['any_output']+=int(bool(rec['coords']))
            n['some_exact_match']+=int(any(j in pairs for j in subset))
            n['gold']+=len(subset)
            n['matched']+=sum(j in pairs for j in subset)
    assert folds==[r['raw'] for r in saved['folds']]
    total=[sum(k) for k in zip(*folds)]
    verify=dict(rows=len(rows),raw=total,partial_missing=n,fold_matrices=folds)
    Path('out/cause-verified.json').write_text(json.dumps(verify,indent=1)+'\n','utf8')
    print(total,n)
if __name__=='__main__':
    main()
