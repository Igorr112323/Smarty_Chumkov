"""Only the registered aggregate C study, with the stage-65 isolation checks."""
from series65 import *
from collections import defaultdict
import gview65 as view
from advice import panel65 as adv
from pair import pair65 as old
DIR=U/'advice'
THIS=Path(__file__).resolve()
KEY='8e8f327b065fba8ecf9185d53077c51299e883854f2172f6763510d04bbfdf0d'
ADVICE='f76d8055d115b89a93d9ed7c21233a8e4885047e9a8286207ecd53b8bfce6545'
PAIR='rule53-pair-13763'
def inputs():
    assert sha(DIR/'registration.json')==ADVICE
    study=read(DIR/'registration.json')
    assert study['plan']==sha(DIR/'plan.md')
    for fname,h in study['pins'].items():assert sha(U/fname)==h
    for fname,h in read(U/'pair/entry.json')['signed'].items():assert sha(U/fname)==h
    assert list(adv.PARAM)==read(U/'pair/a1/choice.json')['params']
    assert sha(Path(adv.__file__))=='a5d8f18ce7edcc7e9ccceada3227b9d6511ff45fe3275b2dfc54e15d5bd297c8'
    return dict(script=sha(THIS),study=ADVICE,panel=sha(Path(adv.__file__)),chain=view.prepare(KEY,'a1'))
def facets(st,a):
    out=[('total','all'),('retained',str(int(bool(st.control))))]
    if st.kind=='stop':return out
    out.extend([('votes',str(st.support)),('matches',str(st.aligned)),('projects',str(st.projects)),
                ('extra',str(int(bool(st.signals)))),('length',view.bucket(len(a),(80,160,320,640,1280))),
                ('sentences',view.bucket(st.ns,(2,3,4,6)))])
    if st.signals:
        lo=min(st.signals);hi=max(st.signals);mid=sum(st.signals)/len(st.signals)
        out.extend((n,view.band(x))for n,x in zip(('min','avg','max','range'),(lo,mid,hi,hi-lo),strict=True))
    l=old.length(st.P);r=old.length(st.Q)
    i=sum(max(0,min(h,v)-max(b,u)+1)for b,h in adv.coords(st.P)for u,v in adv.coords(st.Q))
    out.extend((n,view.band(x))for n,x in [
        ('contact',st.contact),('u',st.u),('v3',st.v3),('p',st.p),('m',st.m),('r',st.r),
        ('width',old.length(st.control)/len(a)),('peak',st.pipe.peak()[0]),
        ('iou',i/(l+r-i) if l+r>i else None),('match',i/min(l,r)if min(l,r) else None)])
    return out
def candidates(st,a):
    v=adv.coords(st.control)
    if st.kind=='stop':return (v,)*12
    out=(v,(),((0,len(a)-1),)if v else v,*st.alt,*st.votes)
    assert len(out)==12
    return out
def analyse(s,models,g,folds):
    raw=raw_inputs(g,folds,s,'C')
    coll=defaultdict(Counter)
    counts=np.zeros((5,12,25),np.int64)
    stamp=[]
    for i,(row,ob)in enumerate(zip(g,raw,strict=True)):
        a=row['model_output'];d=row['document_text'];spans=ob['spans']
        k=(folds[s][i]-1)%5
        with lexical_session():
            st=adv.Panel(spans,a,d,models[k])
            base=old.Evidence(spans,a,d,models[k])
            assert st.control==base.use(adv.PARAM) and st.kind==base.kind
            assert st.P==base.P and st.Q==base.Q and st.contact==getattr(base,'contact',None)
            assert st.operator==getattr(base,'operator',None)
            features=facets(st,a)
            opts=candidates(st,a)
        stamp.append((features,opts))
        cc=Counter(n=1,whole=int(any(h['start']==0 and h['end']==len(a)-1 for h in row['spans'])),
                   gold=len(row['spans']),pos=int(bool(row['spans'])))
        audit=independent.evidence(row)
        cache={}
        for j,(key,output) in enumerate(zip(('pair','off','full','a0','a1','a2','v0','v1','v2','v3','v4','v5'),opts,strict=True)):
            if output not in cache:
                assert all(0<=l<=h<len(a)for l,h in output)
                v=tuple(contribution(row,output))
                assert v==audit(output)
                cache[output]=v
            v=cache[output];counts[k,j]+=v
            for c,col in [('cov',0),('iou',8),('bad',9),('tp',12),('fp',13),('fn',14),('atp',16),('afp',17)]:
                cc[key+'_'+c]=v[col]
            cc[key+'_clean']=v[13]*int(not row['spans'])
        for name,band in features:coll[(st.kind,name,band)].update(cc)
        if i%150==149:print(s,i+1,now(),flush=True)
    exact=read(U/'pair/a1/complete.json')['methods'][PAIR][s+'.C']
    assert counts[:,0,:].tolist()==exact['folds'] and counts[:,0,:].sum(0).tolist()==exact['total']
    values=[dict(scheme=s,kind=z[0],feature=z[1],band=z[2],**v)for z,v in sorted(coll.items()) if v['n']>=5]
    assert sum(v['n'] for (kind,n,band),v in coll.items()if n=='total')==551
    return values,dict(n=len(g),seal=digest(stamp),pair=counts[:,0,:].tolist(),diagnostics=digest(counts.tolist()),all=counts.sum(0).tolist())
def main(attempt):
    assert re.fullmatch('[a-z][a-z0-9]+',attempt)
    launch=inputs()
    out=DIR/attempt
    start=once(out/'start.json',dict(utc=now(),source=launch,part='C',train_only=True))
    g,t,f,groups,receipt=train_only()
    values=[];evidence={}
    for s in SCHEMES:
        part,stats=analyse(s,view.weights(s,f,KEY,'a1'),g,f)
        evidence[s]=stats
        values.extend(part)
        print('C verified',s,stats['all'][0],flush=True)
    assert inputs()==launch
    buf=StringIO()
    writer=csv.DictWriter(buf,fieldnames=list(values[0]),lineterminator='\n')
    writer.writeheader();writer.writerows(values)
    tab=save_bytes(O/('advice-C-'+attempt+'.csv'),buf.getvalue().encode())
    print('Confirmed',once(out/'complete.json',dict(utc=now(),start=start,tab=tab,groups=len(values),proof=evidence)),flush=True)
if __name__=='__main__':main(*sys.argv[1:])
