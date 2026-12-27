"""Open fold diagnostic. The production CI files are not fitted, written, or replaced."""
from common63 import *
from continuity63 import source
from foldmix63 import LIMIT,numbers,build
from collections import defaultdict
from fractions import Fraction
PIN='6ba3a60cbc0305c2ea9c632f951d8adb920bb6683ecee43ab6073ce40892d5e7'
FOLD=RUN/'calibration/foldmix.json'
REPORT=RUN/'calibration/diagnostic.json'
TARGETS=('0','1/4','1/2','3/4','1')
def points(rows):
    x=[F(r['raw']).limit_denominator(int(r['n'])) for r in rows]
    assert all(float(u)==v['raw'] for u,v in zip(x,rows,strict=True))
    y=[F(r['actual']) for r in rows]
    return x,y
def ordinary(x,y):
    n=len(x)
    assert n==len(y) and n>=3
    xy=sum(a*b for a,b in zip(x,y,strict=True))
    ss=n*sum(a*a for a in x)-sum(x)**2
    assert ss>0
    m=(n*xy-sum(x)*sum(y))/ss
    c=(sum(y)-m*sum(x))/n
    assert m>0
    return m,c
def conventional(x,y):
    a=list(map(float,x));b=list(map(float,y))
    u,v=sum(a)/len(x),sum(b)/len(x)
    k=sum((p-u)*(q-v) for p,q in zip(a,b,strict=True))/sum((p-u)**2 for p in a)
    return k,v-k*u
def curve(rows):
    x,y=points(rows)
    m,c=ordinary(x,y)
    mf,cf=conventional(x,y)
    assert abs(m-mf)<1e-12 and abs(c-cf)<1e-12
    residuals=[(v-m*u-c) for u,v in zip(x,y,strict=True)]
    assert sum(residuals)==0 and sum(u*r for u,r in zip(x,residuals,strict=True))==0
    return dict(n=len(x),slope=str(m),intercept=str(c),slope64=mf,intercept64=cf,
                SSE=str(sum(y*y for y in residuals)),row_sha=digest(rows))
def bounded(x):return min(max(0,x),1)
def assess(rows,par):
    x,y=points(rows)
    out=[]
    for row,u,v in zip(rows,x,y,strict=True):
        exact=F(bounded(F(par['slope'])*u+F(par['intercept'])))
        observed=F(str(round(bounded(par['slope64']*float(u)+par['intercept64']),4)))
        a=abs(v-observed)
        b=abs(v-exact)
        id_=abs(v-F(str(round(float(u),4))))
        assert id_==F(row['absolute_error'])
        out.append(dict(group=row['group'],actual=str(v),signal=str(u),predicted=str(observed),
             absolute_error=str(a),exact_error=str(b),identity_error=str(id_),disagrees_4dp=round(exact,4)!=observed,
             pass15=a<=LIMIT,pass_exact=b<=LIMIT))
    return out
def measures(xs):
    assert len(xs)
    result={}
    for v in ('absolute_error','exact_error','identity_error'):
        z=[F(q[v]) for q in xs]
        result[v]=dict(count=len(z),mae=str(sum(z)/len(z)),maximum=str(max(z)),
                        above=sum(y>LIMIT for y in z),passed=max(z)<=LIMIT)
    result['different_gate']=sum(q['pass15']!=q['pass_exact'] for q in xs)
    result['rounding_changes']=sum(q['disagrees_4dp'] for q in xs)
    return result
def summary(xs):return dict(total=measures(xs),by_target={t:measures([z for z in xs if z['actual']==t]) for t in TARGETS})
def get_rows(g,ids,split,proof):
    idx=role(ids,split)
    assert len(set().union(*map(set,idx)))==len(g)==sum(map(len,idx))
    stages={}
    for role_name,ix in zip('ACT',idx,strict=True):
        a=build([g[i] for i in ix],'train' if role_name=='A' else 'val')
        z=proof[role_name]
        assert z['sources']==digest(ix) and digest(a)==z['mix']
        vals=numbers(a)
        assert vals==z['rows'] and len(vals)==(60 if role_name=='A' else 30)
        stages[role_name]=vals
    return stages
def run():
    assert plan('functional')==PIN
    before=sha(ROOT/'spanver/share_calibration.json')
    proof=read(FOLD)
    assert proof['source']==sha(CODE/'foldmix63.py') and proof['used_global_curve'] is False
    g,v,t,schemes,clusters,rec=source()
    assert proof['folds']==rec['schemes']
    by_fold={}
    total={}
    for scheme,ids in schemes.items():
        accum=defaultdict(list)
        for index in range(5):
            key=scheme+str(index)
            s=get_rows(g,ids,index,proof['data'][key])
            train=s['A']
            par=curve(train)
            group_solutions={label:curve([r for r in train if r['group']!=label]) for label in sorted(set(r['group'] for r in train))}
            assert len(group_solutions)==12 and all(q['n']==55 for q in group_solutions.values())
            individual=[curve(train[:i]+train[i+1:]) for i in range(len(train))]
            parts={name:assess(rows,par) for name,rows in s.items()}
            parts['LOO']=[assess([r],p)[0] for r,p in zip(train,individual,strict=True)]
            parts['group_LOO']=[assess([r],group_solutions[r['group']])[0] for r in train]
            report={name:summary(z) for name,z in parts.items()}
            for name,x in parts.items():accum[name].extend(x)
            by_fold[key]=dict(scheme=scheme,index=index,fit='A',parameters=par,loo=digest(individual),
                             group_loo=digest(group_solutions),reports=report,observations=parts)
            print(key,'MAE/maximum',[(name,row['total']['absolute_error']['mae'],row['total']['absolute_error']['maximum']) for name,row in report.items()],flush=True)
        total[scheme]={k:summary(z) for k,z in accum.items()}
    assert before==sha(ROOT/'spanver/share_calibration.json')
    out=lock(REPORT,dict(utc=now(),source=sha(Path(__file__)),plan=PIN,prior=sha(FOLD),schemes=rec['schemes'],
                     fold=by_fold,combined=total,criterion=str(LIMIT),installed=False,ci=before,
                     target='sentence source share, not authorship',actual_release_curve=False))
    for s,d in total.items():print(s,{k:(r['total']['absolute_error']['maximum'],r['total']['different_gate']) for k,r in d.items()})
    return out
if __name__=='__main__':run()
