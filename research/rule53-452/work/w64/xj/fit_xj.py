"""Train the XJ witness model only in the authorised A folds."""
from pathlib import Path
import os,sys,math,hashlib,json,subprocess,itertools
HOME=Path(__file__).resolve().parent
W=HOME.parent
V=Path(os.environ['WORK63'])/'code'
BASE=W/'runtime/link-artifacts/P0/standard/app/spanver'
PKG=HOME/'xjportable'
sys.path[:0]=[str(HOME),str(W),str(V)]
from flow64 import *
from common62 import data_keys
from fitA63 import language
import lean63,ground63
from scipy.optimize import minimize
from scipy.special import softmax
assert __debug__ and W==Path(os.environ['WORK64']).resolve() and W==Path('F:/Smarty_Chumkov_work/work/w64')
assert sha(HOME/'registration.json')=='d3f4aa01980739e41f823e1a65f0745c927b7777eda58e38fc3b6d315e758bab'
assert sha(HOME/'xj64.py')=='f48c52a18de4fc5f3acd54739ff9b1c2f3ac53e9483070abbd9af91bcd20c0f6'
REG=read(HOME/'registration.json')
for key,p in dict(base=W/'plan.md',review=W/'review/plan.md',plan=HOME/'plan.md',registration=W/'registration.json',
                  loader=W/'data64.py',flow=W/'flow64.py',context=Path(os.environ['KIT63'])/'context.ps1',
                  product=BASE/'product.py',semantic=W/'semantics/sem64.py').items():
    assert sha(p)==REG[key] and p.resolve(strict=True)==p
for path,h in REG['train_sources'].items():assert sha(V/path)==h
for name in ['__init__.py','types.py','module.py','locate.py','product.py','sem64.py','xj64.py']:
    src=(HOME if name=='xj64.py' else W/'semantics' if name=='sem64.py' else BASE)/name
    assert sha(src)==save_bytes(PKG/name,src.read_bytes())
from xjportable import xj64 as rt
assert Path(rt.__file__).resolve()==PKG/'xj64.py'
L2=(120.,400.,120.,120.,120.)
CUTS=tuple(i/100 for i in range(16,61,2))
MENU=list(itertools.product(range(5),range(3),range(2),CUTS,range(12)))
MAIN=REG['primary'];STEP=MAIN//2
assert len(MENU)==REG['total']==8280 and MAIN==3312
def preflight():
    assert os.environ['GIT_OPTIONAL_LOCKS']=='0' and os.environ['GIT_ALLOW_PROTOCOL']=='file'
    def git(*args):
        return subprocess.check_output(['git','--no-lazy-fetch','--no-optional-locks','-c','safe.directory='+ROOT.as_posix(),'-c','core.fsmonitor=false','-C',str(ROOT),*args])
    top=read(W/'registration.json')
    head=git('rev-parse','HEAD').decode().strip()
    assert head==top['base']=='735172a0af234c1379d8635ccd96041cb58d3e12'
    assert git('branch','--show-current').strip()==b'arena/a2172796-smarty-chumkov'
    raw=git('status','--porcelain=v1','-uall')
    status=hashlib.sha256(raw).hexdigest()
    assert len(raw.splitlines())==608 and status=='3d8bc45f712bf4621c6c3d36d3bef37f875decce3dada741354d79db86ba75e2'
    assert top['base_plan']==REG['base'] and top['read_splits']==['train']
    assert all(sha(ROOT/p)==h for p,h in top['evaluators'].items())
    files=sorted(HOME.glob('*.py'))+sorted(PKG.glob('*.py'))
    begin(HOME,MENU,files,dict(primary=MAIN,penalties=L2,head=head,status=status,status_rows=608,
          registry=top['registry'],trainer=top['trainer'],sources=REG['train_sources'],evaluators=top['evaluators'],
          common62=sha(ROOT/'tools/wave62/common62.py'),grid62=sha(ROOT/'tools/wave62/grid62.py'),
          recipe=['head','balance','cost','gate','form'],theta='fitA63.language',release='xj.1'))
    g,none,_,splits,groups,proof=source_train()
    assert not none and len(g)==551 and len(groups)==533 and proof['schemes']==top['schemes']
    assert proof['versions']==top['trainer']
    assert all(r['split']=='train' and len(r['model_output'])<=4096 and len(r['document_text'])<=65536 for r in g)
    weights={i:1/len(row) for row in groups for i in row}
    group={i:j for j,rows in enumerate(groups) for i in rows}
    assert set(weights)==set(range(len(g))) and math.fsum(weights.values())==len(groups)
    keys=[data_keys(r) for r in g];roles={}
    for s,f in splits.items():
        for k in range(5):
            A,C,T=role(f,k)
            u,v,t=({group[i] for i in ix} for ix in (A,C,T))
            x,y,z=(set().union(*(keys[i] for i in ix)) for ix in (A,C,T))
            assert not (u&v or u&t or v&t or x&y or x&z or y&z)
            roles[s+str(k)]={tag:dict(rows=len(ix),components=len(grp),sha=digest(ix)) for tag,ix,grp in zip('ACT',(A,C,T),(u,v,t))}
    indices=write_json(HOME/'local/fold-indices.json',dict(splits=splits,membership=[group[i] for i in range(len(g))]))
    lock(HOME/'isolation.json',dict(utc=now(),start=sha(HOME/'start.json'),rows=551,components=533,folds=roles,
            checked=30,intersections=0,indices=indices,schemes=proof['schemes']))
    print('XJ training input verified',len(g),len(groups),now(),flush=True)
    return g,splits,weights
