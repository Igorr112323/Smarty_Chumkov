"""Paired aggregate comparisons of two mechanisms on C only, under train-only guard."""
from series65 import *
from collections import defaultdict
import ctxload65 as cx
from width import widen65 as wid
HERE=Path(__file__).resolve()
DIR=U/'gview'
SIGN='bc2b53f653256dc0edd7395e998f06e8bed01446d7b6f3f4852844575cbd02dc'
PARAM=(0.,.48,0,.60,0)
def prepare(key,tag):
    assert sha(DIR/'registration.json')==SIGN
    reg=read(DIR/'registration.json')
    assert sha(DIR/'plan.md')==reg['plan'] and sha(cx.GP/'lock.json')==reg['anchor']
    for n,h in reg['deps'].items():assert sha(U/n)==h
    assert sha(Path(cx.__file__))=='21401b08770cddeb3e5e46aaac6e6a2bafbb5a8dea5e97bb4a422dc2dafbe90a'
    assert sha(DIR/'witness65.py')=='51856f20c5adf5f8b8f65f4bd20378ec314f94423dbfc8560842f0f72eba9f12'
    deps=cx.context_init(key,tag)
    assert sha(rp.LANE/'complete.json')==PROOF and list(PARAM)==read(U/'width/a1/choice.json')['params']
    rp.verify_start(REPLAY)
    for n,h in read(U/'width/entry.json')['signed'].items():assert sha(U/n)==h,n
    return dict(script=sha(HERE),context=sha(Path(cx.__file__)),witness=sha(DIR/'witness65.py'),registry=SIGN,
                key=key,fit=tag,core=deps,baseline=PROOF,choice=list(PARAM))
def weights(s,folds,key,tag):
    out={}
    for k in range(5):
        label=s+str(k)
        roles=role(folds[s],k)
        original,ref,proof=rp.fitting(label,roles)
        assert proof==read(rp.LANE/'complete.json')['fits'][label]
        assert digest(original['base']['fast'])==ref['part']['fast']
        out[k]=(original['base']['fast'],cx.load(label,ref,key,tag))
    return out
def bucket(n,thresholds):
    return next(('<'+str(v)for v in thresholds if n<v),'>='+str(thresholds[-1]))
def band(v):
    return 'NA' if v is None else str(min(9,max(0,int(10*v))))+'/10'
def stats(a,d,st,raw,p,q,op,conf):
    L=sum(h-l+1 for l,h in p);M=sum(h-l+1 for l,h in q)
    I=sum(max(0,min(h,t)-max(l,b)+1)for l,h in p for b,t in q)
    doc=st.pipe.score()
    sent=len(doc.sentences)
    first=st.pipe.first
    active='yes' if first is not None else 'no'
    signals=[('joint','all'),('early',active),('operator',op),('length',bucket(len(a),(80,160,320,640,1280))),
        ('sentences',bucket(sent,(2,3,4,6))),('v',band(None if st.stop else st.v[3])),
        ('p',band(None if st.stop else st.p)),('m',band(None if st.stop else st.m)),
        ('conf',band(conf)),('u',band(doc.wu(a))),('peak',band(st.pipe.peak()[0])),
        ('fast_ratio',band(None if st.stop or not st.p else st.w/st.p)),
        ('risk',band(max((r['risk'] for r in raw),default=None))),
        ('iou',band(I/(L+M-I) if L+M>I else None)),('ratio',band(min(L,M)/max(L,M) if max(L,M) else None)),
        ('coverage','equal' if L==M else ('left' if L>M else 'right'))]
    return signals
def diagnose(s,models,g,folds):
    from gview import witness65 as gp
    raw=raw_inputs(g,folds,s,'C')
    groups=defaultdict(Counter)
    counts=np.zeros((2,25),np.int64)
    per=np.zeros((5,2,25),np.int64)
    tags=[]
    for i,(row,ob) in enumerate(zip(g,raw,strict=True)):
        a=row['model_output'];d=row['document_text'];spans=ob['spans']
        k=(folds[s][i]-1)%5
        fast,model=models[k]
        with lexical_session():
            state=wid.dual.Paired(spans,a,d,fast)
            first=wid.output(state,PARAM)
            P=tuple(independent.tos(first))
            Q,op,conf=gp.evidence(a,d,model)
            diagonals=stats(a,d,state,spans,P,Q,op,conf)
            assert 0<=len(Q)<=len(a)
        truth=independent.evidence(row)
        cat=str(int(bool(P)))+str(int(bool(Q)))
        tags.append((P,Q,op,conf))
        cc=Counter(n=1,whole=int(any(t['start']==0 and t['end']==len(a)-1 for t in row['spans'])),gold=len(row['spans']),
              atp_ref=int(bool(row['spans'])))
        for j,(letter,output) in enumerate([('P',P),('Q',Q)]):
            v=tuple(contribution(row,output))
            assert v==truth(output)
            counts[j]+=v;per[k,j]+=v
            for col,pos in [('cover',0),('one',4),('strict',8),('extra',9),('ttp',12),('tfp',13),('tfn',14),('atp',16),('afp',17),('afn',18)]:
                cc[letter+'_'+col]=v[pos]
            cc[letter+'_clean_fp']=v[13]*int(not row['spans'])
        for name,bucketname in diagonals:groups[(cat,name,bucketname)].update(cc)
        if i%200==199:print(s,i+1,now(),flush=True)
    w=read(U/'width/a1/complete.json')['methods']['rule53-width-347'][s+'.C']
    assert counts[0].tolist()==w['total'] and per[:,0].tolist()==w['folds']
    assert counts[1].tolist()==read(cx.GP/'lock.json')['C'][s]['196']
    assert sum(v['n']for (_,typ,_),v in groups.items()if typ=='joint')==551
    rows=[dict(scheme=s,joint=z[0],kind=z[1],band=z[2],**v)for z,v in sorted(groups.items())]
    return rows,dict(n=len(g),levels=counts.tolist(),folds=per.tolist(),fingerprint=digest(tags))
def study(key,tag,attempt):
    assert re.fullmatch('[a-z][a-z0-9]+',attempt)
    ctl=prepare(key,tag)
    out=DIR/attempt
    head=once(out/'start.json',dict(utc=now(),inputs=ctl,part='C',train_only=True))
    g,t,f,groups,receipt=train_only()
    allrows=[];results={}
    for s in SCHEMES:
        rows,proof=diagnose(s,weights(s,f,key,tag),g,f)
        results[s]=proof
        allrows+=rows
        print('C verified',s,proof['levels'],flush=True)
    assert prepare(key,tag)==ctl
    storage=StringIO()
    writer=csv.DictWriter(storage,fieldnames=list(allrows[0]),lineterminator='\n')
    writer.writeheader();writer.writerows(allrows)
    tab=save_bytes(O/('context-C-'+attempt+'.csv'),storage.getvalue().encode())
    print('Complete',once(out/'complete.json',dict(utc=now(),start=head,output=tab,records=len(allrows),proof=results)),flush=True)
if __name__=='__main__':study(*sys.argv[1:])
