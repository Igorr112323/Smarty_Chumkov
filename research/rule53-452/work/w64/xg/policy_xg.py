"""XG 64. Exact derivatives through micro confusion matrices on training folds only."""
import hashlib,itertools,math
import numpy as np
from scipy.special import expit
from scipy.optimize import minimize
from common63 import contribution,digest
import xg64 as rt

STYLES=('joint','uniform','unpaired','no_long','control')
PARAMS=((1,.15,1,.34),(0,.15,1,.34),(1,0.,1,.34),(1,.15,1,0.),(0,.15,0,0.))
REGULARIZERS=((0.,.03),(0.,.30),(1.,.03),(1.,.30))
DT=np.float64

def mask_of(block):
    units=block[0]['bounds']
    states=block[2]
    clean=tuple((u[2],u[3]) for u,v in zip(units,states,strict=True) if v[6])
    strong=tuple((u[2],u[3]) for u,v in zip(units,states,strict=True) if v[7])
    assert all(not(v[6] and v[7]) for v in states)
    assert all(not u[4] or v[6] for u,v in zip(units,states))
    return clean,strong,len(units)-len(clean)-len(strong)

def check_prediction(spans,flags):
    clean,strong,_=flags
    assert all(y<a or b<x for x,y in spans for a,b in clean)
    assert all(any(x<=a and b<=y for x,y in spans) for a,b in strong)
    assert all(x<=y for x,y in spans)
    assert all(s[1]<t[0] for s,t in zip(spans,spans[1:]))

def inventory(masks):
    c,s,a=zip(*masks)
    return dict(rows=len(masks),units=dict(clean=sum(map(len,c)),strong=sum(map(len,s)),ordinary=sum(a)),
                with_clean=sum(map(bool,c)),with_strong=sum(map(bool,s)),ordinary_only=sum(not x and not y for x,y in zip(c,s)),
                mixed=sum(bool(x and y) for x,y in zip(c,s)),violations=0)

def synthetic():
    examined=actions=required=0
    for length in range(1,6):
        for flags in itertools.product(range(3),repeat=length):
            sample=dict(bounds=[(j,j+1,j,j,k==1) for j,k in enumerate(flags)],
                        coords=[(j,j) for j in range(length)])
            states=[(0,0,0,0,0,0,k==1,k==2) for k in flags]
            units=[(.5,k==1,k==2) for k in flags]
            masks=mask_of((sample,None,states))
            candidates,force=rt._propose(' '*length,sample,units)
            assert force==bool(masks[1])
            assert bool(candidates)==any(k!=1 for k in flags)
            for intervals in candidates:
                check_prediction([(x,y-1) for x,y in intervals],masks)
                actions+=1
            if candidates:
                first={v for x,y in candidates[0] for v in range(x,y)}
                assert first=={j for j,k in enumerate(flags) if k!=1}
            if not force:check_prediction((),masks)
            examined+=1
            required+=force
    assert examined==363
    return dict(sequences=examined,actions=actions,with_obligation=required,violations=0)

def norm(rows,weights):
    matrix=np.asarray(rows,DT)/4096.
    w=np.asarray(weights,DT)
    mu=np.average(matrix,axis=0,weights=w)
    inverse=1./np.maximum(.05,np.sqrt(np.average((matrix-mu)**2,axis=0,weights=w)))
    return [mu.tolist(),inverse.tolist()]

def individual(row,j):
    t,p,m=row[j:j+3]
    den=2*t+p+m
    return (2*t)/den if den else 0.

def pair_terms(offset,rewards):
    if len(rewards)<2:return []
    out=[(offset+i,offset+j,a-b) for i,a in enumerate(rewards) for j,b in enumerate(rewards) if a>b]
    w=math.fsum(z for _,_,z in out)
    return [(i,j,x/w) for i,j,x in out]

