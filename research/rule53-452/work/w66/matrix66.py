"""Exact counter tensors on C and frozen assessment on train. No thresholds from T."""
from learn66 import *
from fractions import Fraction as Fr
def rowgrid(pair,rows,reference,heads,rowno):
    entries={};audit=m.independent.evidence(pair)
    def measure(key):
        if key not in entries:
            stats=tuple(m.contribution(pair,key))
            assert stats==audit(key)and len(stats)==25
            entries[key]=stats
        return entries[key]
    def item(result):return measure(m.independent.tos(result))
    exact=is_literal(pair)
    original={b:item(reference[b])for b in AN}
    out=[original[b]for b in AN]
    empty=measure(())
    a=rows[0]
    if not a:
        out.extend(original[x[2]]for x in MENU[2:])
    else:
        cs={b:loc.cover(a,reference[b])for b in AN}
        keep={b:loc.protect(reference[b],exact)for b in AN}
        bounds=tuple((l,r)for l,r,_,_ in a[1:])
        whole=measure(((bounds[0][0],bounds[-1][1]),))
        for ch in ALPH:
            features=loc.vector(data(rows,ch),neural(ch))
            for lam in LAM:
                scores=loc.predict(heads[model_key(ch,lam)],features)
                for src in AN:
                    if keep[src]:
                        out.extend([original[src]]*(len(B)*len(T)*len(W)*len(J)))
                        continue
                    for b in B:
                        p,w,v=loc.point(scores,b,cs[src],bool(reference[src]))
                        modes=[]
                        for j in J:
                            runs=loc.focus(v,j,bool(reference[src]))
                            if runs is None:modes.append(original[src]);continue
                            modes.append(measure(tuple((bounds[i][0],bounds[end][1])for i,end in runs)))
                        for t in T:
                            if p<t:out.extend([empty]*12);continue
                            for h in W:
                                out.extend([whole]*4 if len(v)==1 or w>=h else modes)
    assert len(out)==N
    pos={0,1,2,N-1}
    for offset in (2,722,1442,2162):
        pos.update(offset+((rowno*233+r*109)%720)for r in (0,1))
    for i in pos:
        if i>=N:continue
        actual=piece(rows,reference,exact,MENU[i],heads)
        assert item(m.stable(actual,pair['model_output']))==out[i],i
    return np.array(out,dtype=np.int32),len(entries)
def grid(g,pairs,known,weights,folds,s):
    out=np.zeros((5,N,25),dtype=np.int64)
    count=0
    for i,r in enumerate(g):
        k=idx(folds[s][i],'C')
        observations,n=rowgrid(r,pairs[i],records(pairs,known,i),weights[safe_idx(s,k)],i)
        out[k]+=observations
        count+=n
        if (i+1)%200==0:print(s,'C rows',i+1,now(),flush=True)
    old=rb.check()
    for j in (0,1):assert out[:,j,:].tolist()==old[CODE[1+j]][s+'.C']['folds']
    assert int(out.min())>=0 and int(out.max())<2**31
    return out,dict(direct=count,logical=len(g)*N)
def token_order(v,i):
    f=m.scores(m.unvec(v));value,fpr=f[1],f[3]
    if fpr<=Fr(2,5):return (True,value,fpr<=Fr(7,20),-i)
    return (False,-fpr,value,-i)
def choose(grids):
    sums=[grids[s].sum(axis=0,dtype=np.int64)for s in SC]
    keys=[m.priority([a[i]for a in sums],i)for i in range(N)]
    order=sorted(range(N),key=keys.__getitem__,reverse=True)
    ranks=[dict(i=i,rank=m.serialrank(keys[i]))for i in order]
    fixed={pool:max(values,key=keys.__getitem__)for pool,values in POOLS.items()}
    nested={s:{pool:[]for pool in [*POOLS,'token11']}for s in SC}
    for s in SC:
        for k in range(5):
            vals=grids[s][k]
            local=[m.priority([v],i)for i,v in enumerate(vals)]
            for pool,indices in POOLS.items():nested[s][pool].append(max(indices,key=local.__getitem__))
            nested[s]['token11'].append(max(range(N),key=lambda i:token_order(vals[i],i)))
    return ranks,fixed,nested
def cases(dec,s):
    per={'raw':[-1]*5,'rule53':[0]*5,'rule53-vessel-2':[1]*5}
    per.update({'fixed-'+n:[i]*5 for n,i in dec['fixed'].items()})
    per.update({'nested-'+n:v for n,v in dec['nested'][s].items()})
    return per
def apply_cases(dec,g,pairs,known,weights,folds,s,part,grid=None,matrices=False):
    config=cases(dec,s)
    pred={name:[]for name in config}
    verified=0
    for i,pair in enumerate(g):
        a=pair['model_output'];ref=records(pairs,known,i)
        k=idx(folds[s][i],part);exact=is_literal(pair)
        heads=weights[safe_idx(s,k)]
        memo={-1:known[CODE[0]][i]}
        for name,indices in config.items():
            j=indices[k]
            if j not in memo:
                outputs=piece(pairs[i],ref,exact,MENU[j],heads)
                memo[j]=m.stable(outputs,a)
                if j in (dec['fixed']['portable'],dec['nested'][s]['portable'][k]):
                    portable_check(pair,ref,MENU[j],heads,outputs);verified+=1
            pred[name].append(memo[j])
    reports={};summary={};matrix={};old=rb.check()
    for name,items in pred.items():
        if name=='raw':reports[name]=old[CODE[0]][s+'.'+part]
        else:
            key=tuple(config[name])
            if key not in summary:summary[key]=m.block(g,items,folds,s,part)
            reports[name]=summary[key]
        got=reports[name]
        if name in ('rule53','rule53-vessel-2'):assert got==old[CODE[1+config[name][0]]][s+'.'+part]
        if grid is not None and name!='raw':
            assert part=='C'
            for k,j in enumerate(config[name]):assert got['folds'][k]==grid[k,j].tolist(),(s,k,j,name)
        if matrices:
            assert part=='T'
            q=m.independent.matrix(g,items)
            assert m.digest(q)==got['observations']and list(m.independent.total(q))==got['total']
            matrix[name]=[list(map(int,x))for x in q]
    assert verified>=len(g)and len(reports)==16
    return reports,verified,matrix
def intervals(matrix,groups,base):
    pin(U/'uncertainty/interval65.py','4b11a7e4fa87216b418fc6a250c71c081465845b205290ce93262f06785cd5e3')
    from uncertainty import interval65 as ci
    assert Path(ci.__file__)==U/'uncertainty/interval65.py'
    summary=ci.compute(matrix,[list(map(int,v))for v in groups],base=base)
    assert summary['group_count']==533 and all(summary['checks'].values())
    return summary
