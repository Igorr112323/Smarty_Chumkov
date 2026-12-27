"""AC. Exact false-positive budgeting at the level of independent document clusters."""
from common63 import *
from continuity63 import source
from fitA63 import language
from fitY63 import load as previous,fit as conditional
from collections import Counter
import lean63 as lean,resolve63 as res,control63 as rt
import proof63 as proof
PLAN='57ced79bef78c8d742e0d15607a3dbd3d0c5d3a750ca8d2bf80903e6f628ae81'
STAGE='AC'
SHAPE=(4,4,2,9,4,2)
CUTS=range(200,401,25)
MENU=list(itertools.product(range(4),range(4),(0,2),CUTS,range(4),range(2)))
# h in {0,1,2,3} stores twice the standard error multiplier k.
DIAG=[MENU.index((0,0,2,400,h,0)) for h in range(4)]
assert len(MENU)==2304
ANCHOR=(725000,700000,700000,700000)
STORE=RUN/STAGE
FOLDER=STORE/'models'
def load(key):
    obj=unpack(FOLDER/(key+'.z'))
    assert digest(obj)==read(FOLDER/(key+'.json'))['model']
    return obj
def prepare(g):
    events=[proof.statements(r['model_output'],r['document_text']) for r in g]
    assert digest(events)==read(RUN/'AA/training.json')['events']
    rows=[]
    for e,r in zip(events,g,strict=True):
        a=r['model_output']
        blocks=list(lean.prepare(a,r['document_text']))
        parts=res.slices(e,[b['bounds'] for b,_ in blocks])
        assert len(blocks)==1
        rows.append([(a,b,x,u) for (b,x),u in zip(blocks,parts,strict=True)])
    return rows
def inner(tr,scored,g,docs,ids):
    assert not set(ids[i] for i in tr)&set(ids[i] for i in scored)
    lm=[row for i in tr for _,b,_,_ in docs[i] for row in b['lm']]
    theta,meta=language(lm)
    model,stats=conditional(g,docs,tr,theta)
    layers=[rt.sample(*docs[i][0],model)[0] for i in scored]
    info=dict(fit=digest(tr),m=len(tr),scored=digest(scored),n=len(scored),intersection=0,
             model=digest(model),theta=digest(theta),result=digest(layers),stats=stats,summary=meta)
    return layers,info
def inner_oof(ix,part,g,docs,ids):
    records={}
    meta=[]
    for k in sorted({part[i] for i in ix}):
        tr=[i for i in ix if part[i]!=k]
        scored=[i for i in ix if part[i]==k]
        values,info=inner(tr,scored,g,docs,ids)
        assert jbytes((values,info))==jbytes(inner(tr,scored,g,docs,ids))
        records.update(zip(scored,values,strict=True))
        meta.append(dict(info,repeat=True))
    assert set(records)==set(ix) and len(meta) in (3,5)
    return [records[i] for i in ix],meta
def within(F,D,S,J,cap,h):
    F,D,S,J,cap,h=map(int,(F,D,S,J,cap,h))
    if not D:return True
    gap=D*cap-1000*F
    return gap>=0 and (J<2 or 4*(J-1)*D*D*gap*gap>=h*h*1000000*J*S)

def sweep(rates,off,on,group):
    ctr=off.sum(0,dtype=np.int64)
    J=int(max(group))+1
    a=off[:,[13,17,21]].copy().astype(np.int64)
    d=a+off[:,[15,19,23]]
    assert np.array_equal(d,on[:,[13,17,21]]+on[:,[15,19,23]])
    fp=np.zeros((J,3),dtype=np.int64)
    neg=np.zeros_like(fp)
    np.add.at(fp,group,a)
    np.add.at(neg,group,d)
    total=neg.sum(0)
    assert J*(int(neg.max())*int(total.max()))**2<2**63
    delta=on-off
    order=sorted(range(len(rates)),key=lambda i:-rates[i])
    checks=[]
    def add(t):
        F=fp.sum(0)
        assert np.array_equal(F,ctr[[13,17,21]])
        gap=fp*total[None,:]-neg*F[None,:]
        S=(gap*gap).sum(0)
        assert (S>=0).all()
        info=[(int(f),int(d),int(s),J) for f,d,s in zip(F,total,S)]
        checks.append((2*t,tuple(int(z) for z in ctr),info))
    add(rates[order[0]]+1)
    for n,i in enumerate(order):
        ctr+=delta[i]
        fp[group[i]]+=delta[i,[13,17,21]]
        if n==len(order)-1 or rates[order[n+1]]!=rates[i]:add(rates[i])
    assert np.array_equal(ctr,on.sum(0))
    return checks
