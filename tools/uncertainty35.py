"""Descriptive paired bootstrap of frozen predictions by document component."""
from tools.replay34 import development,read
from spanver.v7_inputs import components
from spanver.measurement import match
from pathlib import Path
import json, random

def run():
    target=Path('docs/reports/release35')
    rows,_,folds=development()
    groups=components(rows)
    assert sorted(i for g in groups for i in g)==list(range(551))
    assert len(groups)==533 and all(len({folds[i]for i in g})==1 for g in groups)
    frozen=read(target/'locked.json')
    res=read(target/'results.json')
    gold=[[(s['start'],s['end'])for s in row['spans']] for row in rows]
    seed=35117812
    rand=random.Random(seed)
    repetitions=2000
    samples=[rand.choices(range(len(groups)),k=len(groups))for _ in range(repetitions)]
    def describe(v):
        ordered=sorted(v)
        return {'low':ordered[49],'high':ordered[1949],'n':len(v)}
    out={}
    for label,spec in frozen.items():
        out[label]={}
        boot=[]
        for name,num in [('original',0),('extent',4)]:
            paths=spec['outputs'][num]
            correct=[sum(len(match(paths[i],gold[i]))for i in g)for g in groups]
            total=[sum(len(paths[i])+len(gold[i])for i in g)for g in groups]
            assert 2*sum(correct)/sum(total)==res[label][name]['total']['span']['f1']
            values=[2*sum(map(correct.__getitem__,s))/sum(map(total.__getitem__,s))for s in samples]
            out[label][name]=describe(values)
            boot.append(values)
        out[label]['change']=describe([b-a for a,b in zip(*boot)])
        print(label,out[label]['original'],out[label]['extent'],out[label]['change'])
    (target/'uncertainty.json').write_text(json.dumps(dict(seed=seed,groups=len(groups),results=out),indent=2),encoding='utf8')
if __name__=='__main__':run()
