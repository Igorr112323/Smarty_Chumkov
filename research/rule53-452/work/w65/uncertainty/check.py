"""Only synthetic integer matrices. Do not import any corpus, estimator or evaluator."""
from pathlib import Path
from fractions import Fraction
from copy import deepcopy
from functools import lru_cache
import hashlib
import json
import math
import os
import re
import struct
import sys
import traceback

ROOT=Path(__file__).resolve().parent
assert ROOT==Path('F:/Smarty_Chumkov_work/work/w65/uncertainty')
assert not sys.flags.optimize and sys.flags.isolated and sys.flags.dont_write_bytecode and sys.flags.no_site and sys.flags.utf8_mode
assert len(sys.argv)==3 and re.fullmatch('[a-z][a-z0-9]{1,16}',sys.argv[1])
assert Path(os.environ['TEMP']).resolve()==ROOT/'scratch'
assert all(os.environ[x]=='1' for x in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS','BLIS_NUM_THREADS'))
OUT=ROOT/'checks'/sys.argv[1]
OUT.mkdir(parents=True)
sys.path.insert(0,sys.argv[2])
METRICS=('coverage','one','iou','tokens','answers','tokens_fpr','answers_fpr','audit_fpr')
PRIMARY='rule53'
SECOND='rule53-vessel-1'


def sha(b):
    return hashlib.sha256(b).hexdigest()


def dumps(v):
    return json.dumps(v,allow_nan=False,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode('utf8')


def save(f,v):
    b=dumps(v)+b'\n'
    with (OUT/f).open('xb') as h:h.write(b)
    return sha(b)


def native(x):
    if type(x) is dict:
        assert all(type(k) is str for k in x)
        for v in x.values():native(v)
    elif type(x) is list:
        for v in x:native(v)
    else:
        assert type(x) in (int,str,float,bool,type(None))
        if type(x) is float:assert math.isfinite(x)


def fixture():
    # Three span blocks, token, answer, fragment candidate, outside.
    def row(a,b,c,d,e,f,g):
        return [*a,0,*b,0,*c,0,*d,*e,*f,g]
    miss1=row([0,0,1],[0,0,1],[0,0,1],[0,0,2,0],[0,0,1,0],[0,0,1,0],0)
    hit1=row([1,0,0],[1,0,0],[1,0,0],[2,0,0,0],[1,0,0,0],[1,0,0,0],0)
    part1=row([1,0,0],[1,0,0],[0,1,1],[1,0,1,0],[1,0,0,0],[0,0,1,0],1)
    miss2=row([0,0,2],[0,0,2],[0,0,2],[0,0,4,0],[0,0,1,0],[0,0,2,0],0)
    wide2=row([2,0,0],[1,0,1],[0,1,2],[4,0,0,0],[1,0,0,0],[0,0,2,0],1)
    part2=row([1,1,1],[1,1,1],[1,1,1],[3,0,1,0],[1,0,0,0],[1,0,1,0],1)
    hit2=row([2,0,0],[2,0,0],[2,0,0],[4,0,0,0],[1,0,0,0],[2,0,0,0],0)
    clean=row([0,0,0],[0,0,0],[0,0,0],[0,0,0,7],[0,0,0,1],[0,0,0,5],0)
    noisy=row([0,1,0],[0,1,0],[0,1,0],[0,4,0,3],[0,1,0,0],[0,1,0,4],0)
    other=row([0,2,0],[0,2,0],[0,2,0],[0,5,0,2],[0,1,0,0],[0,0,0,5],2)
    z=row([0,0,0],[0,0,0],[0,0,0],[0,0,0,3],[0,0,0,1],[0,0,0,0],0)
    alt=row([0,1,0],[0,1,0],[0,1,0],[0,1,0,2],[0,1,0,0],[0,0,0,0],1)
    return ({PRIMARY:[hit1,noisy,miss2,z], SECOND:[part1,clean,wide2,alt],
             'акцент':[miss1,other,part2,alt], 'copy':[hit1,noisy,miss2,z],
             'none':[miss1,clean,miss2,z], 'all_correct':[hit1,clean,hit2,z]},
            [[2,0],[3],[1]])


def numden(v):
    # Independent raw computation. Do not touch interval65 helpers here.
    tp,fp,fn,tn=(v[i:24:4] for i in range(4))
    return [(2*p,2*p+f+n) for p,f,n in zip(tp[:5],fp[:5],fn[:5])] + [
        (f,f+t) for f,t in zip(fp[3:],tn[3:])]


def hard_values(rows):
    z=[sum(row[i]for row in rows) for i in range(25)]
    fr=[Fraction(a,b)if b else Fraction(0) for a,b in numden(z)]
    return z,fr


def endpoint_check(arr,actual):
    # Exact integer interpolation weights, intentionally different arithmetic order.
    x=sorted(arr)
    expected=((x[499]+39*x[500])/40,(39*x[19499]+x[19500])/40)
    assert len(actual)==2 and all(abs(a-b)<=2e-15 for a,b in zip(expected,actual)),(expected,actual)


def scalar(np,raw,partition,r,name,seed):
    k=len(partition)
    rng=np.random.Generator(np.random.PCG64(seed))
    sample=rng.integers(k,size=(20000,k),dtype=np.int64).tolist()
    s=r[name]
    assert s['draws']==20000 and s['units']==k and s['seed']==seed
    fp=hashlib.sha256()
    pack=struct.Struct('<'+'q'*k)
    for draw in sample:fp.update(pack.pack(*draw))
    assert s['index_sha256']==fp.hexdigest()

    @lru_cache(None)
    def row(d):
        idx=[p for j in d for p in partition[j]]
        return {m:numden([sum(matrix[p][c]for p in idx)for c in range(25)])for m,matrix in raw.items()}

    vectors=[row(tuple(z)) for z in sample]
    tested=0
    for j,key in enumerate(METRICS):
        values={}
        for m in raw:
            seq=[v[m][j] for v in vectors]
            assert sum(b==0 for _,b in seq)==s['zero'][m][key]
            values[m]=[a/b if b else 0.0 for a,b in seq]
            endpoint_check(values[m],s['ci'][m][key])
            tested+=1
        for base in (PRIMARY,SECOND):
            for m in raw:
                delta=[x-y for x,y in zip(values[m],values[base])]
                endpoint_check(delta,s['paired'][base][m][key])
                tested+=1
    return tested


def main():
    reg=(ROOT/'registration.json').read_bytes()
    start=save('begin.json',dict(registration=sha(reg),python=sys.version.split()[0]))
    sig=json.loads(reg)
    assert sig['sha']['plan.md']=='d6bf12aec85d88762950594b761d97aa7e0080afc1dc8cbba8ebf6c993fe2439'
    assert sig['sha']['plan.lock.json']=='268a4f0b01aa683cff55a7059b33d6963154d2e0587d940f7ea30b451a75d8fb'
    for f,h in sig['sha'].items():assert sha((ROOT/f).read_bytes())==h
    import numpy as np
    sys.path.insert(0,str(ROOT.parent))
    from uncertainty import interval65 as impl
    assert Path(impl.__file__).resolve()==ROOT/'interval65.py'
    data,groups=fixture()
    untouched=deepcopy((data,groups))
    seed0=np.random.get_state()
    r=impl.compute(data,groups)
    seed1=np.random.get_state()
    assert seed0[0]==seed1[0] and np.array_equal(seed0[1],seed1[1]) and seed0[2:]==seed1[2:]
    assert (data,groups)==untouched
    native(r)
    assert r==json.loads(dumps(r))
    assert r['metrics']==list(METRICS) and r['bases']==[PRIMARY,SECOND] and all(r['checks'].values())
    assert r['partition_sha256']==sha(b'[[2,0],[3],[1]]')
    assert r==impl.compute(dict(reversed(list(data.items()))),groups)
    points=0
    for m in data:
        z,fr=hard_values(data[m])
        assert r['totals'][m]==z
        for i,(a,b) in enumerate(numden(z)):
            q=fr[i]
            val=r['points'][m][METRICS[i]]
            assert val==dict(numerator=a,denominator=b,fraction=f'{q.numerator}/{q.denominator}')
            points+=1
        for base in (PRIMARY,SECOND):
            _,old=hard_values(data[base])
            for k,x,y in zip(METRICS,fr,old):
                assert Fraction(r['deltas'][base][m][k])==x-y
                points+=1
    ci=scalar(np,data,groups,r,'component',20261204)
    ci+=scalar(np,data,[[0],[1],[2],[3]],r,'pair',20261203)
    for name in ('component','pair'):
        assert any(r[name]['zero'][m][k]for m in data for k in METRICS)
        for k in METRICS:
            assert r[name]['paired'][PRIMARY]['copy'][k]==[0.,0.]
            assert r[name]['paired'][PRIMARY][PRIMARY][k]==[0.,0.]
            assert r[name]['paired'][SECOND][SECOND][k]==[0.,0.]
    z=impl.compute({'only':[[0]*25]},[[0]],'only')
    native(z)
    assert z['bases']==['only'] and not z['checks']['one_answer_per_row']
    for name in ('component','pair'):
        for k in METRICS:
            assert z['points']['only'][k]==dict(numerator=0,denominator=0,fraction='0/1')
            assert z[name]['ci']['only'][k]==[0.,0.] and z[name]['zero']['only'][k]==20000
    only=impl.compute({SECOND:data[SECOND]},[[1,3,0,2]],SECOND)
    assert only['bases']==[SECOND]
    for k in METRICS:
        q=float(Fraction(only['points'][SECOND][k]['fraction']))
        assert only['component']['ci'][SECOND][k]==[q,q]
        assert only['pair']['ci'][SECOND][k]==r['pair']['ci'][SECOND][k]
    seq=np.broadcast_to(np.arange(20000,dtype=np.float64)[::-1,None,None]/20000,(20000,1,8))
    got=impl._intervals(seq,['x'])['x']
    for k in METRICS:endpoint_check(seq[:,0,0].tolist(),got[k])
    bad=[]
    for gs in ([],[[]],[[0,1,1],[3]],[[0,1,2]],[[0,1,2,4]],[[True,0,2,3]],[[0,1,-1,3]],[[0,1,2,3.]]):
        bad.append((data,gs,PRIMARY,ValueError))
    for column,value in ((0,-1),(1,1.),(2,True),(3,1),(7,1),(11,1),(0,np.int64(3))):
        row=[0]*25
        row[column]=value
        bad.append(({'x':[row]},[[0]],'x',ValueError))
    for raw,gs,base in (({},[[0]],'x'),({'a':[]},[[0]],'a'),({'x':[[0]*24]},[[0]],'x'),
                        ({'x':[[0]*26]},[[0]],'x'),({'x':[[0]*25],'y':[]},[[0]],'x'),
                        ({'x':[[0]*25]},[[0]],'missing')):
        bad.append((raw,gs,base,ValueError))
    bad.append(({'x':[[2**62]+[0]*24]},[[0]],'x',OverflowError))
    for raw,gs,base,kind in bad:
        try:impl.compute(raw,gs,base)
        except kind:continue
        raise AssertionError('invalid input accepted')
    rec=dict(synthetic=True,abi=sys.version.split()[0],numpy=str(np.__version__),start=start,
             registration=sha(reg),fixture=sha(dumps([data,groups])),signed_fraction_points=points,
             matched_intervals=ci,quantile_controls=len(got),methods=len(data),rows=len(data[PRIMARY]),
             checks_rejected=len(bad),component=r['component']['index_sha256'],pair=r['pair']['index_sha256'],
             result=save('synthetic.json',r),global_rng_unmodified=True,strict_json=True,
             module=sig['sha']['interval65.py'])
    print('receipt',save('complete.json',rec))
    print(rec)


if __name__=='__main__':
    try:main()
    except BaseException:
        save('failure.json',dict(error=traceback.format_exc()))
        raise