def choose(checks):
    choices={}
    for threshold,values,cluster in reversed(checks):
        for h in range(4):
            if (400,h) in choices and all((c,h) in choices for c in CUTS):continue
            for cap in reversed(CUTS):
                if (cap,h) in choices:continue
                if not all(within(*level,cap,h) for level in cluster):break
                choices[cap,h]=threshold
        if len(choices)==len(CUTS)*4:break
    return choices
def calibrate(rows,states,group):
    limits={}
    reports={}
    inspected=0
    predictions=[dict() for s in states]
    for form,policy in itertools.product(range(4),(0,2)):
        def actions(active):
            out=[]
            matrix=[]
            for i,(row,sig) in enumerate(zip(rows,states,strict=True)):
                y=rt.action(sig,form,policy,active)
                out.append(y)
                if y not in predictions[i]:predictions[i][y]=contribution(row,y)
                matrix.append(predictions[i][y])
            return out,np.array(matrix,dtype=np.int64)
        off,first=actions(False)
        on,second=actions(True)
        for j in range(4):
            rates=[v[2][j] for v in states]
            checks=sweep(rates,first,second,group)
            picked=choose(checks)
            choices={}
            results={}
            fail=[]
            for cap,h,mode in itertools.product(CUTS,range(4),range(2)):
                k=rt.key((j,form,policy,cap,h,mode))
                if (cap,h) not in picked:fail.append(k)
                t=picked.get((cap,h),checks[0][0])
                threshold=t if not mode else t//2+ANCHOR[j]
                limits[k]=threshold
                choices[k]=threshold
                if str(threshold) in results:continue
                selected=next((v for v in reversed(checks) if v[0]>=threshold),checks[0])
                _,counters,stats=selected
                seq=[mockup(y if 2*z>=threshold else x) for x,y,z in zip(off,on,rates,strict=True)]
                exact=total25(evaluate(rows,seq))
                assert tuple(exact)==counters,(j,threshold,selected[0])
                inspected+=1
                results[str(threshold)]=dict(total=counters,statistics=stats)
            for cap,h in picked:
                info=results[str(picked[cap,h])]['statistics']
                assert all(within(*v,cap,h) for v in info)
            reports[rt.key((j,form,policy))]=dict(choices=choices,failed=fail,active=results,grid=digest(checks))
    assert {rt.key(r) for r in MENU}==set(limits)
    return limits,dict(checked=inspected,detail=reports)
def train(key,ix,part,ids,g,docs):
    index={n:j for j,n in enumerate(sorted({ids[i] for i in ix}))}
    group=np.array([index[ids[i]] for i in ix],dtype=np.int32)
    states,parts=inner_oof(ix,part,g,docs,ids)
    rows=[g[i] for i in ix]
    limits,report=calibrate(rows,states,group)
    limits2,report2=calibrate(rows,states,group)
    assert jbytes((limits,report))==jbytes((limits2,report2))
    model=dict(previous(key),limit=limits)
    rec=dict(A=digest(ix),folds=parts,samples=len(ix),components=len(index),model=digest(model),
        inner=digest(states),limits=digest(limits),checks=report['checked'],report=digest(report))
    return model,rec,report

def estimate(key,ix,part,ids,g,docs):
    p=FOLDER/(key+'.json')
    if p.is_file():
        record=read(p)
        assert digest(ix)==record['A'] and digest(unpack(p.with_suffix('.details')))==record['report']
        return load(key),record
    model,record,details=train(key,ix,part,ids,g,docs)
    p.parent.mkdir(exist_ok=True)
    for path,value in [(p.with_suffix('.z'),model),(p.with_suffix('.details'),details)]:
        if not path.exists():pack(path,value)
        assert jbytes(unpack(path))==jbytes(value)
    lock(p,record)
    assert jbytes(model)==jbytes(load(key))
    return model,record
