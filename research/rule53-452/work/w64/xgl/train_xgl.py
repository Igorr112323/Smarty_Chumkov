"""Only permitted A subsets can instantiate lexical tables or learner statistics."""
from guard import *
import base_xgl as base
gl=base.gl;rt=gl.j
LAMBDA=(.125,.375)
class Inputs:
    def __init__(self,g,prep,signals):
        self.obs=base.precalc(g,prep)
        self.signals=signals
        self.slots=[]
        for i,((blocks,_),vec) in enumerate(zip(prep,signals,strict=True)):
            assert len(blocks)==1
            b,words=blocks[0][0]
            items=[]
            for signal,w,q in zip(b['lm'],words,vec,strict=True):
                codes=tuple(sorted(set(rt.codes(w[0])))) if not signal[5] else ()
                assert q is None or (codes and not w[4] and len(q)==4 and 0<=q[0]<=65536
                                and all(type(x)==int and abs(x)<=131072 for x in q))
                items.append(codes)
            assert set(itertools.chain.from_iterable(items))==set(self.obs[i][1])
            self.slots.append(items)
def normalize(vec,weights):
    mean=math.fsum(x*w for x,w in zip(vec,weights,strict=True))
    var=math.fsum(w*(x-mean)**2 for x,w in zip(vec,weights,strict=True))
    scale=max(1./1024.,math.sqrt(var))
    return [min(3.,max(-3.,(x-mean)/scale)) for x in vec],[mean,scale]
def standardized(components,signals):
    pairs=[];mass=[];lookup=[];contributors=0
    for group in components.values():
        active=[(i,[j for j,q in enumerate(signals[i]) if q is not None]) for i in group]
        active=[row for row in active if row[1]]
        if not active:continue
        contributors+=1
        for i,observed in active:
            for j in observed:
                mass.append(1./(len(active)*len(observed)))
                pairs.append(signals[i][j]);lookup.append((i,j))
    if not pairs:return {},dict(points=0,contributors=0)
    weights=[w/contributors for w in mass]
    assert abs(math.fsum(weights)-1.)<1.e-12 and len(lookup)==len(set(lookup))
    raw=[[r[k]/65536. for r in pairs] for k in range(4)]
    params=[];columns=[]
    for col in raw:
        z,p=normalize(col,weights);columns.append(z);params.append(p)
    a,b,c,d=columns
    # The lexical control is fully determined by its own scalar and input eligibility.
    assert normalize([v[0]/65536. for v in pairs],weights)[0]==a
    mid=[.5*(t+u) for t,u in zip(c,d,strict=True)]
    def dot(v1,v2):return math.fsum(w*x*y for w,x,y in zip(weights,v1,v2,strict=True))
    x=.1+dot(a,a);y=.1+dot(b,b);cross=dot(a,b)
    r=dot(a,mid);s=dot(b,mid);det=x*y-cross*cross
    assert det>0.
    p=(r*y-s*cross)/det;q=(s*x-r*cross)/det
    assert max(abs(x*p+cross*q-r),abs(y*q+cross*p-s))<1.e-11
    residual=[t-p*l-q*u for l,u,t in zip(a,b,mid,strict=True)]
    for col in (mid,residual):
        z,pr=normalize(col,weights);columns.append(z);params.append(pr)
    final=dict(zip(lookup,zip(*columns,strict=True),strict=True))
    assert all(abs(v)<=3. for row in final.values() for v in row)
    return final,dict(points=len(lookup),parameters=params,contributors=contributors,regression=[p,q],
             signal=digest(list(final.values())),weights=digest(weights),observed=digest(lookup))
def make_tables(rows,ids,source,expected):
    """Rebuild all 13 tables without touching any observation outside rows."""
    by=collections.defaultdict(list)
    for i in rows:by[ids[i]].append(i)
    first,second=expected
    raw,checkproof=base.frequencies(rows,ids,source.obs)
    assert raw==expected
    info,stats=standardized(by,source.signals)
    assert all(i in rows for i,j in info)
    present=collections.Counter();hit=collections.Counter();seen=collections.Counter()
    amounts=collections.defaultdict(lambda:[0.]*6)
    for group in by.values():
        cell=collections.defaultdict(list);has_signal=set()
        for i in group:
            observed=collections.defaultdict(list)
            for j,keys in enumerate(source.slots[i]):
                q=info.get((i,j))
                for f in keys:
                    observed[f].append(q if q is not None else (0.,)*6)
                    if q is not None:has_signal.add(f)
            row=source.obs[i][1]
            assert set(observed)==set(row)
            for k,items in observed.items():
                cell[k].append((row[k],*(math.fsum(col)/len(items) for col in zip(*items,strict=True))))
        seen.update(has_signal)
        for k,values in cell.items():
            present[k]+=1
            hit[k]+=rt.avg([t[0] for t in values])
            for axis in range(6):amounts[k][axis]+=math.fsum(t[axis+1] for t in values)/len(values)
    r=checkproof['r'];maps=[[0]*rt.BINS for _ in range(12)]
    varied=sum(v>=5 for v in seen.values())
    for k in range(rt.BINS):
        den=present[k]
        assert den>=seen[k]
        if den<5:
            assert second[k]==0
            continue
        residual=hit[k]-den*r
        assert second[k]==round(64*residual/(den+8.))
        vec=amounts[k] if seen[k]>=5 else (0.,)*6
        for i,(axis,lev) in enumerate(gl.REGIMES[1:]):
            value=(residual-LAMBDA[lev]*vec[axis-1])/(den+8.)
            maps[i][k]=round(64.*max(-1.,min(1.,value)))
            if seen[k]<5:assert maps[i][k]==second[k]
    parallel=[(first,v) for v in maps]
    assert all(a is first and len(v)==4096 and all(-64<=b<=64 for b in v) for a,v in parallel)
    evidence=dict(ids=digest(rows),n=len(rows),components=len(by),norm=stats,all_keys=len(present),
       supported=varied,present=digest(sorted(present.items())),available=digest(sorted(seen.items())),
       r=r,first=digest(first),original=digest(expected),tables=[digest(t) for t in parallel],
       delta=[sum(x!=y for x,y in zip(v,second)) for v in maps])
    return parallel,evidence

