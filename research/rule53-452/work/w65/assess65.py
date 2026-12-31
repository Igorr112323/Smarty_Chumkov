"""Evaluate inclusive intervals with the untouched published entrypoint and independent audit."""
from start65 import *
import math
from common62 import evaluate,unvec,scores
from common63 import total25,rank63
from flow64 import write_counts,common_gate
from tools.wave62.audit62 import LEVELS,compute
from fractions import Fraction as Q
from tools import rule53
from spanver.module import lexical_session
import recount63 as independent
from itertools import chain
from io import StringIO
import csv
SCHEMES=('v7','gkf')
fields=['start','end','risk','confidence','type']
def minimal(spans):
    return [{k:s[k] for k in fields if k in s} for s in spans]
def stable(spans,text):
    for r in spans:
        a,b=r['start'],r['end']
        assert type(a)==type(b)==int and 0<=a<=b<len(text)
        for k in ('risk','confidence'):
            if k in r:assert math.isfinite(r[k]) and 0<=r[k]<=1
        if 'type' in r:assert isinstance(r['type'],str)
    return spans
def score(g,p):
    assert len(g)==len(p)>0
    actual=evaluate(g,p)
    v=list(total25(actual))
    audit=independent.matrix(g,p)
    assert v==list(independent.total(audit))
    independent.verify_levels(actual,v)
    good,n=independent.type_correct(g,p)
    assert n==v[8] and good==actual['type_correct']
    return dict(total=v,coords=digest([independent.tos(a) for a in p]),pairs=len(g),observations=digest(audit),
         type_correct=good,type_denominator=n,accept=common_gate(v),predicted=sum(len(x) for x in p))
def block(g,p,splits,scheme,part):
    assert part in ('C','T')
    result=score(g,p)
    details=[]
    for k in range(5):
        a,c,t=role(splits[scheme],k)
        ids=c if part=='C' else t
        details.append(score([g[i] for i in ids],[p[i] for i in ids]))
    assert list(map(sum,zip(*(x['total'] for x in details),strict=True)))==result['total']
    for name in ['type_correct','type_denominator','predicted','pairs']:
        assert result[name]==sum(x[name] for x in details)
    result.update(folds=[x['total'] for x in details],details=details,passed_folds=sum(x['accept']['pass_D'] for x in details))
    return result
def reference(s,key):
    label={'raw':'raw','rule53':'p0_N'}[key]
    return unpack(V/'audit'/(s+'_control.z'))[s+'.T'][label]
def check_baseline(stat,method,scope):
    known=read(W/'controls/control.json')['controls']['ref61-'+method][scope]
    for field,value in known.items():assert value==stat[field],(scope,method,field)
    return True
def priority(slices,idx):
    values=[unvec(x) for x in slices]
    return rank63(values,'M'),rank63(values,'S'),-int(idx)
def serialrank(key):
    a,b,i=key
    return [[str(x) for x in r] for r in (a,b)]+[i]
def as_csv(rows):
    text=StringIO()
    obj=csv.DictWriter(text,fieldnames=list(rows[0]),lineterminator='\n')
    obj.writeheader()
    obj.writerows(rows)
    return text.getvalue().encode('utf-8-sig')
def tables(methods,folder):
    raw=[];summary=[];types=[];problems=[]
    for tag,by in methods.items():
        for scope,result in by.items():
            scheme,part=scope.split('.')
            for idx,z in list(enumerate(result['details']))+[('micro',result)]:
                r=dict(method=tag,scheme=scheme,part=part,fold=str(idx))
                v=z['total']
                raw.append(dict(r,values=v))
                cov,tok,ans,tf,af,cf,iou,one=scores(unvec(v))
                q=(cov,one,iou,tok,ans,tf,af,cf)
                names=['coverage','one','iou','tokens','answers','tokens_fpr','answers_fpr','audit_fpr']
                summary.append(dict(r,**dict(zip(names,map(str,q))),**z['accept']))
                n=z['type_denominator'];u=z['type_correct']
                types.append(dict(r,correct=u,strict_tp=n,accuracy=str(Q(u,n)) if n else '',predictions=z['predicted'],outside=v[24]))
                for name,i,rate,limit in [('D1',0,cov,Q(1,2)),('D1.1',4,one,Q(1,2)),('D1.IoU',8,iou,Q(1,2)),
                     ('D2',12,tok,Q(1,2)),('D3',16,ans,Q(1,2)),('D4',12,tf,Q(2,5)),('D5',16,af,Q(2,5)),('D6',20,cf,Q(2,5)),
                     ('M1',8,iou,Q(11,20)),('M2',12,tok,Q(29,50)),('M3',16,ans,Q(13,20)),('M4',12,tf,Q(7,20)),
                     ('M5',16,af,Q(3,10)),('M6',20,cf,Q(1,5))]:
                    tp,fp,fn,tn=v[i:i+4];fpr=name[1] in '456'
                    num,den=(fp,fp+tn) if fpr else (2*tp,2*tp+fp+fn)
                    assert Q(num,den)==rate
                    margin=(limit-rate if fpr else rate-limit)
                    miss=max(0,fp-math.floor(den*limit)) if fpr else max(0,math.ceil(den*limit/2)-tp)
                    problems.append(dict(r,rule=name,metric=LEVELS[i//4]+('_FPR' if fpr else '_F1'),op='<=' if fpr else '>=',
                       threshold=str(limit),TP=tp,FP=fp,FN=fn,TN=tn if i>=12 else '',numerator=num,denominator=den,value=str(rate),
                       gap=str(margin),passed=margin>=0,missing_TP='' if fpr else miss,excess_FP=miss if fpr else ''))
    sums={'raw.csv':write_counts(folder/'raw.csv',raw)}
    for name,rows in [('summary',summary),('type',types),('metrics',problems)]:
        sums[name+'.csv']=save_bytes(folder/(name+'.csv'),as_csv(rows))
    return sums
