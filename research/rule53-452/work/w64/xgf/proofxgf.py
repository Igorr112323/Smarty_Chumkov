"""Independent finite-state reference on synthetic logits and arbitrary counts."""
from pathlib import Path
import sys,math,json,random
D=Path(__file__).resolve().parent
assert __debug__ and sys.flags.no_site and sys.flags.isolated and sys.dont_write_bytecode
sys.path.insert(0,str(D/'core'))
from spanver import xgf64 as rt
assert Path(rt.__file__).resolve()==D/'core/spanver/xgf64.py'

def enumerate_sets(edges,start=0):
    yield ()
    for i,(a,b) in enumerate(edges):
        if a>=start:
            for rest in enumerate_sets(edges,b):yield (i,)+rest
def check():
    error=0.;states=0;posteriors=0;schedules=0;matching=0
    for m in range(1,11):
        edges=[(a,b) for b in range(1,m+1) for a in range(b)]
        allsets=[s for s in enumerate_sets(edges) if s]
        whole=edges.index((0,m))
        assert len(allsets)==len(set(allsets))
        states+=len(allsets)
        counts=[0]*(m+1)
        for row in allsets:counts[0 if row==(whole,) else len(row)]+=1
        assert counts[0]==1
        for k in range(1,m+1):assert counts[k]==math.comb(m+k,2*k)-int(k==1)
        for j,(amplitude,offset,extra) in enumerate([(0.,0.,0.),(1.2,-1.,1.25),(11.,1.,0.),(240.,0.,1.25)]):
            z=[math.sin((.27+q)*(j+.69))*amplitude for q in range(len(edges))]
            scores=[]
            for row in allsets:
                k=len(row)
                if row==(whole,):scores.append(z[whole]+offset)
                else:scores.append(math.fsum(z[i] for i in row)-math.log(counts[k])+(k-1)*(extra-math.log(4.)))
            maximum=max(scores)
            weights=[math.exp(q-maximum) for q in scores]
            denom=math.fsum(weights)
            marginal=[0.]*len(edges);prob=[0.]*(m+1)
            for row,w in zip(allsets,weights):
                mass=w/denom
                for q in row:marginal[q]+=mass
                prob[0 if row==(whole,) else len(row)]+=mass
            values,logz,pk=rt.posterior(m,z,rt.forward(m,z),offset,extra)
            error=max(error,abs(maximum+math.log(denom)-logz),max(abs(x-y) for x,y in zip(marginal,values)),max(abs(x-y) for x,y in zip(prob,pk)))
            posteriors+=1
        r=random.Random(64103+m)
        for j in range(10):
            keep=[i for i,_ in enumerate(edges) if j==0 or r.random()>.27 or i==whole]
            positions=[(*edges[i],i) for i in keep]
            mapping={i:k+1 for k,i in enumerate(keep)}
            scores=[(0 if j==0 else -1 if j==1 else r.randint(-4,5)) for i in keep]
            candidates=[tuple(mapping[i] for i in s) for s in allsets if all(i in mapping for i in s)]
            for single in (True,False):
                allowed=[s for s in candidates if not single or len(s)==1]
                key=lambda s:(-sum(scores[q-1] for q in s),len(s),s)
                result=min(allowed,key=key)
                expected=(-key(result)[0],result)
                assert rt.schedule(m,positions,scores,single)==expected
                schedules+=1
        if m<=5:
            # Positive gaps rule out double allocation of a strict match at 1/2.
            for a in allsets:
                for b in allsets:
                    pairs=[]
                    for i in a:
                        x,y=edges[i];x*=3;y=3*y-2
                        for j in b:
                            u,v=edges[j];u*=3;v=3*v-2
                            if 2*(min(v,y)+1-max(u,x))>=max(v,y)+1-min(u,x):pairs.append((i,j))
                    assert len({i for i,j in pairs})==len(pairs)==len({j for i,j in pairs})
                    matching+=1
    assert error<1.e-8
    return dict(python=sys.version.split()[0],support=states,posteriors=posteriors,maximum_error=error,schedules=schedules,
                matching_examples=matching,site_packages=False)
if __name__=='__main__':print(json.dumps(check()))