class Problem:
    """Derivatives of ratios use actual evaluator contributions and their denominators."""
    def __init__(self,g,idx,values,groups_weight):
        glob=[];local=[];wg=[];wl=[];row=[]
        prior=[];fixed=[];forced=[];pairs=[];npaired=0
        absent=[];pred=[]
        for ii,i in enumerate(idx):
            gx,actions,h,bypass,n,_=values[i]
            glob.append(gx)
            prior.append(h)
            wg.append(groups_weight[i])
            forced.append(bypass)
            absent.append(tuple(map(int,contribution(g[i],()))))
            utilities=[]
            offset=len(local)
            for spans,b,xx in actions:
                local.append(xx)
                wl.append(groups_weight[i]/len(actions))
                row.append(ii)
                fixed.append(rt.region64(b,n,len(spans)))
                v=tuple(map(int,contribution(g[i],spans)))
                pred.append(v)
                utilities.append(.2*individual(v,0)+.4*individual(v,8)+.4*individual(v,12))
            pairs_i=pair_terms(offset,utilities)
            if pairs_i:
                npaired+=1
                pairs.extend(pairs_i)
        assert npaired>0 and len(row)>0
        self.n=len(idx)
        self.m=len(row)
        self.scales=[norm(glob,wg),norm(local,wl)]
        self.x=np.asarray([rt.standardize64(x,self.scales[0]) for x in glob],DT)/4096.
        self.z=np.asarray([rt.standardize64(x,self.scales[1]) for x in local],DT)/4096.
        self.G=self.x.shape[1]
        self.A=self.z.shape[1]
        self.parameters=self.G+self.A+1
        self.prior=prior
        self.fixed=np.asarray(fixed,DT)
        self.rows=np.asarray(row,np.int64)
        self.strong=np.asarray(forced,bool)
        self.empty=np.bincount(self.rows,minlength=self.n)==0
        assert not np.any(self.empty & self.strong)
        self.train_gate=~(self.empty|self.strong)
        assert np.sum(self.train_gate)>0
        self.global_target=np.asarray(absent,DT)[:,18]
        assert np.array_equal(self.global_target,np.asarray([bool(g[i]['spans']) for i in idx],DT))
        self.base=np.sum(np.asarray(absent,DT),axis=0)
        self.delta=np.asarray(pred,DT)-np.asarray(absent,DT)[self.rows]
        assert self.base.shape==(25,) and self.base[15]>0
        self.long=np.maximum(0.,np.asarray(pred,DT)[:,13]-38.)/self.base[15]
        self.better,self.worse,self.pair_weight=map(np.asarray,zip(*pairs))
        self.pair_weight=self.pair_weight/npaired
        assert abs(np.sum(self.pair_weight)-1.)<1e-11
        self.report=dict(dims=[self.G,self.A],actions=self.m,pairs=len(pairs),
                         paired_rows=npaired,training=self.n,eligible=int(self.train_gate.sum()),
                         scales=digest(self.scales),targets=digest([absent,pred]),
                         inputs=hashlib.sha256(self.x.tobytes()+self.z.tobytes()+self.rows.tobytes()).hexdigest())
        self.bias={alpha:np.array([rt.prior64(h,alpha) for h in prior],DT) for alpha,_ in REGULARIZERS}

    @staticmethod
    def ratios(tot,I):
        values=np.zeros(8,DT)
        jac=np.zeros((8,25),DT)
        for i in range(5):
            o=4*i
            t,p,m=tot[o:o+3]
            den=2*t+p+m
            assert den>0.
            value=2*t/den
            values[i]=value
            jac[i,o:o+3]=((2.-2.*value)/den,-value/den,-value/den)
        for i,o in enumerate((12,16,20),5):
            den=tot[o+1]+tot[o+3]
            assert den>0.
            value=tot[o+1]/den
            values[i]=value
            jac[i,o+1]=(1.-value)/den
            jac[i,o+3]=-value/den
        coeff=-np.array([.20,.08,.18+.20*I,.24,.18+.20*I,-.10,-.10,-.02])
        loss=coeff@values
        signs=np.array([1.,1.,1.,-1.,-1.,-1.])
        for indices,limits,weights in (
                ([0,3,4,5,6,7],[.5,.5,.5,.4,.4,.4],np.full(6,.24)),
                ([2,3,4,5,6,7],[.55,.58,.65,.35,.3,.2],np.array([.20+.24*I,.20,.20+.24*I,.20,.20,.20]))):
            margins=(values[indices]-np.asarray(limits))*signs
            loss+=weights@np.logaddexp(0.,-25.*margins)/25.
            coeff[indices]-=weights*expit(-25.*margins)*signs
        return loss,coeff@jac

    def logits(self,beta,alpha):
        return self.bias[alpha]+beta[0]+self.x@beta[1:self.G+1],self.fixed+self.z@beta[self.G+1:]

    def objective(self,beta,params,alpha,reg):
        I,a,c,d=params
        raw,z=self.logits(beta,alpha)
        p=expit(raw)
        p[self.strong]=1.
        p[self.empty]=0.
        rr=self.rows
        top=np.full(self.n,-np.inf)
        np.maximum.at(top,rr,z)
        unnorm=np.exp(z-top[rr])
        q=unnorm/np.bincount(rr,unnorm,minlength=self.n)[rr]
        expected=self.base+(p[rr]*q)@self.delta
        base_loss,grad=self.ratios(expected,I)
        utility=c*(self.delta@grad)+d*self.long
        loss=c*base_loss+d*((p[rr]*q)@self.long)
        local_mean=np.bincount(rr,q*utility,minlength=self.n)
        gate_grad=local_mean*p*(1.-p)
        act_grad=p[rr]*q*(utility-local_mean[rr])
        mask=self.train_gate
        loss+=.26*np.mean(np.logaddexp(0.,raw[mask])-self.global_target[mask]*raw[mask])
        gate_grad[mask]+=.26*(p[mask]-self.global_target[mask])/mask.sum()
        ij,kl=self.better,self.worse
        gap=.5-z[ij]+z[kl]
        loss+=a*(self.pair_weight@np.logaddexp(0.,gap))
        pair_grad=a*self.pair_weight*expit(gap)
        act_grad+=np.bincount(kl,pair_grad,minlength=self.m)-np.bincount(ij,pair_grad,minlength=self.m)
        loss+=reg*.5*(beta[1:]@beta[1:])+.0025*beta[0]**2
        out=np.empty_like(beta)
        out[0]=gate_grad.sum()+.005*beta[0]
        out[1:self.G+1]=gate_grad@self.x
        out[self.G+1:]=act_grad@self.z
        out[1:]+=reg*beta[1:]
        assert math.isfinite(loss) and np.isfinite(out).all()
        return float(loss),out

    def check_gradient(self,args):
        k=np.arange(1,self.parameters+1,dtype=DT)
        where=.011*np.cos(.3*k)
        _,grad=self.objective(where,*args)
        errors=[]
        for direct in (np.sin(1.3*k),np.cos(.73*k)):
            h=direct/np.linalg.norm(direct)
            delta=1e-5*h
            v=(self.objective(where+delta,*args)[0]-self.objective(where-delta,*args)[0])/2e-5
            errors.append(float(abs(v-grad@h)))
        assert max(errors)<2e-6,errors
        return errors

    def encode(self,result,alpha):
        v=np.rint(1_000_000.*result).astype(np.int64).tolist()
        return [float(alpha),v[0],v[1:self.G+1],v[self.G+1:]]

    def fit(self):
        heads={};evidence={};comparison={}
        bounds=[(-8.,8.)]*self.parameters
        for ix,(style,spec) in enumerate(zip(STYLES,PARAMS,strict=True)):
            bucket=[]
            for j,(alpha,reg) in enumerate(REGULARIZERS):
                k=str(5*ix+j)
                args=spec,alpha,reg
                errors=self.check_gradient(args)
                result=minimize(self.objective,np.zeros(self.parameters,DT),args=args,jac=True,method='L-BFGS-B',
                                bounds=bounds,options=dict(maxiter=400,maxls=40,ftol=1e-11,gtol=1e-7))
                assert result.success and np.isfinite(result.x).all(),(style,j,result.message,result.nit)
                heads[k]=self.encode(result.x,alpha)
                comparison[k]=self.logits(result.x,alpha)
                bucket.append(result.x)
                evidence[k]=dict(style=style,alpha=alpha,reg=reg,ok=bool(result.success),gradient_errors=errors,
                               loss=float(result.fun),iterations=int(result.nit),calls=int(result.nfev),
                               message=str(result.message),sha=digest(heads[k]))
            key=str(ix*5+4)
            mean=np.mean(np.asarray(bucket,DT),axis=0)
            heads[key]=self.encode(mean,.5)
            comparison[key]=(np.array([rt.prior64(h,.5) for h in self.prior],DT)+mean[0]+self.x@mean[1:self.G+1],
                             self.fixed+self.z@mean[self.G+1:])
            evidence[key]=dict(style=style,mean=True,alpha=.5,sha=digest(heads[key]))
        assert len(heads)==25
        return heads,evidence,comparison

    def check_export(self,heads,reference):
        errors=np.zeros(2)
        gx=(self.x*4096.).astype(np.int64)
        ax=(self.z*4096.).astype(np.int64)
        prior=np.rint(1_000_000.*self.fixed).astype(np.int64)
        for key,(alpha,offset,beta,gamma) in heads.items():
            baseline=np.asarray([round(1_000_000.*rt.prior64(h,alpha)) for h in self.prior],np.int64)
            active=((baseline+offset)*4096+gx@np.asarray(beta,np.int64))/4_096_000_000.
            regions=(prior*4096+ax@np.asarray(gamma,np.int64))/4_096_000_000.
            ys,zs=reference[key]
            errors=np.maximum(errors,[np.max(np.abs(active-ys)),np.max(np.abs(regions-zs))])
        limit=.500001e-6*np.array([2+3*self.G,1+3*self.A])
        assert np.all(errors<limit)
        return dict(max_error=errors.tolist(),limits=limit.tolist(),heads_checked=len(heads))

def train(g,idx,values,weights):
    prob=Problem(g,idx,values,weights)
    heads,details,unrounded=prob.fit()
    exported=prob.check_export(heads,unrounded)
    return prob.scales,heads,dict(**prob.report,details=details,rounding=exported)
