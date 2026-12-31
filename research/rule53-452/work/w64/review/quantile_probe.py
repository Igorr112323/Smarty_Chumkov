"""Diagnose sensitivity of NumPy binary64 interpolation coordinates against exact ones.
No parameter selection or modification of the original gate or evaluator.
"""
from observed64 import *
def main():
    g,_,_,splits,groups,_=source_train()
    refs=['ref61-rule53','Q-18651']
    families=read(D/'round1b/input.json')['folders']
    cases=read(D/'round1b/recount.json')['methods']
    memo=[{} for _ in g]
    def vec(i,row):
        key=tuple(map(tuple,row))
        if key not in memo[i]:memo[i][key]=contribution(g[i],key)
        return memo[i][key]
    boot,sh=ci.resampling([[i] for i in range(len(g))],20261203,len(g))
    selected={}
    log=[];n=0
    for name,kind,coords,proof in entries(families):
        rows=coords['gkf.T']
        arr=np.array([vec(i,r) for i,r in enumerate(rows)],np.int64)
        assert arr.sum(0).tolist()==cases[name]['scopes']['gkf.T']['total']
        p=boot(arr)
        if name in refs:selected[name]=p
        for ref,target in [('direct',p)]+[(t,{k:ci.difference(x,y[k]) for k,x in p.items()}) for t,y in selected.items()]:
            for tag,x in target.items():
                a,b=x[1:].T
                ix=np.argsort(a/b,kind='stable')
                approx=np.quantile(a/b,[.025,.975],method='linear')
                for m,f in zip((1,39),approx):
                    n+=1
                    idx,r=divmod((ci.N-1)*m,40)
                    low,high=(F(int(a[ix[j]]),int(b[ix[j]])) for j in (idx,idx+1))
                    desired=(low*(40-r)+high*r)/40
                    pos=(ci.N-1)*(m/40.)
                    delta=pos-idx
                    predicted=float(low)+(float(high)-float(low))*delta if delta<.5 else float(high)-(float(high)-float(low))*(1.-delta)
                    assert predicted==f
                    if not np.isclose(f,float(desired),rtol=2e-15,atol=2e-15):
                        assert [low,high]==sorted(F(int(c),int(d)) for c,d in zip(a,b))[idx:idx+2]
                        log.append(dict(metric=tag,control=ref,method=name,q=str(F(m,40)),exact=str(desired),low=str(low),high=str(high),
                          pos=str(F((ci.N-1)*m,40)),binary_position=str(F(pos)),delta=str(F(delta)),numpy=float(f),abs=float(abs(f-float(desired)))))
    obs=dict(n=n,indices=sh,numpy_linear=log,identical_to_binary64_formula=n)
    print('Reproduced',n,'quantiles',len(log),'binary differences',log[:2],flush=True)
    write_json(D/'quantile-evidence.json',obs)
if __name__=='__main__':main()
