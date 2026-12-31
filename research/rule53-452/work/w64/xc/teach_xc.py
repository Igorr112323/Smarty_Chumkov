"""No persistent text. Outer and inner teacher learning each start on their own A."""
import hashlib,math
import numpy as np
from common63 import digest,contribution
import xc64 as rt
TEACHERS={'L':1,'B':2,'X':3}

def xysha(values):
    h=hashlib.sha256()
    for v in values:
        a=np.ascontiguousarray(v,dtype='<f8')
        h.update(str(a.shape).encode('ascii'))
        h.update(a.tobytes())
    return h.hexdigest()

def targets(g,index,actions):
    out={}
    for i in index:
        r=g[i]
        a=r['model_output']
        whole=contribution(r,((0,len(a)-1),))
        assert whole[8] in (0,1)
        n=whole[12]+whole[13]
        assert n==sum(whole[12:16])
        pair=(int(bool(r['spans'])),whole[12]/n,whole[8])
        branch=[]
        for coords,b in actions[i]:
            t=contribution(r,coords)
            assert t[12]+t[13]==b and t[8]+t[9]==len(coords)
            branch.append([t[0],t[1],t[8],t[12]/b])
        out[i]=pair,branch
    return out

def static(g,blocks,features):
    global_rows=[[] for _ in range(3)]
    regional_rows=[[] for _ in range(3)]
    offsets=[];actions=[];length=0
    for i,r in enumerate(g):
        data=rt.design64(r['model_output'],blocks[i],[0.]*10)
        options=[(z,b) for z,b,x in data[1]]
        actions.append(options)
        loc,channels=features[i]
        arrays=[matrix[1:] for matrix in channels]
        for group,matrix in enumerate(channels):
            global_rows[group].append(np.concatenate((matrix[0],matrix[1:].mean(0),
                                      matrix[1:].max(0)-matrix[1:].min(0))))
        offsets.append(np.arange(length,length+len(options),dtype=np.int64))
        length+=len(options)
        for spans,b in options:
            weights=np.array([sum(max(0,min(v,h)-max(u,l)+1) for l,h in spans) for u,v in loc],float)
            assert weights.sum()>0
            weights/=weights.sum()
            n=len(r['model_output'])
            geometry=[b/data[-2],len(spans),spans[0][0]/n,spans[-1][1]/n,math.log1p(b),
                      math.log1p(data[-2]),float(len(spans)==1),float(b==data[-2])]
            for group,matrix in enumerate(channels):
                part=weights@arrays[group]
                # Explicit geometry and fixed lexical context shared by all three teachers.
                region=np.concatenate((matrix[0],part,part-matrix[0],geometry if group==0 else []))
                regional_rows[group].append(region)
    return [np.asarray(x) for x in global_rows],[np.asarray(x) for x in regional_rows],offsets,actions

def kernel(x,b):
    dot=x@b.T
    dis=(x*x).sum(1)[:,None]+(b*b).sum(1)[None,:]-2.*dot
    return dot+np.exp(-np.maximum(dis,0.)/1.75)

def _normalize(features,ids,preproc):
    scaled=[np.clip((z[ids]-u)*s,-3.,3.)/fac
            for z,(u,s,fac) in zip(features,preproc,strict=True)]
    return np.column_stack(scaled)

def learn(features,ids,y,weights):
    w=np.asarray(weights,float)
    yy=np.asarray(y,float)
    assert len(ids)==len(w)==len(y) and np.min(w)>0.
    preproc=[]
    for raw in features:
        z=raw[ids]
        mu=np.average(z,axis=0,weights=w)
        dev=np.sqrt(np.average((z-mu)**2,axis=0,weights=w))
        preproc.append((mu,1./np.maximum(.03,dev),math.sqrt(len(features)*z.shape[1])))
    x=_normalize(features,ids,preproc)
    landmark=np.linspace(0,len(x)-1,min(len(x),128),dtype=np.int64)
    b=x[landmark]
    u=kernel(x,b)
    r=kernel(b,b)
    location=np.average(yy,axis=0,weights=w)
    a=u.T@(w[:,None]*u)+2.5*r+.00001*np.eye(len(b))
    v=u.T@(w[:,None]*(yy-location))
    coeff=np.linalg.solve(a,v)
    err=float(np.max(np.abs(a@coeff-v)))
    assert err<1.e-5 and np.isfinite(coeff).all()
    h=xysha([*(z for triplet in preproc for z in triplet),b,location,coeff])
    proof=dict(inputs=xysha((x,yy,w)),shape=x.shape,landmarks=len(b),parameters=h,normal_residual=err)
    return (preproc,b,location,coeff),proof