def coords(pred,x):
    observations,key=pred
    return sum((rt.decide(a,params[key],x) for a in observations),())
def row_grid(memo,pred):
    encode,mat=memo
    observations,key=pred
    model=params[key]
    if len(observations)==1:
        v=observations[0]
        codes=np.empty(SHAPE,dtype=np.int32)
        for f,p in itertools.product(range(4),range(2)):
            off=encode(rt.action(v,f,2*p,False));on=encode(rt.action(v,f,2*p,True))
            codes[:,f,p]=np.where(2*np.asarray(v[2])[:,None,None,None]>=compiled[key][:,f,p],on,off)
        return mat()[codes.ravel()]
    return mat()[np.asarray([encode(coords(pred,x)) for x in MENU])]
params={};compiled={}
def run():
    assert plan(STAGE)==PLAN
    stage_start(STAGE,['fitAC63.py','control63.py','proof63.py','fitY63.py','dual63.py','reach63.py','residual63.py',
        'resolve63.py','scope63.py','facts63.py','lean63.py','density63.py','monotone63.py','ground63.py',
        'fitA63.py','continuity63.py','factory63.py'],MENU,DIAG)
    assert sha(RUN/'Y/training.json')==read(RUN/'Y/lock.json')['training']
    assert sha(RUN/'AA/training.json')==read(RUN/'AA/lock.json')['training']
    g,v,t,splits,groups,rec=source()
    ids={i:j for j,cluster in enumerate(groups) for i in cluster}
    docs=prepare(g)
    folder=RUN/STAGE
    training={}
    data={s:{u:[None]*len(g) for u in ('C','T')} for s in splits}
    for s,part in splits.items():
        for k in range(5):
            ix,c,t=role(part,k)
            key=s+str(k)
            model,info=estimate(key,ix,part,ids,g,docs)
            params[key]=model
            compiled[key]=np.asarray([model['limit'][rt.key(x)] for x in MENU]).reshape(SHAPE)
            info=dict(info,repeat=True)
            for side,indices in [('C',c),('T',t)]:
                for i in indices:data[s][side][i]=([rt.sample(*x,model)[0] for x in docs[i]],key)
                info[side]=digest([data[s][side][i] for i in indices])
            training[key]=info
            print(STAGE,key,info['checks'],info['model'][:16],now(),flush=True)
    pack(folder/'signals.z',data)
    lock(folder/'training.json',dict(utc=now(),schemes=rec['schemes'],training=training,
        predecessor=sha(RUN/'Y/training.json'),signals=digest(data)))
    arrays={}
    for s,f in splits.items():
        counts_matrix=np.zeros((5,len(MENU),25),dtype=np.int32)
        for i,r in enumerate(g):
            pred=data[s]['C'][i]
            grid=row_grid(table(r),pred)
            if i in (0,115,315):
                known={}
                for idx,x in enumerate(MENU):
                    z=coords(pred,x)
                    if z not in known:known[z]=contribution(r,z)
                    assert known[z]==tuple(grid[idx])
            counts_matrix[(f[i]-1)%5]+=grid
        arrays[s]=counts_matrix
    chosen=freeze_grid(STAGE,arrays,MENU,DIAG,True)
    def predict(s,side,n,x):return coords(data[s][side][n],x)
    evaluate_fold(STAGE,g,splits,MENU,arrays,predict,chosen)
    for key in ('full','repeat'):estimate(key,list(range(len(g))),splits['v7'],ids,g,docs)
    assert jbytes(load('full'))==jbytes(load('repeat'))
    assert read(folder/'models/full.json')==read(folder/'models/repeat.json')
    lock(folder/'full.json',dict(utc=now(),model=digest(load('full')),repeat=True,parent=sha(RUN/'Y/full.json')))
    print(STAGE,'complete',digest(load('full')),now(),flush=True)

if __name__=='__main__':run()
