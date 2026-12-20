"""Per-example development attribution for a small set of fixed policies.

Only open corpora. The report contains totals and changes of *matched*
references. No texts, sequence of decisions, example identifiers or tokens.
"""
from __future__ import annotations
from collections import Counter,defaultdict
import argparse,copy,importlib,json,re
import numpy as np
from tools.worlds38 import groups
from tools.scoreboard38 import LEVELS,REPORT,report,concise,export,as_spans,ev
from tools.readtest38 import include
from tools.probeworld38 import extend
from spanver.fact38 import checksum

def reference(rows,predicted):
    positive=set()
    wrong=set()
    clean=set()
    misses=set()
    unmarked=Counter()
    gold=Counter()
    for i,(r,boxes)in enumerate(zip(rows,predicted,strict=True)):
        truth=r['spans']
        if truth and not boxes:unmarked['no_box']+=len(truth)
        hits=[]
        for j,(l,h)in enumerate(boxes):
            for a,s in enumerate(truth):
                value=ev.iou(l,h,s['start'],s['end'])
                if value>=.50:hits.append((value,j,a))
        found=set();taken=set()
        for value,j,a in sorted(hits,key=lambda e:(e[1],-e[0],e[2])):
            if j in taken or a in found:continue
            found.add(a);taken.add(j);positive.add((i,a))
        assert found==ev.match_spans(as_spans(boxes),truth)[1]
        for j,(l,h)in enumerate(boxes):
            if j in taken:continue
            wrong.add((i,l,h))
            if not truth:clean.add((i,l,h))
        for a,s in enumerate(truth):
            full=int(s['end']-s['start']+1==len(r['model_output'].strip()))
            key='all'if full else'local'
            gold[key+'_n']+=1
            if a in found:
                gold[key+'_hit']+=1
                continue
            misses.add((i,a))
            if not boxes:continue
            best=max(ev.iou(l,h,s['start'],s['end'])for l,h in boxes)
            unmarked['near' if .35<=best<.5 else 'poor'if 0<best<.35 else 'disjoint'if best==0 else 'overlap_used']+=1
    assert len(misses)==sum(unmarked.values())
    return dict(hits=positive,fp=wrong,clean=clean),dict(missed=unmarked,gold=gold,
        clean_fp=len(clean),clean_answer_fp=len({i for i,l,h in clean}),wrong_on_positives=len(wrong-clean))

def transitions(first,other):
    x=first['hits'];y=other['hits']
    a=first['fp'];b=other['fp']
    c=first['clean'];d=other['clean']
    return dict(recovered=len(y-x),lost=len(x-y),delta_tp=len(y)-len(x),
        removed_fp=len(a-b),new_fp=len(b-a),delta_fp=len(b)-len(a),
        removed_clean=len(c-d),created_clean=len(d-c),delta_clean=len(d)-len(c))

def paired(rows,boxes):
    group=defaultdict(list)
    for j,r in enumerate(rows):group[r['model_output']].append(j)
    stats=Counter()
    for index in group.values():
        for i in index:
            if rows[i]['spans']:continue
            for j in index:
                if not rows[j]['spans']:continue
                result=ev.match_spans(as_spans(boxes[j]),rows[j]['spans'])
                safe=not boxes[i]
                stats['pairs']+=1
                stats['kept_supported_clean']+=int(safe)
                stats['activated_unsupported']+=int(bool(boxes[j]))
                stats['correct_direction']+=int(safe and bool(boxes[j]))
                stats['also_found_span']+=int(safe and result[0]>0)
    return dict(stats)

def predictor(choice,worlds,extras,record):
    tag,arm=choice.split('/')
    assert re.fullmatch('(fusion|course|mixed|jury|stage|cross|council|scope|register|margin|vote)-[a-z0-9-]+',tag)
    sel=REPORT/(tag+'-selection.json')
    old=json.loads((REPORT/(tag+'.json')).read_bytes())
    assert checksum(sel)==old['selection']
    params=json.loads(sel.read_bytes())
    if arm in params['selected']:arm=params['selected'][arm]
    assert arm in old['results']
    model=params['engine']
    assert model in ('fusion','course','mixed','jury','stage','cross','council','scope','register','margin','vote')
    api=importlib.import_module('spanver.'+model+'38')
    assert checksum(api.__file__)==params['model']
    policy=params['options'][arm]['params']['M']
    views={k:(r,m,[dict(z[0]),dict(z[1])],h)for k,(r,m,z,h)in worlds.items()}
    if params['readouts']:
        extend(views,params['readouts'])
        include(views,params['readouts'])
    evidence={}
    for k in ['train','val','domain',*extras]:
        if k not in views:continue
        rows,mat,z,_=views[k]
        boxes=api.infer(mat,z,policy)
        counts=report(rows,boxes,domains=False)
        if k in old['results'][arm]:
            assert counts['total']==old['results'][arm][k]['M']['total']
        traces,measures=reference(rows,boxes)
        if k=='workshop':measures['paired']=paired(rows,boxes)
        if k in ('train','val','domain'):
            sizes=np.bincount(mat['I'])
            measures['length']={}
            for size,mask in [('one',sizes==1),('two_three',(sizes>1)&(sizes<=3)),('long',sizes>3)]:
                ids=np.flatnonzero(mask)
                if len(ids):measures['length'][size]=report([rows[i]for i in ids],[boxes[i]for i in ids],domains=False)['total']
        evidence[k]=traces
        record[k]=dict(**counts,analysis=measures)
        if k in ('train','val','workshop'):print(k,concise(counts['total']),measures['clean_fp'],measures.get('paired',''),flush=True)
    return evidence

def run(tag,items,extras):
    assert re.fullmatch('[a-z0-9-]+',tag)
    prepared,_=groups(extras)
    results={};baseline=None
    for choice in items:
        current=results[choice]={}
        print(choice,flush=True)
        features=predictor(choice,prepared,extras,current)
        if baseline is None:baseline=features
        for k in baseline.keys()&features.keys():
            delta=transitions(baseline[k],features[k])
            current[k]['vs_first']=delta
            if k=='train':print(delta,flush=True)
    summary=dict(baseline=items[0],analysis=results,source=checksum(__file__),
        definition='OOF only on train. Delta TP counts matched reference indices. FP changes compare exact predicted bounds and ownership. A boundary change may remove one FP and create another. Near miss is 0.35 <= best IoU < 0.50. Workshop pairs share the identical answer and differ in support. Marginal counts are correlated.')
    target=REPORT/('effect-'+tag+'.json')
    assert not target.exists()
    print('stored',export(target,summary),flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('tag')
    p.add_argument('items',nargs='+')
    p.add_argument('--extras',nargs='*',choices=['authored','workshop','challenge','contrast','manualval','notesval','russianval'],default=['workshop'])
    run(**vars(p.parse_args()))
