"""Verify only the saved, synthetic run. No model imports, no writes."""
from pathlib import Path
import collections
import hashlib
import json
import sys

root=Path(__file__).resolve().parent
run=root/'run01'
if not __debug__ or sys.version_info < (3,10):
    raise SystemExit('Use CPython 3.10+ without -O')

def raw(p):
    assert root in p.parents and p.resolve(strict=True)==p and p.is_file()
    return p.read_bytes()

def sha(p):
    return hashlib.sha256(raw(p)).hexdigest()

def load(file):
    return json.loads(raw(run/file))

def verify():
    rfile=root/'registration.json'
    result=load('result.json')
    assert sha(run/'result.json')=='f957ee282ff44644f56bfb92ffb9b4443e76fb5c7b65e946edf0437a4006dbcb'
    assert sha(rfile)==result['registration']=='8d41d2ec495273edbd479dd043840f7c17608b3d4e7f0fa09b5e826dc2003e44'
    reg=json.loads(raw(rfile))
    start=load('start.json')
    assert start['registration']==result['registration']
    assert start['input_sha256']==reg['input_sha256']
    assert set(reg['input_sha256'])=={'sem64.py','plan.md','checks64.py','run64.py'}
    assert set(result['sha256'])=={'start.json','synthetic.json','timing.json','decisions.json'}
    for file,h in reg['input_sha256'].items():assert sha(root/file)==h,file
    for file,h in result['sha256'].items():assert sha(run/file)==h,file
    assert result['synthetic_only'] and result['products_tested']==0
    cases=load('synthetic.json')
    actions=load('decisions.json')
    assert len(cases['cases'])==len(actions['rows'])==114
    counts=collections.defaultdict(collections.Counter)
    mismatch=[]
    for case,d in zip(cases['cases'],actions['rows'],strict=True):
        group,doc,answer,*want=case
        assert d['expected']==want and d['group']==group
        assert (d['expected']==d['actual'])==d['exact']
        if not d['exact']:mismatch.append(d['index'])
        x,l,h=want
        y,p,q=d['actual']
        pred=y=='add'
        gold=x=='add'
        assert 0<=p<q<=len(answer) if pred else p==q==0
        assert 0<=l<h<=len(answer) if gold else l==h==0
        a=set(range(l,h))
        b=set(range(p,q))
        assert len(a&b)==d['intersection'] and len(a|b)==d['union']
        paired=bool(a and b and 2*len(a&b)>=len(a|b))
        assert paired==d['iou_hit']
        flags=('TP' if gold and pred else 'FN' if gold else 'FP' if pred else 'TN')
        for g in ('all',group):
            t=counts[g]
            t['cases']+=1
            t[flags]+=1
            t['positive']+=gold
            t['add']+=pred
            t['clear']+=y=='clear'
            t['preserved']+=y=='keep'
            t['exact']+=want==d['actual']
            t['correct_op']+=x==y
            t['wrong_clear']+=y=='clear' and x!='clear'
            t['iou_TP']+=paired
            t['iou_FP']+=pred and not paired
            t['iou_FN']+=gold and not paired
            t['strict_case']+=paired or not (gold or pred)
    assert set(counts)==set(result['totals'])
    for group,t in counts.items():
        t['f1_num']=2*t['TP']
        t['f1_den']=t['positive']+t['add']
        t['fpr_num']=t['FP']
        t['fpr_den']=t['cases']-t['positive']
        assert all(t[k]==v for k,v in result['totals'][group].items()),group
    print('Verified',counts['all']['cases'],'synthetic rows. Divergent actions',mismatch)
    print('TP FP FN TN',*[counts['all'][x] for x in ('TP','FP','FN','TN')])
    t=load('timing.json')
    assert len(cases['timing'])==len(t['rows'])==result['timing_cases']==5
    n=0
    for (key,doc,answer),row in zip(cases['timing'],t['rows'],strict=True):
        assert row['tag']==key and row['characters']==len(doc)+len(answer)
        s=sorted(row['samples_ns'])
        assert len(s)==100 and min(s)>0 and row['first_ns']>0
        assert s[-1]==row['max_ns'] and s[94]==row['p95_ns']
        assert s[49]+s[50]==row['median_ns_x2']
        assert row['median_ns_per_1000']==[(s[49]+s[50])*1000,2*row['characters']]
        ok=(s[49]+s[50])<=4000*row['characters']
        assert ok==row['within_2ms_per_1000']
        n+=ok
    assert n==result['timing_pass']==4
    print('Recorded medians within target',n,'of',len(t['rows']))
    print('Aggregate checks only. Neither release approval nor a benchmark of the product.')

if __name__=='__main__':
    verify()
