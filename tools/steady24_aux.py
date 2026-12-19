"""Balanced subsets of two pre-existing auxiliary sets, isolated from target documents."""
from tools.prec_inputs import Guard,digest,norm,valid,lines,opaque_isolation,OUT
from tools.pivot_prepare import cache,store,dump
from spanver.pivot_features import terms
from collections import Counter
import json,re
def main():
    guard=Guard()
    used={norm(r['model_output']) for r in cache('new23')}
    report={};result=[]
    for name,limits in [('rbr',{'local':180,'broad':180,'clean':360}),('tydi',{'broad':150,'clean':150})]:
        pool=[];counts=Counter()
        for r in lines(OUT/f'prec-{name}.jsonl.gz'):
            a,d,y=r['model_output'],r['document_text'],r['spans']
            if not (45<=len(a)<=850 and 150<=len(d)<=3200 and len(re.findall('[а-яёА-ЯЁ]',a))>25):
                counts['length_or_language']+=1;continue
            if not set(terms(a))&set(terms(d)):
                counts['no_shared_term']+=1;continue
            if not valid(r) or guard.accept(r) or any(not (0<=s['start']<=s['end']<len(a)) or s.get('text')!=a[s['start']:s['end']+1] for s in y):
                counts['invalid_or_seen']+=1;continue
            if len(y)>1 and any(v['start']<=u['end'] for u,v in zip(sorted(y,key=lambda s:s['start']),sorted(y,key=lambda s:s['start'])[1:])):
                counts['overlap']+=1;continue
            cat='clean' if not y else ('broad' if max(s['end']-s['start']+1 for s in y)*2>=len(a) else 'local')
            pool.append((digest(a),cat,r))
        picks=Counter();seen=set()
        for _,cat,r in sorted(pool,key=lambda z:z[0]):
            if picks[cat]>=limits.get(cat,0):counts['quota']+=1;continue
            a,d=norm(r['model_output']),r['document_text']
            if a in used or norm(d) in seen or guard.blocked(d):
                counts['blocked_or_duplicate']+=1;continue
            used.add(a);seen.add(norm(d))
            picks[cat]+=1
            result.append(dict(r,group=name))
        report[name]=dict(picked=dict(picks),rejected=dict(counts))
    assert len(result)==len({r['pair_id'] for r in result})
    opaque_isolation(result,guard.f)
    store('aux24',result)
    report['digest']=digest(json.dumps(result,sort_keys=True,ensure_ascii=False))
    dump(OUT/'24-data.json',report)
    print(report,flush=True)
if __name__=='__main__':main()
