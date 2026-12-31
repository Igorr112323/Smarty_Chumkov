"""Learn the change from a boundary replacement, using independent inner predictions."""
import numpy as np
from ridge import borders65 as feat
def pieces(rows):
    for x,y,weight in rows:
        a,b=np.array(x,np.float64),np.array(y,np.float64)
        assert a.shape==(len(a),91) and b.shape==(len(a),3) and 1<=len(a)<=32
        assert np.isfinite(a).all() and np.isfinite(b).all() and weight>0.
        yield a-a.mean(0),b-b.mean(0),np.full(len(a),float(weight)/len(a))
def delta_check(t):
    x=np.array(t,dtype=np.float64)
    v=np.sum(x*x,axis=0)/len(x)
    w=np.sum((x[:,None]-x[None,:])**2,axis=(0,1))/(2*len(x)**2)
    assert np.max(np.abs(v-w))<1.e-9
    return float(np.max(np.abs(v-w)))
def solve(rows):
    a,b,w=tuple(zip(*pieces(rows),strict=True))
    gap=max(map(delta_check,b))
    x,y,weights=map(np.concatenate,(a,b,w))
    assert abs(weights.sum()-sum(float(t[2])for t in rows))<1.e-7
    norm=1./np.maximum(.05,np.sqrt(np.average(x*x,axis=0,weights=weights)))
    design=np.clip(x*norm,-4.,4.)
    mat=design.T*weights
    gram=mat@design
    rhs=mat@y
    q=1000000
    def pack(array):return np.rint(q*array).astype(np.int64).tolist()
    model=dict(scale=q,norm=pack(norm),coefs=[])
    logs=[];outputs=[]
    for lam in (4.,32.):
        coef=np.linalg.solve(gram+np.eye(91)*lam,rhs)
        pred=design@coef
        grad=mat@(pred-y)+coef*lam
        assert np.isfinite(coef).all() and np.max(np.abs(grad))<1.e-6
        loss=(weights@((pred-y)**2)+lam*np.sum(coef*coef,axis=0))/2.
        assert np.all(loss<=weights@(y*y)/2.+1.e-7)
        logs.append(dict(penalty=lam,loss=loss.tolist(),gradient=float(abs(grad).max())))
        model['coefs'].append(pack(coef.T))
        outputs.append(pred)
    offset=0
    errors=[0.,0.];raw_err=[0.,0.]
    for x0,y0,m in rows:
        n=len(x0)
        pred=feat.infer(x0,model)
        for i,k in enumerate(pred):
            d=outputs[i][offset:offset+n]-np.array(k)
            raw_err[i]=max(raw_err[i],float(np.max(abs(d))))
            errors[i]=max(errors[i],float(np.max(np.ptp(d,axis=0))))
        offset+=n
    assert offset==len(design) and max(errors+raw_err)<2.e-4
    for r,e,base in zip(logs,errors,raw_err,strict=True):
        r.update(error=e,raw_error=base)
    return model,dict(n=len(rows),spans=offset,mass=float(weights.sum()),fits=logs,loss_check=gap,
                     effective=[int(np.count_nonzero(np.ptp(z,axis=0)))for z in b].count(3),
                     varying=[sum(int(np.ptp(z[:,k])>0.)for z in b)for k in range(3)])
