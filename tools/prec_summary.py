"""Post-measurement audit. No predictions, thresholds, models or data splits are modified."""
import json,csv,hashlib
from collections import Counter
from pathlib import Path
from tools.cause_verify import count
from tools.mass_meter import verify,read,save,acceptable
from tools.window_data import data

ROOT=Path('out')
SERIES={'a':'','b':'-second','c':'-third','d':'-fourth','e':'-fifth','f':'-sixth'}
KEYS=('span','token','answer','candidate')
HEADER=[k+'_'+v for k in KEYS for v in ('TP','FP','FN','TN') if (k,v)!=('span','TN')]
def raw(m):
    return [m[g][key] for g in KEYS for key in ('TP','FP','FN','TN') if (g,key)!=('span','TN')]

def row(name,m):
    return [name,*raw(m),m['candidate']['outside'],*(m[g]['F1'] for g in KEYS[:3]),
           *(m[g]['FPR'] for g in KEYS[1:]),m['density']['needed_tp'],int(acceptable(m))]

def main():
    rows=data()[:551]
    assert sum(len(r['spans']) for r in rows)==213
    old=read(ROOT/'mass-coords-2.json')
    base=read(ROOT/'mass-final-2.json')
    trace=read(ROOT/'decision-trace.json')['audit_only']
    fold=[old[str(i)]['fold'] for i in range(551)]
    assert all(k==fold[i] for k,i,j,*_ in trace)
    gold={(i,j):g for k,i,j,g,*_ in trace}
    hits={(int(i),j) for i,v in old.items() for j in v['matches']}
    causes=Counter(g for p,g in gold.items() if p not in hits)
    assert len(gold)==213 and len(hits)==71 and sum(causes.values())==142
    fields=['plan',*HEADER,'outside','span_F1','token_F1','answer_F1','token_FPR','answer_FPR',
            'candidate_FPR','min_TP','other_limits']
    outer=[fields+['regained','lost','delta_FP','silent','partial_or_competing','disjoint',
            'false_clean','false_on_error',*['recovered_'+c for c in sorted(causes)]]]
    val=[fields+['selected_within_series']]
    folds=[['plan','fold','pairs',*HEADER]]
    matched=set()
    oracle=[0]*551
    def add(tag,coords,m,ff,audit,change):
        records={};current=set()
        for i,(r,pp) in enumerate(zip(rows,coords,strict=True)):
            _,which=count(r,pp)
            records[str(i)]=dict(fold=fold[i],coords=pp,matches=which)
            oracle[i]=max(oracle[i],len(which))
            current.update((i,j) for j in which)
        assert len(current)==m['span']['TP']
        matched.update(current)
        assert ff==verify(rows,records,m)
        for k,v in enumerate(ff):
            folds.append([tag,k,fold.count(k),*v])
        comeback=Counter(gold[p] for p in current-hits)
        lost=len(hits-current)
        assert len(current-hits)==change['recovered'] and lost==change['lost']
        assert sum(comeback.values())-lost==len(current)-71
        a=audit['new_FN'];f=audit['FP']
        outer.append(row(tag,m)+[len(current-hits),lost,m['span']['FP']-120,
            a.get('silent',0),a.get('overlap_or_competition',0),a.get('disjoint',0),
            f.get('on_clean',0),f.get('on_error',0),*[comeback[c] for c in sorted(causes)]])
    add('baseline',[old[str(i)]['coords'] for i in range(551)],base['micro'],base['folds'],base['audit'],
        dict(recovered=0,lost=0))
    for series,part in SERIES.items():
        p=Path('tools/prec'+part.replace('-','_')+'_lock.json')
        lock=read(p)
        res=read(ROOT/f'prec{part}-final.json')
        assert hashlib.sha256(p.read_text('utf8').encode()).hexdigest()==res['lock_hash']
        coords=read(ROOT/f'prec{part}-coords.json')
        assert set(lock['plans'])==set(res['results'])==set(coords)
        for name,v in res['results'].items():
            key=series+'/'+name
            val.append(row(key,lock['validation'][name]['micro'])+[int(name==lock['chosen'])])
            add(key,coords[name],v['micro'],v['folds'],v['breakdown'],v['change'])
        print(series,len(coords),flush=True)
    for name,lines in [('outer',outer),('validation',val),('folds',folds)]:
        with (ROOT/f'20-{name}.csv').open('w',newline='',encoding='utf8') as f:
            csv.writer(f,lineterminator='\n').writerows(lines)
    final=dict(before=causes,recoverable_in_union=len(matched),max_TP_choosing_one_set_per_answer=sum(oracle),
               missed_in_union=Counter(v for k,v in gold.items() if k not in matched),
               variants=len(outer)-2,pairs_per_fold=list(map(fold.count,range(5))))
    print(final)
    save(ROOT/'20-transitions.json',final)

if __name__=='__main__':
    main()