class Capture:
    def __init__(self,idx,part,g,weights,ids,keys,inputs):
        base.OBS=inputs.obs
        self.parent=base.Capture(idx,part,g,weights,ids,keys)
        self.tables={};self.samples=[[] for _ in range(12)]
        self.audit=[]
        for k in sorted({part[i] for i in idx}):
            inside=[i for i in idx if part[i]!=k]
            excluded=[i for i in idx if part[i]==k]
            base.disjoint(inside,excluded,ids,keys)
            value,log=make_tables(inside,ids,inputs,self.parent.tables[k])
            self.tables[k]=value
            self.audit.append(dict(log,k=k,excluded=digest(excluded),excluded_count=len(excluded),overlap=0))
        self.complete,self.proof=make_tables(idx,ids,inputs,self.parent.tables_full)
    def __call__(self,i,sample,pair,rec,model,op):
        self.parent(i,sample,pair,rec,model,op)
        g,y,n,w,features=self.parent.rows[-1]
        for seq,tables in zip(self.samples,self.tables[self.parent.parts[i]],strict=True):
            x,_=rt.inputs(sample,pair,tables,g)
            assert x[0]==features[0] and x[2]==x[0]+x[1]
            seq.append((g,y,n,w,x))
    def learn(self):
        original,proof=self.parent.learn()
        blocks=[];logs=[]
        for k,(samples,tables) in enumerate(zip(self.samples,self.complete,strict=True)):
            assert len(samples)==len(self.parent.rows)
            heads,training=base.train_heads(samples)
            assert heads[0]==original['letters'][0]
            assert tables[0]==original['tables'][0]
            blocks.append((tables[1],heads))
            logs.append(dict(index=k+1,variant=gl.REGIMES[k+1],features=digest(samples),
                 heads=digest(heads),tables=digest(tables),training=training))
        return original,proof,blocks,dict(inner=self.audit,overall=self.proof,laws=logs)
def onefit(tag,inputs,*args):
    idx,part,g,weights,ids,keys=args[:6]
    receiver=Capture(idx,part,g,weights,ids,keys,inputs)
    backbone,history=base.observer.fit(tag,*args,receiver)
    reference=base.train.expectation(tag,'xz')
    assert reference['fit_rows']==digest(idx) and jbytes(history)==jbytes(reference['details'])
    assert bytesha(backbone)==reference['sha256']==sha(Z/'models'/(tag+'.json'))
    assert bytesha(backbone)==sha(W/'xgd/models'/(tag+'.json'))
    fields,pooled,extra,diagnostics=receiver.learn()
    previous=dict(backbone,**fields)
    control=dict(sha_xz=reference['sha256'],original=history,pooled=pooled)
    old=parents[tag]
    assert old['fit_rows']==digest(idx) and old['n']==len(idx)
    assert jbytes(control)==jbytes(old['details'])
    assert bytesha(previous)==old['sha256']==sha(J/'models'/(tag+'.json'))
    assert jbytes(previous)==jbytes(read(J/'models'/(tag+'.json')))
    for log,t in zip(diagnostics['inner'],history['first_level'],strict=True):
        assert (log['k'],log['ids'],log['excluded'])==(t['part'],t['inside'],t['excluded'])
        assert log['overlap']==t['overlap']==0 and log['excluded_count']==t['held']
    model=dict(previous,novel=extra)
    projected=gl.active_model(model,gl.menu64()[5])
    witness=dict(projected,recipe=gl.BASE)
    item=projections[tag]
    assert bytesha(witness)==item['active'] and digest(witness)==item['no_lf']
    assert bytesha(dict(previous,recipe=gl.BASE))==item['full']
    assert jbytes(witness)==jbytes(read(W/'transport799/active'/(tag+'.json')))
    details=dict(xgj=control,xgj_hash=old['sha256'],transport799=bytesha(witness),
         xgl=diagnostics,inner_exclusions=sum(t['excluded_count'] for t in diagnostics['inner']))
    assert details['inner_exclusions']==len(idx)
    return model,details
def twice(tag,inputs,*args):
    # Checkpoints are reusable only within this exact signed experiment, after both fits.
    path=D/'proof'/(tag+'.json');modelpath=D/'models'/(tag+'.json')
    if path.exists():
        q=read(path)
        assert q['start']==sha(D/'start.json') and q['fit_rows']==digest(args[0]) and q['twice']
        assert q['sha256']==sha(modelpath)==q['second']
        assert q['details']['xgj_hash']==parents[tag]['sha256'] and q['features']==sha(D/'replay.json')
        print('XGL verified completed checkpoint',tag,flush=True)
        return read(modelpath),q
    state,details=onefit(tag,inputs,*args)
    repeat,more=onefit(tag,inputs,*args)
    assert jbytes((state,details))==jbytes((repeat,more))
    h=write_json(modelpath,state)
    report=dict(start=sha(D/'start.json'),n=len(args[0]),fit_rows=digest(args[0]),twice=True,
        sha256=h,second=bytesha(repeat),details=details,features=sha(D/'replay.json'))
    write_json(path,report)
    print('XGL twice',tag,'n',len(args[0]),'supported bins',details['xgl']['overall']['supported'],h[:16],now(),flush=True)
    return state,report
