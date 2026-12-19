"""Historical counts, independent recount, and retrospective error transitions."""
from collections import Counter,defaultdict
import json
from functools import lru_cache
from tools.claim_evaluate import counts,metrics,evaluate_one
from tools.decision_trace import assign,coords
from tools.cause_verify import count
from spanver.protocol_candidates import candidate_spans
from tools.mass_source import BASE

def save(path,payload,small=False):
    path.write_text(json.dumps(payload,indent=None if small else 1,
        separators=(',',':') if small else None,allow_nan=False)+'\n','utf8')

def read(path):
    return json.loads(path.read_text('utf8'))

def summarize(raw,outside):
    res=metrics(raw[:11])
    tp,fp,fn,tn=raw[11:]
    res['candidate']=dict(TP=tp,FP=fp,FN=fn,TN=tn,FPR=fp/(fp+tn),outside=outside)
    p=sum(raw[:2])
    g=raw[0]+raw[2]
    res['density']=dict(pred=p,gold=g,needed_tp=(p+g+3)//4,short=(p+g+3)//4-raw[0],
                        extra_if_perfect=max(0,(p+g-4*raw[0]+2)//3))
    return res

def acceptable(m):
    return (m['token']['FPR']<=.35 and m['candidate']['FPR']<=.35 and m['answer']['FPR']<=.40
            and min(m['token']['F1'],m['answer']['F1'])>=.50)

def tally(rows):
    @lru_cache(None)
    def one(i,edges):
        r=rows[i]
        pred=[dict(start=l,end=h) for l,h in edges]
        assert all(0<=l<=h<len(r['model_output']) for l,h in edges)
        v,n,_=evaluate_one(r,pred)
        return counts(r,pred)+v.tolist(),n,set(assign(pred,r['spans']))
    def measure(runs):
        raw=[0]*15
        outside=multi=0
        hits=set()
        for k,i,p in runs:
            vec,other,correct=one(i,tuple(map(coords,p)))
            raw=[u+v for u,v in zip(raw,vec,strict=True)]
            outside+=other
            multi+=len(p)>1
            hits.update((k,i,j) for j in correct)
        result=summarize(raw,outside)
        result['density']['multi']=multi
        return result,hits
    return measure

def delta(before,old,after,new):
    return dict(recovered=len(new-old),lost=len(old-new),FP_delta=after['span']['FP']-before['span']['FP'],
                token_FP_delta=after['token']['FP']-before['token']['FP'])

def verify(rows,records,summary):
    # Rebuild counts directly from integer coordinates. No candidate risks or model outputs required.
    assert len(records)==551 and set(map(int,records))==set(range(551))
    byfold=[[0]*15 for _ in range(5)]
    other=0
    for key,item in records.items():
        r=rows[int(key)]
        pred=item['coords']
        v,which=count(r,pred)
        assert sorted(item['matches'])==which
        selected=set(map(tuple,pred))
        grid={(l,h) for l,h,_ in candidate_spans(r['model_output'])}
        assert len(selected)==len(pred)
        other+=len(selected-grid)
        c=[0]*4
        for l,h in grid:
            hit=False
            for g in r['spans']:
                ov=max(0,min(h,g['end'])-max(l,g['start'])+1)
                if 3*ov>=h-l+1+g['end']-g['start']+1:
                    hit=True
                    break
            c[(0 if hit else 1)+(0 if (l,h) in selected else 2)]+=1
        z=byfold[item['fold']]
        for j,n in enumerate(v+c):
            z[j]+=n
    total=summarize(list(map(sum,zip(*byfold))),other)
    for group in ('span','token','answer','candidate'):
        assert total[group]==summary[group]
    return byfold

def audit(rows,records):
    old=read(BASE/'decision-trace.json')['audit_only']
    changes=defaultdict(Counter)
    reasons=Counter()
    categories=Counter()
    fpos=Counter()
    for k,i,j,cause,*rest in old:
        rec=records[str(i)]
        assert rec['fold']==k
        changes[cause]['before']+=1
        if j in rec['matches']:
            changes[cause]['matched']+=1
        else:
            changes[cause]['missed']+=1
            g=rows[i]['spans'][j]
            categories[g.get('type_src') or g['type']]+=1
            def touches(z):
                return z[0]<=g['end'] and g['start']<=z[1]
            if not rec['coords']:
                reasons['silent']+=1
            elif any(map(touches,rec['coords'])):
                reasons['overlap_or_competition']+=1
            else:
                reasons['disjoint']+=1
    for i,x in records.items():
        fpos['on_error' if rows[int(i)]['spans'] else 'on_clean']+=len(x['coords'])-len(x['matches'])
    assert sum(x['before'] for x in changes.values())==213
    return dict(original_groups=changes,new_FN=reasons,new_FN_types=categories,FP=fpos)