def scan(g):
    blocks=[];fixed=[]
    for item in g:
        d,a=item['document_text'],item['model_output']
        [(b,_)]=lean63.prepare(a,d)
        blocks.append(b)
        fixed.append(rt.basis64(d,a,tuple(b['coords'])))
    assert sum(len(b['coords']) for b in blocks)==20836
    return blocks,fixed
def derive(g,blocks,fixed,i,theta,check):
    channels=ground63.channels(blocks[i]['lm'],theta)
    if check:
        d,a=g[i]['document_text'],g[i]['model_output']
        rows=rt.token_rows64(a,d,theta=theta)
        assert [(l,h) for l,h,*_ in rows]==blocks[i]['coords']
        assert channels==[r[2] for r in rows]
        assert all(len(r[2])==5 and 0<=r[3]<=1 for r in rows)
    return rt.design64(fixed[i],channels)
def iou(span,gold):
    a,b=span;c,d=gold
    return max(0,min(b,d)+1-max(a,c))/(max(b,d)+1-min(a,c))
def target(y,full,points):
    gold=[(s['start'],s['end']) for s in y]
    if not gold:return 0,[0.]*len(points)
    if any(iou(full,s)>=.5 for s in gold):return 1,[0.]*len(points)
    scores=[8.*max(iou(t,s) for s in gold) for t in points]
    return 2,softmax(scores).tolist()
def layer(x,weight,usegraph):
    raw=np.asarray([a+b if usegraph else a for a,b in x],dtype=np.float64)
    loc=np.average(raw,axis=0,weights=weight)
    scale=1./np.maximum(.05*4096.,np.sqrt(np.average((raw-loc)**2,weights=weight,axis=0)))
    return np.clip((raw-loc)*scale,-3.,3.),[loc.tolist(),scale.tolist()]
