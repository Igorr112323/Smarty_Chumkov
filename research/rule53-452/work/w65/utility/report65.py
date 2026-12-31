"""Read-only descriptive analysis. Training only, no fitting and no role or model choices."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from start65 import *
from fractions import Fraction as R
from math import fsum,sqrt,isclose,isfinite
import csv,subprocess
H=U/'utility'
NAMES=('entropy','attention','cosine','novelty','paired')
SIGNS=(1,-1,-1,1,-1)
PLAN_UTIL='8907e678cc904db4d4b8751fef334e4727068c912495f3d247f695c48e6a6c8f'
def counts(pos,neg):
    a=Counter(pos);b=Counter(neg)
    p=len(pos);n=len(neg)
    if not (p and n):return 0,0,0
    w=e=seen=0
    for key in sorted(a.keys()|b.keys()):
        w+=seen*a[key]
        e+=b[key]*a[key]
        seen+=b[key]
    assert seen==n and 0<=w+e<=p*n
    # A second calculation using upper/lower bounds on the sorted combined list.
    from bisect import bisect_left,bisect_right
    y=sorted(pos+neg)
    twice_ranks=sum(1+bisect_left(y,x)+bisect_right(y,x)for x in pos)
    assert 2*w+e==twice_ranks-p*(p+1)
    return w,e,p*n-w-e
def auc(w,e,l):
    return str(R(2*w+e,2*(w+e+l))) if w+e+l else ''
def stat(pos,neg):
    p=len(pos);n=len(neg)
    assert p*n
    u=fsum(pos)/p;v=fsum(neg)/n
    mean=fsum(pos+neg)/(p+n)
    if min(pos+neg)==max(pos+neg):return u,v,''
    ss=fsum((t-mean)**2 for t in pos+neg)
    r=(u-v)*sqrt((p*n/(p+n))/ss)
    assert isfinite(r) and abs(r)<=1+1e-12
    independent=fsum((t-mean)*(1.-p/(p+n))for t in pos)+fsum((t-mean)*(-p/(p+n))for t in neg)
    assert isclose(independent/sqrt((p*n/(p+n))*ss),r,abs_tol=1e-12)
    return u,v,r
def score(rows,folds,reference):
    results=[];within=[]
    indices=list(range(551))
    parts=[('all','micro',indices)]
    for scheme in ('v7','gkf'):
        seen=[]
        for i in range(5):
            ids=role(folds[scheme],i)[2]
            seen.extend(ids);parts.append((scheme,i,ids))
        assert sorted(seen)==indices
    for key,idx,ids in parts:
        for j,(name,sign)in enumerate(zip(NAMES,SIGNS,strict=True)):
            pos=[];neg=[];w0=e0=l0=mixed=0
            for i in ids:
                a=[z[j] for c,z in rows[i] if c];b=[z[j] for c,z in rows[i] if not c]
                pos+=a;neg+=b
                if key=='all' and a and b:
                    w,e,l=counts([sign*v for v in a],[sign*v for v in b])
                    w0+=w;e0+=e;l0+=l;mixed+=1
            if key=='all':
                assert (len(pos),len(neg))==(7498,13338)
                within.append(dict(feature=name,direction=sign,pairs=mixed,wins=w0,ties=e0,losses=l0,comparisons=w0+e0+l0,auc=auc(w0,e0,l0)))
            else:
                t=reference[key+'.T']['folds'][idx]
                assert (len(pos),len(neg))==(t[12]+t[14],t[13]+t[15])
            w,e,l=counts([v*sign for v in pos],[v*sign for v in neg])
            mp,mn,r=stat(pos,neg)
            results.append(dict(scheme=key,fold=idx,pairs=len(ids),feature=name,direction=sign,positive=len(pos),negative=len(neg),
                 mean_positive=mp,mean_negative=mn,gap_signed=(mp-mn)*sign,r_point_biserial=r,wins=w,ties=e,losses=l,auc=auc(w,e,l)))
    return results,within
def tests():
    assert counts([2,2,1],[1,3,1])==(4,2,3)
    assert counts([1,-1,0],[1,-1,0])==(3,3,3)
    assert counts([1,4,3],[])==(0,0,0)
    assert auc(4,2,3)=='5/9' and auc(0,0,0)==''
    assert stat([1,1],[1])[2]=='' and isclose(stat([0],[1,1])[2],-1)
    import itertools
    n=0
    for k in range(1,6):
        for seq in itertools.product(range(3),repeat=k+1):
            for i in range(1,k+1):
                a=list(seq[:i]);b=list(seq[i:]);x=list(itertools.product(a,b))
                assert counts(a,b)==(sum(u>v for u,v in x),sum(u==v for u,v in x),sum(u<v for u,v in x))
                n+=1
    return n
def guard():
    assert sha(H/'plan.md')==PLAN_UTIL and sha(H/'token65.py')=='9b080bbf80a5dc0b1e1e24941b9e338133497825b6736493f654e9d2f844113d'
    assert sha(U/'plan.md')==PLAN
    assert sha(U/'start65.py')==read(U/'registration.json')['pins']['work/w65/start65.py']
    for path in (Path(__file__).resolve(),H/'token65.py',H/'plan.md'):
        assert path.resolve()==path and path.parent==H
    assert sha(Path(sys.executable))=='c42d93504af87179011bdf7cbd81a1fd1e834ce8df36e49e34f12148e32c368d'
    return dict(plan=PLAN_UTIL,child=sha(H/'token65.py'),self=sha(Path(__file__).resolve()),base=sha(U/'registration.json'),python=sha(Path(sys.executable)))
def prep():
    s=guard();s.update(utc=now(),checks=tests(),measurement=False)
    print('Tests',s['checks'],'registration',once(H/'registration.json',s))
def table(rows):
    q=io.StringIO();writer=csv.DictWriter(q,fieldnames=list(rows[0]),lineterminator='\n');writer.writeheader();writer.writerows(rows)
    return q.getvalue().encode('utf-8-sig')
def run(key,pin):
    s=guard()
    assert sha(H/'registration.json')==key and all(read(H/'registration.json')[k]==v for k,v in s.items())
    assert sha(U/'qualification/release.json')==pin
    seal=read(U/'qualification/release.json')
    assert seal['method']=='rule53-vessel-2' and seal['technical_comparisons']==80
    assert seal['closed']==sha(U/'vessel/a1/complete.json')=='bc6c384e6d225209fce4acdf3fbfcaab6596170c021df60345a02b5c169518bc'
    reference=read(U/'vessel/a1/complete.json')['methods'][seal['method']]
    box=U/seal['folder']
    assert box.resolve()==box==U/'package/integrated/i9a/copy-1'
    assert sha(box/'spanver-0.2.3+rule53.zip')==seal['zip_sha256']=='335b194cdf20fbffa7f1e9af79c437d336999e63e8093c1b766be0c9176a3024'
    assert sha(box/'receipt.json')==seal['receipt_sha256']
    manifest=seal['manifest']
    reg=registered()
    ident=dict(registration=key,release=pin,zip=seal['zip_sha256'],manifest=manifest,train=reg['training'],folds=reg['schemes'])
    mark=once(H/'start.json',dict(utc=now(),inputs=ident,train_only=True))
    g,_,f,groups,meta=train_only()
    package=[(r['model_output'],r['document_text'])for r in g]
    worker=[sys.executable,'-I','-S','-B','-X','utf8',str(H/'token65.py'),manifest]
    data=subprocess.run(worker,cwd=box/'expanded',input=zlib.compress(jbytes(package)),stdout=subprocess.PIPE,stderr=subprocess.PIPE)
    if data.returncode or data.stderr:
        raise RuntimeError('reader refused',data.returncode,len(data.stderr),hashlib.sha256(data.stderr).hexdigest())
    feats=json.loads(zlib.decompress(data.stdout))
    assert len(feats)==len(g)==551
    rows=[]
    for row,seq in zip(g,feats,strict=True):
        current=[]
        for (lo,hi,z),match in zip(seq,re.finditer(r'\S+',row['model_output']),strict=True):
            assert (lo,hi)==(match.start(),match.end()-1)
            yes=any(q['start']<=lo<=q['end'] or q['start']<=hi<=q['end'] for q in row['spans'])
            current.append((yes,z))
        rows.append(current)
    report,intra=score(rows,f,reference)
    assert len(report)==55 and len(intra)==5
    root=O/'utility'
    root.mkdir(exist_ok=False)
    out={}
    for name,values in [('stats.csv',report),('within.csv',intra)]:
        b=table(values)
        p=root/name
        with p.open('xb')as stream:stream.write(b);stream.flush();os.fsync(stream.fileno())
        out[name]=sha(p)
    result=dict(utc=now(),train_only=True,source=ident,counts=[551,533,20836,7498],files=out,start=mark,
        controller=guard(),checks=tests(),data_saved=False,decision=False)
    print('Sealed',once(H/'complete.json',result),len(report),len(intra))
if __name__=='__main__':
    if sys.argv[1:]==['prepare']:prep()
    else:
        assert sys.argv[1]=='describe'
        run(*sys.argv[2:])
