"""Historical diagnostic only. This artifact is never read by training or selection."""
from collections import Counter
from pathlib import Path
import json,numpy as np
from tools.claim_study import examples
from tools.decision_trace import caches,coords,assign,p4_iou
from tools.recovery_study import views
from tools.decision_bench import scores
from spanver import multispan,precision
from spanver.claim_decision import blend

def main():
    rows=examples()
    tables=caches(rows)
    old=json.loads(Path('out/decision-trace.json').read_text('utf8'))
    d={v['i']:v for k in range(5) for v in views(k,'t')}
    sem=scores(rows[:551],'train')
    policy=multispan.lexical_config()['policy']
    summary={}
    other=[]
    filtered=[]
    for k,i,j,cause,rank,best,alternative,p,q,cut in old['audit_only']:
        z=rows[i]
        a=z['model_output']
        gold=z['spans'][j]
        src=gold.get('type_src',gold['type'])
        raw=tables[i]
        v=d[i]
        pool=[dict(s,risk=sum(u)/len(u)) for s,u in zip(raw['rows'],zip(*v['v']))]
        legal=set(map(tuple,v['allowed']))
        correct=[s for s in pool if p4_iou(coords(s),coords(gold))>=.5]
        s=max(correct,key=lambda u:u['risk'])
        e=s['precision_evidence']
        typ=e['family']
        l,h=coords(s)
        unit=max(((p4_iou((l,h),(b,r)),u) for b,r,u in sem[i][1:]),default=(0,0))
        features=[best,alternative,best-alternative,(h-l+1)/len(a),p,q,q-cut,
                  e['aligned_content_recall'],sem[i][0][2],unit[1] if unit[0]>=.5 else sem[i][0][2]]
        rec=summary.setdefault(cause,dict(n=0,types=Counter(),family=Counter(),values=[],raw_first=0,eligible_first=0))
        rec['values'].append(features)
        rec['n']+=1
        rec['raw_first']+=int(best>=alternative)
        rec['eligible_first']+=int(rank==1)
        rec['types'][src]+=1
        rec['family'][typ]+=1
        if cause=='filtered':
            rules=Counter()
            for c in correct:
                ev=c['precision_evidence']
                why=next((key for key in ['supported_numbers','supported_entities','logical_support','refusal_only']
                          if ev[key]),'too_short' if ev['content_words']<2 else 'content_aligned')
                rules[why]+=1
            assert all(coords(c) not in legal for c in correct)
            filtered.append(dict(fold=k,i=i,j=j,reason=rules,source=src))
        if cause in ('alignment','widened','support'):
            mixed=blend(a,raw,v['g'],v['v'])
            pre=multispan.decode(mixed,policy)
            other.append(dict(fold=k,i=i,j=j,cause=cause,width=len(a),label=src,
                              reference=coords(gold),best=coords(s),best_risk=best,
                              overlap=e['aligned_content_recall'],base=list(map(coords,pre)),
                              widened=list(map(coords,v['base'])),direct=v['direct'],q=q,cut=cut,
                              exact=a.strip() in z['document_text']))
    for name,record in summary.items():
        values=record.pop('values')
        record['median']=dict(zip('risk competitor gap fraction p_active q surplus coverage global_ground nearest_ground'.split(),
                                   np.round(np.median(values,axis=0),5).tolist()))
    Path('out/cause-audit.json').write_text(json.dumps(dict(summary=summary,filtered=filtered,other=other),indent=1),'utf8')
    print(summary['risk'],other)
if __name__=='__main__':
    main()