def objective(data,labels,weights,mode):
    lam=L2[mode]
    q=np.asarray([v for label,y in labels for v in y],dtype=np.float64)
    kinds=np.array([r for r,_ in labels])
    count=np.asarray([len(p['h']) for p in data],dtype=np.int32)
    bounds=np.cumsum(count)-count
    row=np.repeat(np.arange(len(count)),count)
    unit=weights[row]/count[row]
    assert len(bounds)==len(data) and np.allclose(np.add.reduceat(q,bounds),kinds==2)
    assert np.allclose(weights,np.add.reduceat(unit,bounds))
    G,g=layer([r['g'] for r in data],weights,mode!=3)
    H,h=layer([t for r in data for t in r['h']],unit,mode!=3)
    R,rel=layer([t for r in data for t in r['r']],unit,mode!=3)
    d=np.asarray([p['d']/4096. for p in data]) if mode!=2 else np.zeros(len(count))
    base=np.asarray([p['prior'][int(mode!=3)]/4096. for p in data]) if mode!=4 else np.zeros(len(count))
    broad=np.column_stack((G,.5*d[:,None]*G))
    offset=base-np.log(count)
    ng=G.shape[1];nh=H.shape[1];nr=R.shape[1]
    sizes=[2,ng,ng,nh,nr,ng]
    parts=np.cumsum(sizes)[:-1]
    wide=kinds==1
    def fn(p):
        (b,c),w,u,v,t,a=np.split(p,parts)
        broad_base=b+offset+G@w+.5*d*(G@u)
        W=broad_base[row]+H@v
        L=W+(c+G@a)[row]+R@t
        Wtop=np.maximum.reduceat(W,bounds)
        top=np.maximum(np.maximum(Wtop,np.maximum.reduceat(L,bounds)),0.)
        eW=np.exp(W-top[row]);eL=np.exp(L-top[row])
        den=np.exp(-top)+np.add.reduceat(eW+eL,bounds)
        cost=(top+np.log(den))
        # When the whole answer is a match, the leading witness is latent.
        wrel=np.exp(W-Wtop[row]);wden=np.add.reduceat(wrel,bounds)
        cost-=wide*(Wtop+np.log(wden))
        cost-=np.add.reduceat(q*L,bounds)
        loss=weights@cost+.5*lam*(p[2:]@p[2:])
        dw=weights[row]*(eW/den[row]-wide[row]*wrel/wden[row])
        dl=weights[row]*(eL/den[row]-q)
        both=dw+dl
        dz=np.add.reduceat(both,bounds);dx=np.add.reduceat(dl,bounds)
        grad=np.concatenate(([dz.sum(),dx.sum()],broad.T@dz,H.T@both,R.T@dl,G.T@dx))
        grad[2:]+=lam*p[2:]
        return float(loss),grad
    p0=np.zeros(sum(sizes));p0[1]=-1.
    rng=np.random.default_rng(64025+mode)
    probe=p0+rng.normal(scale=.02,size=len(p0))
    grad=fn(probe)[1]
    errors=[]
    for _ in range(5):
        v=rng.normal(size=len(p0));v/=np.linalg.norm(v)
        eps=2e-5
        finite=(fn(probe+eps*v)[0]-fn(probe-eps*v)[0])/(2*eps)
        errors.append(float(abs(v@grad-finite)))
    assert max(errors)<.00002,max(errors)
    result=minimize(fn,p0,jac=True,method='L-BFGS-B',options=dict(maxiter=500,maxls=40,gtol=1e-7,ftol=1.e-13))
    assert result.success and np.isfinite(result.x).all() and result.fun<=fn(p0)[0],(result.nit,result.message)
    pieces=[part.tolist() for part in np.split(result.x,parts)]
    model=dict(norm=[g,h,rel],coef=pieces[0]+pieces[1:])
    receipt=dict(mode=mode,widths=[ng,nh,nr],fitted=sum(sizes)-(ng if mode==2 else 0),prior_active=mode!=4,
              loss=float(result.fun),start=fn(p0)[0],max_grad=float(abs(result.jac).max()),
              steps=int(result.nit),finite_max=max(errors),l2=lam,params=digest(model))
    return model,receipt
def fit(g,blocks,fixed,weights,name,tr):
    lm=[v for i in tr for v in blocks[i]['lm']]
    w=np.array([weights[i] for i in tr])
    y=[target(g[i]['spans'],fixed[i][3],fixed[i][5]) for i in tr]
    def once(check):
        theta,info=language(lm)
        samples=[derive(g,blocks,fixed,i,theta,check) for i in tr]
        heads={};logs={}
        for mode in range(5):heads[str(mode)],logs[str(mode)]=objective(samples,y,w,mode)
        model=dict(schema='xj.1',theta=theta,heads=heads)
        details=dict(indices=digest(tr),n=len(tr),components=int(round(w.sum())),classes=np.bincount([v for v,_ in y],minlength=3).tolist(),
              theta=digest(theta),language=info,examples=digest(samples),labels=digest(y),fits=logs)
        return model,details
    model,rec=once(True)
    repeat,proof=once(False)
    assert jbytes(repeat)==jbytes(model) and jbytes(proof)==jbytes(rec)
    h=write_json(HOME/'models'/(name+'.json'),model)
    print('XJ fit',name,len(tr),rec['classes'],h[:15],now(),flush=True)
    return model,dict(sha256=h,sha=digest(model),repeat_exact=True,**rec)

def all_states(g,blocks,fixed,model,i):
    x=derive(g,blocks,fixed,i,model['theta'],True)
    return tuple(rt.state64(x,model['heads'][str(j)],j) for j in range(5))
def gridrow(row,states,check):
    code,measurement=table(row)
    ids=[]
    for state in states:
        scores,options,off=rt.menu64(state)
        active=np.asarray(scores)[:,:,None]>=np.asarray(CUTS)
        ids.append(np.where(active[:,:,:,None],np.asarray([code(t) for t in options]),code(off)))
    idx=np.asarray(ids).reshape(-1)
    assert len(idx)==len(MENU)
    if check:
        for j in range(0,len(MENU),11):assert idx[j]==code(rt.choose64(states[MENU[j][0]],MENU[j]))
    return measurement()[idx]
