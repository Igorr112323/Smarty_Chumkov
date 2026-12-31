"""How many calibration targets are distinguishable on the registered synthetic mixtures?"""
from control66 import *
PLAN='38af38f27221656231bcd1a3ce05b4405617fa8b47b5f52f561105d5870ab04b'
pin(R/'identifiability/plan.md',PLAN)
FILES={'b1':('248dbd52b3d6a7ae6098ec0aca1c4e29862cdbbb3fa605ed70d5ee7b593c8e9d','mix66.py','204aae2e507289fe4d16198b2b9cc4362ba99726f81ba8e1814b45b23b702400'),
       'b2':('2279a37b8ff655258ff4dbd11856f6ae40207d672cc5ccd8a0eec38642dfefd5','mix452.py','723c5fb397319aeb87ceb328d232dbf6e3bd04cd123dd058e4c189537cb0a234')}
for sig,fn,sha0 in FILES.values():pin(R/fn,sha0)
from fractions import Fraction as Q
import mix66 as mx
LIM=Q(3,20)
def best(key):
    v=sorted(key)
    assert v and set(v)<=set(range(5))
    lo,hi,mid=v[0],v[-1],v[len(v)//2]
    l=0;keep=0
    for r,t in enumerate(v):
        while Q(t-v[l],4)>2*LIM:l+=1
        keep=max(keep,r-l+1)
    n=len(v)
    count=collections.Counter(v)
    points={0,1}|{Q(x,4)+shift for x in count for shift in (-LIM,LIM) if 0<=Q(x,4)+shift<=1}
    k2=max(sum(c for x,c in count.items()if abs(p-Q(x,4))<=LIM)for p in points)
    worst=Q(hi-lo,8)
    assert k2==keep and (worst<=LIM)==(keep==n)
    med=sum(abs(t-mid)for t in v)
    assert med==min(sum(abs(t-x)for t in v)for x in count)
    return int(hi>lo),n if hi>lo else 0,worst,Q(med,4),n-keep
def solve(label,scope,profile,rows,actual):
    group=collections.defaultdict(list)
    for k,x,y in rows:
        key=(k if scope=='sum-folds'else '',*x)
        group[key].append(y)
    count=[best(v)for v in group.values()]
    gs,n,hi,mae,bad=zip(*count)
    limit=actual['over']
    loss=Q(actual['total'])
    assert actual['n']==len(rows) and limit>=sum(bad)
    assert Q(actual['maximum'])>=max(hi)and loss>=sum(mae)
    return dict(scheme=label,fold=scope,profile=profile,mixtures=len(rows),unique_inputs=len(group),different_labels=sum(gs),
         ambiguous_rows=sum(n),ambiguous_fraction=str(Q(sum(n),len(rows))),min_possible_max=str(max(hi)),
         min_possible_mae=str(sum(mae)/len(rows)),min_over=sum(bad),observed_max=str(Q(actual['maximum'])),
         observed_mae=str(loss/len(rows)),observed_over=limit,can_pass_all=int(sum(bad)==0))
def run():
    g,_,folds,groups,meta=source()
    results=[]
    controls={}
    for key,(sig,fn,sha0)in FILES.items():
        p=R/'mix'/key
        doc=read(p/'complete.json',sig)
        pin(OUT/'mixtures'/key/'profiles.csv',doc['profiles'])
        assert doc['full_agreement']==10 and not doc['official']
        controls[key]=doc['results']
    for scheme in ('v7','gkf'):
        allrows=collections.defaultdict(list)
        totals=collections.defaultdict(list)
        for k in range(5):
            label=scheme+str(k)+'-fixed'
            data,split=mx.prove(g,groups,folds,scheme,k)
            digest=H(encode(data))
            expected=[]
            for key,v in controls.items():
                r=read(R/'mix'/key/label/'results.json',v[label])
                assert r['partition']==split and r['inputs']==digest
                s=r['results']
                assert s['same_curve']and s['coefficients']['slope']==1 and s['coefficients']['intercept']==0
                expected.append({j:p['total']['fold_estimate']for j,p in s['evaluation'].items()})
            assert expected[0]==expected[1]
            for name,items in data['test'].items():
                assert len(items)==5*split['T']
                rows=[(k,x,i%5)for i,x in enumerate(items)]
                item=expected[0][name]
                results.append(solve(scheme,k,name,rows,item))
                allrows[name].extend(rows)
                totals[name].append(item)
        for name,rows in allrows.items():
            assert len(rows)==2755
            t=totals[name]
            ref=dict(n=sum(x['n']for x in t),total=sum(Q(x['total'])for x in t),maximum=max(Q(x['maximum'])for x in t),over=sum(x['over']for x in t))
            for key in ('sum-folds','pooled'):
                a=solve(scheme,key,name,rows,ref);results.append(a)
                print(scheme,name,key,len(rows),a['unique_inputs'],a['different_labels'],a['ambiguous_rows'],a['min_possible_max'],a['min_over'],a['observed_over'])
    assert len(results)==28
    p=OUT/'mixtures/bounds1'
    ident=save(p/'limits.csv',table(results))
    print('Complete',seal(p/'complete.json',dict(program=sha(Path(__file__)),utc=now(),limits=ident,plan=PLAN,receipts=FILES,official=False)))
if __name__=='__main__':
    assert best([0,1,2,4,4])==(1,5,Q(1,2),Q(7,4),3)
    assert best([0,1])==(1,2,Q(1,8),Q(1,4),0)
    assert best([1])==(0,0,0,0,0)
    if sys.argv[1:]==['static']:print('Artificial bounds OK')
    else:
        assert sys.argv[1:]==['record']
        run()
