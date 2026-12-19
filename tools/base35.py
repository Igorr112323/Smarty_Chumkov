"""Audit of previous dev predictions. No reference information goes into propose()."""
from collections import Counter,defaultdict
from pathlib import Path
import csv,json,hashlib,math,re
from tools.replay34 import development, read, HISTORY, short, summarize
from tools.fusion34 import choose
from tools.score34 import risk
from spanver.measurement import match,measure
from spanver.evidence34 import NOTICE,META,TURN,roots
OUT=Path('docs/reports/release35')
CACHE=Path('out/series35')
OUT.mkdir(parents=True,exist_ok=True)
CACHE.mkdir(parents=True,exist_ok=True)


def save(file,d):
    Path(file).write_text(json.dumps(d,ensure_ascii=False,indent=2,allow_nan=False)+'\n','utf8',newline='\n')


def box(s):
    return (s['start'],s['end'])


def iou(a,b):
    return max(0,min(a[1],b[1])-max(a[0],b[0])+1)/(max(a[1],b[1])-min(a[0],b[0])+1)


def coords(intervals):
    return [dict(start=i,end=j) for i,j in intervals]


def loadset():
    r,v,f=development()
    sets=[read(HISTORY/(n+'-coords.json')) for n in ['23-final','24','25','26','32-inside']]
    study=[read('out/'+n+'-34.json') for n in ('compact','ground')]
    sem=[json.loads(line)for split in ['train','val'] for line in Path(f'out/ground-{split}.jsonl').read_text('utf8').splitlines()]
    assert [p[0] for p in sem]==[x['pair_id'] for x in r+v]
    for k in range(5):
        for m in study:
            assert [j for j,t in enumerate(m[k][:len(f)]) if t is not None]==[j for j,t in enumerate(f) if t in (k,(k+1)%5)]
    return r,v,f,sets,study,[p[1] for p in sem]


def past(r,f,sets,study):
    result={}
    for orientation,role in enumerate('tc'):
        pred=[]
        for i,(row,k) in enumerate(zip(r,f)):
            sigs=[m[g][i] for m in study for g in (k,(k-1)%5)]
            pred.append(choose(row['model_output'],row['document_text'],
                         [sets[0][t][i] for t in 'tc'],sigs,orientation,'abstain'))
        result[role]=pred
        actual=measure(r,pred)
        assert actual==read('docs/reports/release34/fusion.json')['abstain-'+role]['total']
    return result


def diagnose(r,f,preds):
    lines=[]
    causes=Counter()
    for i,(x,k,p) in enumerate(zip(r,f,preds)):
        a=x['model_output']
        gold=list(map(box,x['spans']))
        pred=list(map(box,p))
        m=match(pred,gold)
        for error,items,other,used in [('FP',pred,gold,m.keys()),('FN',gold,pred,m.values())]:
            for j,b in enumerate(items):
                if j in used:continue
                best=max((iou(b,t) for t in other),default=0.)
                why=('clean' if error=='FP' else 'no_prediction') if not other else (
                    'duplicate' if best>=.5 else 'near_boundary' if best>=.35 else
                    'partial' if best>0 else 'disjoint')
                causes[error+'_'+why]+=1
                lines.append([i,k,error,why,b[0],b[1],len(a),round(best,5),
                              int(bool(NOTICE.search(a))),int(bool(META.search(a))),
                              int(bool(TURN.search(a))),len(gold),len(pred)])
    return dict(causes=dict(causes),n=len(lines)),lines


def errfile(name,r,f,p):
    count,lines=diagnose(r,f,p)
    with (OUT/(name+'-errors.csv')).open('w',encoding='utf-8-sig',newline='') as fp:
        csv.writer(fp).writerows([['dev_index','fold','error','cause','start','end','length','best_iou',
             'refusal','meta','transition','reference_count','prediction_count'],*lines])
    return count


if __name__=='__main__':
    rows,val,folds,sets,study,sem=loadset()
    data=past(rows,folds,sets,study)
    out={}
    for role,pred in data.items():
        raw=summarize(rows,pred,folds)
        errors=errfile('baseline-'+role,rows,folds,pred)
        intervals=[[box(s)for s in group]for group in pred]
        out[role]=dict(errors=errors,**raw)
        save(CACHE/('baseline-'+role+'.json'),intervals)
        print(role,short(raw['total']),raw['total']['span'],errors,flush=True)
    save(OUT/'baseline.json',out)
    # Human-readable diagnostics for mechanism studies only, not an input to any model.
    for role in ['t','c']:
        groups=defaultdict(Counter)
        for i,(row,p,k) in enumerate(zip(rows,data[role],folds)):
            a,d=row['model_output'],row['document_text']
            gold=list(map(box,row['spans']))
            pred=list(map(box,p))
            correct=len(match(pred,gold))
            typ='TP' if correct else 'cleanFP' if not gold and pred else 'missFP' if gold and pred else 'miss' if gold else 'clean'
            if role=='t':
                for key in [('length',0 if len(a)<120 else 1 if len(a)<320 else 2),
                            ('source',int(len(d)>1800)),('claims',min(3,len(re.findall('[.!?]',a)))),
                            ('intro',int(bool(META.search(a)))),('refusal',int(bool(NOTICE.search(a)))),
                            ('has_turn',int(bool(TURN.search(a)))),('gap', len(gold)>1)]:
                    groups[key][typ]+=1
        for k,g in groups.items():print(k,dict(g))
