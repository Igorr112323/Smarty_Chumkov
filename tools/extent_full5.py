"""Single TRAIN-only outer evaluation; P11 folds, counting and A/C/T separation."""
import json
import re
from pathlib import Path
import numpy as np
from spanver import v7_inputs, fresh_ranker, precision, multispan
from tools import train_detector_ranker as tr
from tools.check_ranks import read
from tools.dev_local import learner

# Historical evaluator from tools/v7_ac_collect.py, without the artifact loader.
def p4_iou(a, b):
    intersection = min(a[1], b[1]) - max(a[0], b[0]) + 1
    return max(0, intersection) / (max(a[1], b[1]) - min(a[0], b[0]) + 1) if intersection > 0 else 0.0


def p5_counts(row,pred):
    gold=row['spans'];used=set();tp=0
    for span in pred:
        candidates=[(p4_iou((span['start'],span['end']),(g['start'],g['end'])),-i,i)
                    for i,g in enumerate(gold) if i not in used]
        if candidates:
            q,_,i=max(candidates)
            if q>=.5:tp+=1;used.add(i)
    answer=row['model_output'];tokens=[(m.start(),m.end()-1) for m in re.finditer(r'\S+',answer)]
    def covered(spans):
        return {i for i,(a,b) in enumerate(tokens) if any(s['start']<=a<=s['end'] or s['start']<=b<=s['end'] for s in spans)}
    t,p=covered(gold),covered(pred)
    return [tp,len(pred)-tp,len(gold)-tp,len(t&p),len(p-t),len(t-p),len(tokens)-len(t|p)]


def fit_d1(rows, config, cache):
    aug, _ = tr.generate(rows)
    x, y, w, groups = [], [], [], []
    for r in rows + aug:
        key = (r['document_text'], r['model_output'], r['source_dataset'],
               tuple((s['start'], s['end']) for s in r['spans']))
        if key not in cache:
            v, labels, weight, _, g = tr.train_rows([r])
            cache[key] = v, labels, weight, g[0][2]
        v, labels, weight, coords = cache[key]
        groups.append((r, len(x), coords))
        x.extend(v)
        y.extend(labels)
        w.extend(weight)
    x = np.asarray(x, dtype=float)
    model = tr.fit(x, np.asarray(y), np.asarray(w), config['training']['parameters'])
    pair, _ = tr.fit_pair(model, x, groups)
    state = {k:config[k] for k in ('schema','features','pair_features','config')}
    return dict(state, candidate=tr.export(model), pair=pair), len(aug)


def predict(r, weights, policy):
    a, d = r['model_output'], r['document_text']
    table = fresh_ranker.score_candidates(a, d, weights)
    table = precision.apply(table, a, d)
    return multispan.decode(multispan.with_units(table, a), policy)


def counts(r, pred):
    g, p = bool(r['spans']), bool(pred)
    return p5_counts(r, pred) + [int(b) for b in (g and p, p and not g, g and not p, not g and not p)]


def metrics(x):
    out = {}
    for name, block in [('span',x[:3]), ('token',x[3:7]), ('answer',x[7:])]:
        tp, fp, fn = block[:3]
        tn = block[3] if len(block)>3 else None
        out[name] = dict(TP=tp, FP=fp, FN=fn, TN=tn, F1=2*tp/(2*tp+fp+fn),
                         FPR=fp/(fp+tn) if tn is not None else None)
    return out


def main():
    rows = [r for r in read('train') if r['source_dataset'] in ('gold_v3','mfava_train_v3')]
    assert len(rows)==551 and sum(len(r['spans']) for r in rows)==213
    graph = v7_inputs.nested_graph(rows)
    # Per-example label-free design, first 551 TRAIN rows in input order.
    X = np.load('out/extent-design.npy', mmap_mode='r', allow_pickle=False)[:len(rows)]
    y = np.array([2 if any((s['end']-s['start']+1)*2 >= len(r['model_output'])
                           for s in r['spans']) else int(bool(r['spans'])) for r in rows])
    config = json.loads(Path('spanver/ranker_weights.json').read_text('utf8'))
    policy = multispan.lexical_config()['policy']
    cache, seen, folds = {}, set(), []
    arms = ('D1', 'D1_extent')
    cut = 0.25
    for i, chain in enumerate(graph['chains']):
        def ids(k):
            chosen = set(chain[k])
            return [j for j,r in enumerate(rows) if r['pair_id'] in chosen]
        a,c,t = map(ids, ('A_fit_ids','C_calibration_ids','outer_target_ids'))
        assert len(set(a+c+t))==len(a+c+t)==551 and not seen.intersection(t)
        seen.update(t)
        print('fold',i,'fit/reserved/target',len(a),len(c),len(t),flush=True)
        model, aug = fit_d1([rows[j] for j in a],config,cache)
        prob = learner().fit(X[a],y[a]).predict_proba(X[t])
        totals = {k:np.zeros(11,dtype=int) for k in arms}
        for j, p in zip(t,prob,strict=True):
            pred = predict(rows[j],model,policy)
            totals['D1'] += counts(rows[j],pred)
            totals['D1_extent'] += counts(rows[j],pred if p[1]+p[2]>=cut else [])
        result = {k:v.tolist() for k,v in totals.items()}
        folds.append(dict(fold=i,A=len(a),derived_from_A=aug,C_reserved=len(c),T=len(t),counts=result))
        print(result,flush=True)
    assert len(seen)==551
    total = {k:metrics(np.sum([f['counts'][k] for f in folds],axis=0).tolist()) for k in arms}
    out = dict(split='TRAIN',pairs=551,gold_spans=213,seed=20261203,cut=cut,
               order='span TP FP FN, token TP FP FN TN, answer TP FP FN TN',
               match='ordered greedy, IoU >= 0.5, inclusive; P11 token endpoints',
               folds=folds, micro=total)
    print(total,flush=True)
    Path('out/full5-extent.json').write_text(json.dumps(out,indent=2)+'\n',encoding='utf8')


if __name__=='__main__':
    main()
