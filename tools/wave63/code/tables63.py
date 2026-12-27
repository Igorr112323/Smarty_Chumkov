"""Counter-based companion tables (all estimates are written as exact fractions)."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from proofkit63 import *
from collections import Counter,defaultdict
def summary(work,plans,stats,order):
    data=[]
    for s in order:
        start=read(work/s/'start.json')
        locked=read(work/s/'lock.json')
        rec=read(work/'certificates/counts'/(s+'.json'))
        grid=read(work/'certificates/grids'/(s+'.json'))
        label=phase(s)
        t=(plans/label/'plan.md').read_text('utf8').splitlines()[0].lstrip('# ')
        desc={'PA':'A','PB':'B','PC':'C','PD':'D','PE':'E','PF':'F','PH':'факты отдельно'}.get(s)
        if desc:t=t+' ('+desc+')'
        record=dict(family=s,title=t,options=locked['size'],retained=len(locked['frozen']),
            registration=rec['when'][0],run=start['utc'],training=rec['when'][2],locked=locked['utc'],T=rec['when'][-1],
            plan_sha=start['plan'],grid_sha=filehash(work/s/'grid.g63'),training_sha=locked['training'],
            lock_sha=grid['decision'],result_sha=rec['checksums']['results.json'],recounted_pairs=rec['independently_verified'],
            distinct_ranks_rechecked=grid['summary']['checked'])
        record.update({k:locked['chosen'][k] for k in ('S','W','M','filtered')})
        for scheme in SCHEMES:
            meta,v=stats[s+'-nested',scheme+'.T',5]
            scores=fractions(v);q=compare(v)
            record.update({scheme+'_'+k:val for k,val in dict(nested_choices=' '.join(map(str,locked['nested'][scheme])),
                nested_folds=meta['passed_folds'],nested_D=q['pass_D'],nested_min_gap=q['min_gap_D'],
                coverage=str(scores['coverage.f1']),tokens=str(scores['tokens.f1']),answers=str(scores['answers.f1']),
                tokens_fpr=str(scores['tokens.fpr']),answers_fpr=str(scores['answers.fpr']),audit_fpr=str(scores['audit.fpr']),
                iou=str(scores['iou.f1']),one=str(scores['one.f1'])).items()})
        data.append(record)
    return data
def pairdiff(stats,primary):
    rows=[]
    for source in ('v7.T','gkf.T','val'):
        for k in (range(6) if source!='val' else (5,)):
            for ref in (tab.VAL.values() if source=='val' else tab.REFS.values()):
                meta,x=stats[primary,source,k]
                base,y=stats[ref,source,k]
                assert meta['pairs']==base['pairs']
                a=fractions(x);b=fractions(y)
                for label in a:
                    if a[label] is None:continue
                    v=a[label];u=b[label];delta=v-u
                    z=dict(scope=source,fold=meta['fold'],pairs=meta['pairs'],model=primary,reference=ref,metric=label,
                           current=str(v),previous=str(u),delta=str(delta),
                           direction='lower' if label.endswith('fpr') else 'higher',
                           D_gap=None,M_gap=None,current_source=meta['reference'],previous_source=base['reference'])
                    for m in ('D','M'):
                        val=deviation(label,a,m)
                        if val is not None:z[m+'_gap']=str(val)
                    rows.append(z)
    return rows
def add_labels(rows,scope,method,vals,ref,meta=None):
    raw=tuple(vals)
    row=dict(method=method,scope=scope,reference=ref)
    if meta is not None:row.update(meta)
    extras=[]
    for z in long(row,raw):
        if z['level'] in ('one','iou'):
            z['alt_f1_target']='>=1/2'
            z['alt_f1_gap']=str(Fr(z['f1'])-Fr(1,2))
        else:
            z['alt_f1_target']=None
            z['alt_f1_gap']=None
        extras.append(z)
    rows.extend(extras)
def transcript(history):
    rows=[]
    for rec in history:
        co=[int(rec[k]) if rec[k] else None for k in ('TP','FP','FN','TN')]
        level=rec['level']
        z={k:rec[k] for k in ('release','utc','model','level','source','TP','FP','FN','TN')}
        for key,p in counts(co).items():
            z[key]=string(p)
            val=ratio(p)
            for mode in ('D','M'):
                t=TARGETS[mode].get(level+'.'+key)
                if key not in ('f1','fpr'):continue
                gap=deviation(level+'.'+key,{level+'.'+key:val},mode)
                z[mode+'_'+key+'_target']=(''.join(map(str,t)) if t else None)
                z[mode+'_'+key+'_gap']=str(gap) if gap is not None else None
                z[mode+'_'+key+'_pass']=gap>=0 if gap is not None else None
        z['alt_f1_gap']=str(ratio(counts(co)['f1'])-Fr(1,2)) if level in ('one','iou') else None
        rows.append(z)
    return rows
def public_tests(work,slate):
    rows=[]
    items=read(work/'certificates/open150_previous.json')['metrics']
    for method,z in itertools.chain(((tab.VAL[x],z) for x,z in items.items()),
                ((it['name'],read(work/'validation/receipts'/it['name']/'verified.json')) for it in slate['candidates'])):
        correct=z.get('metrics',z)['type_correct'];vals=z['total'];matched=vals[8]
        t=z.get('measurements',{})
        assert 0<=correct<=matched
        row=dict(method=method,pairs=150,type_correct=correct,iou_matches=matched,accuracy=string((correct,matched)),
             predictions=vals[8]+vals[9],audit_outside=vals[24],exact_text=t.get('exact'),tokens=t.get('tokens'),
             max_feature_discrepancy=max(z['features_max']) if 'features_max' in z else None,
             coordinates_sha=z['coords'],output_sha=t.get('raw'),signals_sha=t.get('signals'),
             risk_sha=t.get('risk'),mixture_sha=t.get('mixture'))
        rows.append(row)
    return rows
def counter_tables(work,plans,stats,d,rank,history):
    pre=d['primary']
    slate=read(work/'slate.json')
    names=list(dict.fromkeys(z for z in d['labels'].values() if z))
    winners=[]
    for name in names:
        labels=' '.join(k for k,v in d['labels'].items() if v==name)
        for scope in ('v7.T','gkf.T','val'):
            meta,z=stats[name,scope,5]
            add_labels(winners,scope,name,z,meta['reference'],dict(orders=labels,folds=meta['passed_folds']))
    return {'history-results.csv':transcript(history),'families.csv':summary(work,plans,stats,slate['plan_stage_order']),
            'differences.csv':pairdiff(stats,pre),'leaders.csv':winners,'val-diagnostics.csv':public_tests(work,slate)}