def predict(features,ix,model):
    preproc,b,location,coeff=model
    if not len(ix):return np.zeros((0,len(location)))
    x=_normalize(features,ix,preproc)
    estimates=location+kernel(x,b)@coeff
    assert np.isfinite(estimates).all()
    return estimates

def teach(kind,design,ids,labels,weights):
    col=TEACHERS[kind]
    pair,regional,offsets,_=design
    response=[labels[i][0] for i in ids]
    wp=[weights[i] for i in ids]
    model1,p1=learn(pair[:col],ids,response,wp)
    active=[i for i in ids if labels[i][0][0] and len(offsets[i])]
    ix=np.concatenate([offsets[i] for i in active])
    y=[target for i in active for target in labels[i][1]]
    wr=[weights[i]/len(offsets[i]) for i in active for _ in offsets[i]]
    model2,p2=learn(regional[:col],ix,y,wr)
    return (model1,model2),dict(kind=kind,train=digest(ids),n=len(ids),pair=p1,regional=p2)

def infer(kind,models,design,ix):
    col=TEACHERS[kind]
    pair,regional,offsets,actions=design
    response=predict(pair[:col],ix,models[0])
    loc=predict(regional[:col],np.concatenate([offsets[i] for i in ix]),models[1])
    row=0
    out={}
    for j,i in enumerate(ix):
        y=[]
        for coords,b in actions[i]:
            m=len(coords)
            c,f,u,t=map(float,loc[row])
            y.append([max(0.,c),max(0.,min(m,f)),max(0.,min(m,u)),max(0.,min(1.,t))])
            row+=1
        out[i]=(np.clip(response[j],0.,1.).tolist(),y)
    assert row==len(loc) and len(out)==len(ix)
    return out

def inner(design,idx,partition,labels,weights,groups):
    target={}
    proofs=[]
    for fold in sorted({partition[i] for i in idx}):
        ix=[i for i in idx if partition[i]!=fold]
        omit=[i for i in idx if partition[i]==fold]
        assert len(ix)+len(omit)==len(idx)
        assert not {groups[i] for i in ix}&{groups[i] for i in omit}
        model,receipt=teach('X',design,ix,{i:labels[i] for i in ix},weights)
        result=infer('X',model,design,omit)
        assert not set(result)&set(target)
        target.update(result)
        proofs.append(dict(fold=fold,omit=digest(omit),size=len(omit),intersection=0,
                           numeric=digest(result),fit=receipt))
    assert len(proofs)==(5 if len(idx)==551 else 3) and set(target)==set(idx)
    return target,proofs

def mix(x,y,amount):return [(1.-amount)*p+amount*q for p,q in zip(x,y,strict=True)]

def student(index,values,labels,soft,weights,boost):
    models={};proofs={}
    for delta,amount in enumerate(rt.BLENDS):
        px=[];py=[];pw=[];ax=[];ay=[];aw=[]
        for i in index:
            vec,actions=values[i][:2]
            px.append(vec)
            py.append(mix(labels[i][0],soft[i][0],amount))
            pw.append(weights[i])
            if labels[i][0][0]:
                for action,y,z in zip(actions,labels[i][1],soft[i][1],strict=True):
                    ax.append(action[2])
                    ay.append(mix(y,z,amount))
                    aw.append(weights[i]/len(actions))
        response,p1=boost(px,py,pw,64201)
        regional,p2=boost(ax,ay,aw,64301)
        models[str(delta)]=dict(response=response,action=regional)
        proofs[str(delta)]=dict(response=p1,action=p2,influence=amount)
    return models,proofs