def simulate(g,blocks,fixed,splits,weights):
    arrays={};cache={};log={}
    for s,f in splits.items():
        counts=np.zeros((5,len(MENU),25),np.int32)
        for k in range(5):
            tr,cal,test=role(f,k)
            tag=s+str(k)
            model,proof=fit(g,blocks,fixed,weights,tag,tr)
            local={}
            for i in cal:
                state=all_states(g,blocks,fixed,model,i)
                local[i]=state
                counts[k]+=gridrow(g[i],state,i==cal[0])
            log[tag]=dict(C=digest(local),**proof)
            cache[tag]=local
        arrays[s]=counts
    lock(HOME/'training.json',dict(utc=now(),fits=log,start=sha(HOME/'start.json'),isolation=sha(HOME/'isolation.json'),grid=grid_sha(arrays)))
    best=choose([a.sum(0,dtype=np.int64) for a in arrays.values()],range(MAIN))
    diagnostics={f'model{j}':range(j*STEP,(j+1)*STEP) for j in range(5)}
    diagnostics['paired_whole']=[best-best%12]
    choice=freeze(HOME,MENU,arrays,candidates=range(MAIN),diagnostics=diagnostics)
    assert choice['chosen']['M']==best
    return choice,arrays,cache
def expose(g,blocks,fixed,splits,choice,arrays,cache):
    logs=read(HOME/'training.json')['fits']
    assert sha(HOME/'training.json')==choice['training']
    for s,f in splits.items():
        for k in range(5):
            name=s+str(k)
            p=HOME/'models'/(name+'.json')
            assert sha(p)==logs[name]['sha256'] and digest(cache[name])==logs[name]['C']
            model=read(p)
            _,cal,test=role(f,k)
            assert set(cache[name])==set(cal)
            for i in test:
                assert i not in cache[name]
                cache[name][i]=all_states(g,blocks,fixed,model,i)
    def predict(s,part,i,k,j):
        assert splits[s][i]==(k+int(part=='C'))%5
        info=cache[s+str(k)][i]
        return rt.choose64(info[MENU[j][0]],MENU[j])
    report=metrics(HOME,MENU,g,splits,arrays,predict)
    counts=write_counts(HOME/'counts.csv',vector_report('XJ',report['metrics']))
    print('Scored',sha(HOME/'results.json'),counts,flush=True)
def export(g,blocks,fixed,choice,weights):
    model,receipt=fit(g,blocks,fixed,weights,'full',list(range(len(g))))
    models={}
    for j in choice['frozen']:
        r=MENU[j];q=str(r[0]);label='XJ-'+str(j)
        release=dict(model,recipe=r,heads={q:model['heads'][q]})
        p=HOME/'models'/(label+'.json')
        h=write_json(p,release)
        models[label]=dict(index=j,recipe=r,sha=h,bytes=p.stat().st_size,numerical=digest(model),theta=digest(model['theta']),
                            runtime=sha(HOME/'xj64.py'),eligible=j in choice['eligible'])
    lock(HOME/'full.json',dict(utc=now(),complete_train=True,fit=receipt,repeat=True,models=models,lock=sha(HOME/'lock.json'),
               results=sha(HOME/'results.json'),counts=sha(HOME/'counts.csv')))
    print('Full export',list(models),sha(HOME/'full.json'),now(),flush=True)
def port(g):
    payload=jbytes([[r['document_text'],r['model_output']] for r in g])
    runs={}
    for exe in (Path(os.environ['PY10']),Path(sys.executable)):
        raw=subprocess.run([str(exe),'-I','-B','-S','-X','utf8',str(HOME/'check_xj.py')],input=payload,stdout=subprocess.PIPE,cwd=HOME,check=True)
        info=json.loads(raw.stdout)
        assert info['equal']==info['tested']>0 and info['calls']==2204
        version=info['python']
        runs[version]=info
        write_json(HOME/('standalone-'+version+'.json'),info)
        print('XJ direct and shared',version,info['calls'],info['tested'],now(),flush=True)
    assert set(runs)=={'3.10.11','3.12.14'} and len({r['coordinates'] for r in runs.values()})==1
    lock(HOME/'complete.json',dict(utc=now(),start=sha(HOME/'start.json'),results=sha(HOME/'results.json'),models=sha(HOME/'full.json'),
              standard_library=runs,cross_version=True,splits=['train'],held_access=False,val_access=False))
    print('XJ complete',sha(HOME/'complete.json'),now(),flush=True)
def main():
    assert sys.argv[1:] in ([],['verify'])
    if not sys.argv[1:]:
        g,splits,weights=preflight()
        blocks,fixed=scan(g)
        choice,arrays,cache=simulate(g,blocks,fixed,splits,weights)
        expose(g,blocks,fixed,splits,choice,arrays,cache)
        export(g,blocks,fixed,choice,weights)
    else:
        g,_,_,_,_,_=source_train()
    port(g)
if __name__=='__main__':main()
