"""Baseline rule53 on frozen document-isolated train core folds."""
import json, sys, time
sys.path.insert(0, 'research/rule53-452/work/w69')
import common69 as c

core = c.load_core()
raw, tmp = c.raw_predictor()
t0 = time.perf_counter()
raws = [raw(p) for p in core]
print('raw predictor', len(raws), 'pairs in', round(time.perf_counter()-t0,2), 's', flush=True)
c.OUT.mkdir(parents=True, exist_ok=True)
with (c.ROOT/'out/raw_cache.json').open('w',encoding='utf8') as f:
    json.dump({'train_sha':c.TRAIN_SHA,'package_sha':c.PACKAGE_SHA,'raws':raws}, f)

def experiment(name, transform):
    rows=[{'pair_id':p['pair_id'],'model_output':p['model_output'],'document_text':p['document_text'],
           'query_text':p.get('query_text'),'spans':p['spans']} for p in core]
    preds=[transform(raws[i], rows[i]) for i in range(len(rows))]
    def pred(pair): return preds[next(j for j,r in enumerate(rows) if r['pair_id']==pair['pair_id'])]
    index={r['pair_id']:j for j,r in enumerate(rows)}
    for scheme, folds in c.schemes(core).items():
        acc=c.collections.Counter()
        fold_sums=[]
        for k in range(5):
            sub=[rows[i] for i in range(len(rows)) if folds[i]==k]
            m=c.r39.metrics(sub, lambda p: preds[index[p['pair_id']]])
            c.add_counts(acc,m)
            one=c.collections.Counter()
            c.add_counts(one,m)
            fold_sums.append(c.finish(one))
        final=c.finish(acc)
        print(c.fmt_row(f'{name} {scheme} sum', final), flush=True)
        for k,s in enumerate(fold_sums):
            print('   fold',k,c.fmt_row('',s), flush=True)

experiment('rule53', lambda spans,p: c.r53.transform(spans,p['model_output'],p['document_text']))
tmp.cleanup()
