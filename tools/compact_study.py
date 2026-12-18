"""Compact claimant with the same validation subset and CPU fixtures."""
import json
from pathlib import Path
from time import perf_counter
import numpy as np
from tools.window_study import classifier, counts, p4_iou, metrics, compact as describe
from tools.window_data import data, isolation
from tools.short_latency import text
from tools.benchmark_protocol import fixture
from spanver.compact_claims import compact, encode
from tools.export_extent import pack

def trees(model):
    d = pack(model)
    return {k:d[k] for k in ('base','rounds')}

def fit(rows):
    x,y,l,z,weights,w = [],[],[],[],[],[]
    for row in rows:
        a,d = row['model_output'],row['document_text']
        g,items = encode(a,d)
        gold = [(s['start'],s['end']) for s in row['spans']]
        full = any(p4_iou((0,len(a)-1),s)>=.5 for s in gold)
        human = row['source_dataset'] in ('gold_v3','mfava_train_v3')
        x.append(g)
        y.append(2 if full else int(bool(gold)))
        weights.append(1. if human else .08)
        for left,right,v in items:
            l.append(v)
            z.append(int(not full and any(p4_iou((left,right),s)>=.5 for s in gold)))
            w.append(1. if human else .16)
    return dict(whole=trees(classifier('boost').fit(np.array(x),np.array(y),sample_weight=np.array(weights))),
                part=trees(classifier('boost',5).fit(np.array(l),np.array(z),sample_weight=np.array(w))),
                cut=.3,part_cut=.24)

def timing(predict):
    result = {}
    for key,pairs in [('protocol',[(fixture(1000),fixture(1000))]*7),
                      ('numbers',[(text(52),text(50))]*7),
                      ('distinct',[(text(i),text(50)) for i in range(53,60)])]:
        samples = []
        for a,d in pairs:
            assert len(a)==len(d)==1000
            t = perf_counter()
            prediction = predict(a,d)
            samples.append(round(perf_counter()-t,7))
        result[key] = samples
    return result

def main():
    rows = data()
    keys = isolation(rows)
    prohibited = set().union(*keys[551:701])
    h = fit([r for r,k in zip(rows,keys) if not k & prohibited])
    path = Path('out/compact.json')
    path.write_text(json.dumps(h,separators=(',',':'))+'\n','utf8')
    model = json.loads(path.read_text('utf8'))
    predict = lambda a,d:compact(a,d,model)
    time = timing(predict)
    print('seconds',time,flush=True)
    raw = [counts(r,predict(r['model_output'],r['document_text'])['spans']) for r in rows[551:701]]
    m = metrics(np.sum(raw,axis=0).tolist())
    print(describe(m),flush=True)
    report = dict(val=m,timing=time,bytes=path.stat().st_size)
    Path('out/compact-study.json').write_text(json.dumps(report,indent=2)+'\n','utf8')
if __name__=='__main__':
    main()
