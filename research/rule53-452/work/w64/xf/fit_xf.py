"""XF experiment. A, C, T roles over the pinned open core. One CPU worker."""
from pathlib import Path
import os,sys,json,hashlib,subprocess,math
if not __debug__:raise RuntimeError('Assertions required')
HERE=Path(__file__).resolve().parent
DRIVE=Path('F:/Smarty_Chumkov_work')
BASE=DRIVE/'work/w64'
OLD=DRIVE/'work/w63/code'
KIT=BASE/'runtime/link-artifacts/P0/standard/app/spanver'
PKG=HERE/'xfportable'
REG='d1535408fb7f95cba6e3b91367a38cc954dfd24d3645a47c6f595120f01f4b6f'
PLAN='792b38f5d8c98dcede3c6e20126ae304372f98324e511f3987bb97086c7f768d'
RUNTIME='c4023e42a153b0f9c3315ee4367aaeca6b90cb4e7612352f3b1c78beff3633a5'
assert HERE==BASE/'xf' and Path(os.environ['WORK64']).resolve()==BASE and Path(os.environ['WORK63']).resolve()/'code'==OLD
assert os.environ['GIT_NO_LAZY_FETCH']=='1' and os.environ['GIT_ALLOW_PROTOCOL']=='file'

def safe_file(p):
    assert p.resolve(strict=True)==p and p.is_file() and DRIVE in p.parents,p
    return hashlib.sha256(p.read_bytes()).hexdigest()

assert safe_file(HERE/'registration.json')==REG
registration=json.loads((HERE/'registration.json').read_bytes())
assert safe_file(HERE/'plan.md')==registration['plan']==PLAN
assert safe_file(HERE/'xf64.py')==RUNTIME
for token,path in {'base':BASE/'plan.md','registration':BASE/'registration.json',
                   'review':BASE/'review/plan.md','flow':BASE/'flow64.py','loader':BASE/'data64.py',
                   'context':DRIVE/'outputs/wave63/context.ps1','product':KIT/'product.py',
                   'language':OLD/'fitA63.py','common':OLD/'common63.py',
                   'lean':OLD/'lean63.py','ground':OLD/'ground63.py'}.items():
    assert safe_file(path)==registration[token]
sys.path[:0]=[str(HERE),str(BASE),str(OLD)]
from data64 import source_train
import flow64 as flow
from common63 import digest,jbytes,sha,lock,read,now,role,rank63,ROOT,SCHEMES,slim,test_set,table,unvec,scores
from common62 import data_keys
from fitA63 import language
from spanver.evaluate import covered_tokens
import ground63
import lean63
import numpy as np
from scipy.optimize import minimize
from scipy.special import expit
from sklearn.ensemble import ExtraTreesRegressor
for p in ('__init__.py','module.py','types.py','locate.py','product.py','xf64.py'):
    src=KIT/p if p!='xf64.py' else HERE/p
    safe_file(src)
    dst=PKG/p
    assert dst.resolve()==dst and HERE in dst.parents
    assert flow.save_bytes(dst,src.read_bytes())==sha(src)
from xfportable import xf64 as rt
from xfportable import product
assert rt.token_rows64 is product.token_rows64
assert Path(rt.__file__).resolve()==PKG/'xf64.py'
assert Path(product.__file__).resolve()==PKG/'product.py'
assert not (PKG/'entry63.py').exists() and not (PKG/'model64.json.z').exists()

def menu():
    g=[(d,a,value/100.) for d in (0.,.5,1.) for a in (0.,.5,1.) if d==0 or a<1 for value in range(20,61,4)]
    group=[(*params,k,t,r) for params in g for k in range(3) for t in range(5) for r in (0.,.5)]
    direct=[(*params,-1,-1,0.) for params in g]
    assert (len(group),len(direct))==(2310,77)
    return [(op,*p) for op in (1,0) for p in [*group,*direct]]
MENU=menu()
PRIMARY=2310
OFFSET=2387
assert len(MENU)==registration['observations']==4774 and PRIMARY==registration['primary']

def record(p,x):
    assert HERE in p.parents and p.resolve()==p,p
    return flow.save_bytes(p,jbytes(x))
def git_state():
    def git(*a):
        args=['git','--no-lazy-fetch','--no-optional-locks','-c','safe.directory='+ROOT.as_posix(),
              '-c','core.fsmonitor=false','-C',str(ROOT),*a]
        return subprocess.check_output(args)
    assert git('rev-parse','HEAD').strip().decode()=='735172a0af234c1379d8635ccd96041cb58d3e12'
    assert git('branch','--show-current').strip()==b'arena/a2172796-smarty-chumkov'
    raw=git('status','--porcelain=v1','-uall')
    stamp=hashlib.sha256(raw).hexdigest()
    assert stamp=='3d8bc45f712bf4621c6c3d36d3bef37f875decce3dada741354d79db86ba75e2'
    assert len(raw.splitlines())==608
    return dict(commit='735172a0af234c1379d8635ccd96041cb58d3e12',status=stamp,local_untracked=len(raw.splitlines()))

def start():
    repo=git_state()
    top=read(BASE/'registration.json')
    assert top['loader']==sha(BASE/'data64.py') and top['base_plan']==sha(BASE/'plan.md')
    assert top['above_threshold']==0 and top['read_splits']==['train'] and repo['commit']==top['base']
    assert all(safe_file(ROOT/p)==dig for p,dig in top['evaluators'].items())
    other={p:sha(OLD/p) for p in ('fitA63.py','ground63.py','lean63.py','common63.py','continuity63.py')}
    other.update({'tools/wave62/'+p:safe_file(ROOT/'tools/wave62'/p) for p in ('common62.py','grid62.py')})
    sources=sorted(HERE.glob('*.py'))+sorted(PKG.glob('*.py'))
    support={p.name:safe_file(p) for p in sorted(PKG.glob('*.py'))}
    assert set(support)=={'__init__.py','locate.py','types.py','module.py','product.py','xf64.py'}
    flow.begin(HERE,MENU,sources,dict(git=repo,base=top['base'],global_plan=top['base_plan'],
              global_registration=sha(BASE/'registration.json'),train=top['registry'],versions=top['trainer'],
              evaluator=top['evaluators'],other=other,package=support,runtime=RUNTIME,primary=PRIMARY,
              offset=OFFSET,columns=['semantic','gate_tree','prior','h','locator_tree_index','utility_index','r'],
              pairs=rt._PAIRS,weights=rt._WEIGHTS,schema='xf64.1',regularization=[48,6],theta='fitA63.language'))
    g,none,train,splits,groups,proof=source_train()
    assert none==[] and (len(g),len(train),len(groups))==(551,2584,533)
    assert tuple(splits)==SCHEMES and proof['schemes']==top['schemes']
    assert all(r['split']=='train' for r in g)
    assert sum(bool(r['spans']) for r in g)==195 and sum(len(r['spans']) for r in g)==213
    above=sum(len(r['model_output'])>4096 or len(r['document_text'])>65536 for r in g)
    assert above==0
    assert sorted(j for z in groups for j in z)==list(range(len(g)))
    weights=[0.]*len(g)
    membership=[-1]*len(g)
    for k,grp in enumerate(groups):
        for i in grp:
            weights[i]=1./len(grp)
            membership[i]=k
    assert abs(math.fsum(weights)-len(groups))<1e-10
    folds={}
    keys=[data_keys(r) for r in g]
    for s,f in splits.items():
        for k in range(5):
            a,c,t=role(f,k)
            aa,cc,tt=[set().union(*(keys[i] for i in ix)) for ix in (a,c,t)]
            assert not (aa&cc or aa&tt or cc&tt)
            ag,cg,tg=[{membership[j] for j in ix} for ix in (a,c,t)]
            assert not (ag&cg or ag&tg or cg&tg)
            folds[s+str(k)]={key:dict(rows=len(idx),components=len(group),indices=digest(idx))
                    for key,idx,group in zip('ACT',(a,c,t),(ag,cg,tg))}
    ind=record(HERE/'local/fold-indices.json',dict(groups=membership,splits=splits))
    lock(HERE/'isolation.json',dict(start=sha(HERE/'start.json'),schemes=top['schemes'],folds=folds,
          pairs=len(g),components=len(groups),over_limits=above,indices=ind,intersections=0,positive=195,spans=213))
    print('XF identities verified',len(g),len(groups),len(folds),now(),flush=True)
    return g,splits,weights

def snapshots(g):
    blocks=[]
    seen=0
    for item in g:
        doc,a=item['document_text'],item['model_output']
        [(b,_)]=lean63.prepare(a,doc)
        seen+=len(b['coords'])
        blocks.append(b)
    assert seen==20836
    print('XF approved coordinates',seen,now(),flush=True)
    return blocks

def design(g,blocks,i,theta):
    d=g[i]['document_text']
    a=g[i]['model_output']
    rows=rt.token_rows64(a,d,theta=theta)
    expected=ground63.channels(blocks[i]['lm'],theta)
    assert [t[2] for t in rows]==expected and [(t[0],t[1]) for t in rows]==blocks[i]['coords']
    assert all(len(t[2])==5 and 0<=t[3]<=1 for t in rows)
    return rt.features64(d,a,rows)

def regressor(x,y,weights,count,penalty,trees_min,seed):
    arr=np.asarray(x,dtype=np.float64)
    assert np.array_equal(arr.astype(np.float32).astype(np.float64),arr)
    response=np.asarray(y,dtype=np.float64).reshape(len(arr),-1)
    wt=np.asarray(weights,dtype=np.float64)
    assert np.min(wt)>0 and np.min(response)>=0 and np.max(response)<=1
    wt=wt*(count/wt.sum())
    assert abs(wt.sum()-count)<1e-8
    mat=arr/4096.
    mu=np.average(mat,axis=0,weights=wt)
    scale=1./np.maximum(.05,np.sqrt(np.average((mat-mu)**2,axis=0,weights=wt)))
    design=np.c_[np.clip((mat-mu)*scale,-3.,3.),np.ones(len(arr))]
    coeffs=[]
    fits=[]
    for target in response.T:
        def obj(w):
            z=design@w
            val=wt@(np.logaddexp(0.,z)-target*z)+.5*penalty*(w[:-1]@w[:-1])
            grad=design.T@(wt*(expit(z)-target))
            grad[:-1]+=penalty*w[:-1]
            return val,grad
        start=np.zeros(design.shape[1],dtype=np.float64)
        result=minimize(obj,start,jac=True,method='L-BFGS-B',options={'maxiter':500,'ftol':1e-13,'gtol':1e-7})
        assert result.success and np.isfinite(result.fun) and np.all(np.isfinite(result.x))
        coeffs.append(result.x.tolist())
        fits.append(dict(loss=float(result.fun),iters=int(result.nit),gradient=float(np.max(abs(result.jac)))))
    linear=[mu.tolist(),scale.tolist(),coeffs]
    forest=ExtraTreesRegressor(n_estimators=40,criterion='squared_error',max_depth=5,
                 min_samples_leaf=trees_min,max_features=.45,min_weight_fraction_leaf=.015,
                 bootstrap=False,random_state=seed,n_jobs=1)
    forest.fit(arr,response if response.shape[1]>1 else response[:,0],sample_weight=wt)
    def export(tree,j):
        l,r=tree.children_left[j],tree.children_right[j]
        if l==r:return tree.value[j].reshape(-1).tolist()
        return [int(tree.feature[j]),float(tree.threshold[j]),export(tree,l),export(tree,r)]
    trees=[export(t.tree_,0) for t in forest.estimators_]
    linref=expit(design@np.asarray(coeffs).T)
    treeref=forest.predict(arr).reshape(response.shape)
    linerr=float(np.max(abs(linref-np.asarray([rt._linear(linear,row) for row in x]))))
    treeerr=float(np.max(abs(treeref-np.asarray([rt._forest(trees,row) for row in x]))))
    assert max(linerr,treeerr)<1e-9
    spec=[linear,trees]
    proof=dict(parameters=digest(spec),seed=seed,lambda2=penalty,trees=len(trees),fits=fits,examples=len(arr),
               answers=count,shape=arr.shape,lin_error=linerr,tree_error=treeerr,design=digest([x,y,weights]))
    return spec,proof

def targets(row,candidates):
    answer=row['model_output']
    spans=[(z['start'],z['end']) for z in row['spans']]
    assert spans
    positive=covered_tokens(answer,spans)
    out=[]
    for left,right,_,_ in candidates:
        hit=0
        for a,b in spans:
            overlap=max(0,min(b,right)-max(a,left)+1)
            if 2*overlap>=right+1-left+b+1-a-overlap:
                hit=1
                break
        predicted=covered_tokens(answer,[(left,right)])
        assert predicted
        f=2*len(positive & predicted)/(len(positive)+len(predicted))
        out.append((hit,f))
    return out

def train(g,blocks,index,weights):
    lm=[t for i in index for t in blocks[i]['lm']]
    theta,receipt=language(lm)
    gx,gy,gw=[],[],[]
    bx,by,bw=[],[],[]
    hard=[0,0,0]
    proposals=0
    for i in index:
        op,x,prior,view=design(g,blocks,i,theta)
        hard[0 if op is None else 1 if not op else 2]+=1
        label=int(bool(g[i]['spans']))
        gx.append(x)
        gy.append(label)
        gw.append(weights[i])
        if label:
            candidates=rt.intervals64(view)
            assert 1<=len(candidates)<=96
            assert candidates[0][2]==1.
            proposals+=len(candidates)
            bx.extend(p[-1] for p in candidates)
            by.extend(targets(g[i],candidates))
            bw.extend([weights[i]/len(candidates)]*len(candidates))
    gate,proof0=regressor(gx,gy,gw,len(index),48,6,20261227)
    span,proof1=regressor(bx,by,bw,sum(gy),6,20,20261228)
    model=dict(schema='xf64.1',theta=theta,gate=gate,span=span)
    meta=dict(indices=digest(index),n=len(index),effective_docs=math.fsum(gw),classes=[gy.count(i) for i in (0,1)],
              language=receipt,theta=digest(theta),gate=proof0,span=proof1,proposals=proposals,
              operators=hard,sha=digest(model))
    return model,meta

def fit(g,blocks,index,weights,key):
    model,meta=train(g,blocks,index,weights)
    repeat,details=train(g,blocks,index,weights)
    assert jbytes([model,meta])==jbytes([repeat,details])
    path=HERE/'models'/(key+'.json')
    assert record(path,model)==meta['sha']
    assert read(path)==repeat
    meta.update(repeat_exact=True,file=path.name)
    record(HERE/'proof'/(key+'.json'),meta)
    print('XF fit',key,meta['n'],meta['classes'],meta['sha'][:14],now(),flush=True)
    return read(path),meta

def row_grid(row,state):
    encode,materialize=table(row)
    code=np.fromiter((encode(rt.choose64(state,r)) for r in MENU),np.int32,count=len(MENU))
    return materialize()[code]


def fit_C(g,splits,weights,blocks):
    fits={}
    by_c={}
    grids={}
    for s,f in splits.items():
        allfolds=np.zeros((5,len(MENU),25),np.int64)
        by_c[s]=[None]*len(g)
        for k in range(5):
            a,c,t=role(f,k)
            key=s+str(k)
            model,proof=fit(g,blocks,a,weights,key)
            fits[key]=proof
            for i in c:
                assert by_c[s][i] is None
                state=rt.state64(design(g,blocks,i,model['theta']),model)
                by_c[s][i]=state
                allfolds[k]+=row_grid(g[i],state)
        grids[s]=allfolds
        assert all(q is not None for q in by_c[s])
        assert np.min(allfolds)>=0 and np.max(allfolds)<2**31
    lock(HERE/'training.json',dict(utc=now(),start=sha(HERE/'start.json'),isolation=sha(HERE/'isolation.json'),
         schemes=read(HERE/'isolation.json')['schemes'],fits=fits,grid=flow.grid_sha(grids),C_scores=digest(by_c)))
    totals=[arr.sum(axis=0,dtype=np.int64) for arr in grids.values()]
    m=flow.choose(totals,range(PRIMARY),'M')
    direct=MENU.index((*MENU[m][:4],-1,-1,0.))
    assert direct in range(PRIMARY,OFFSET) and MENU[m+OFFSET][1:]==MENU[m][1:]
    diagnostics={'best_full':range(PRIMARY,OFFSET),'best_no_semantic':range(OFFSET,OFFSET+PRIMARY),
                 'matched_full':[direct],'matched_no_semantic':[m+OFFSET]}
    chosen=flow.freeze(HERE,MENU,grids,range(PRIMARY),diagnostics)
    assert chosen['chosen']['M']==m and chosen['diagnostics']['matched_full']==direct
    return chosen,grids,by_c

def measure(g,splits,blocks,decision,grids,c_scores):
    assert decision==read(HERE/'lock.json')
    trained=read(HERE/'training.json')
    assert trained['C_scores']==digest(c_scores)
    states={}
    for s,f in splits.items():
        by_t=[None]*len(g)
        for k in range(5):
            a,c,t=role(f,k)
            key=s+str(k)
            model=read(HERE/'models'/(key+'.json'))
            assert digest(model)==trained['fits'][key]['sha']
            for i in t:
                assert by_t[i] is None
                by_t[i]=rt.state64(design(g,blocks,i,model['theta']),model)
        states[s,'C']=c_scores[s]
        states[s,'T']=by_t
        assert all(p is not None for p in by_t)
    def predict(s,part,i,k,num):
        assert (splits[s][i]-int(part=='C'))%5==k
        return rt.choose64(states[s,part][i],MENU[num])
    proof=flow.metrics(HERE,MENU,g,splits,grids,predict)
    output=proof['metrics']
    csv_sha=flow.write_counts(HERE/'counts.csv',flow.vector_report('XF',output))
    for scope,variants in output.items():
        for key,res in variants.items():
            assert all(sum(q[j] for q in res['folds'])==res['total'][j] for j in range(25))
    op_stats={}
    for (s,part),rows in states.items():
        op_stats[s+'.'+part]=[sum(p[0] is None for p in rows),sum(p[0]==() for p in rows),sum(bool(p[0]) for p in rows)]
    lock(HERE/'measure.json',dict(utc=now(),results=sha(HERE/'results.json'),csv=csv_sha,operator=op_stats,
                note='Statuses per slice: abstained from hard action, clear, add.'))
    print('XF open checks complete',sha(HERE/'results.json'),now(),flush=True)

def full_fit(g,blocks,weights,decision):
    model,meta=fit(g,blocks,list(range(len(g))),weights,'full')
    assert meta['classes']==[356,195],meta['classes']
    export={}
    for idx in decision['frozen']:
        name='XF-'+str(idx)
        payload=dict(model,recipe=MENU[idx])
        path=HERE/'models'/(name+'.json')
        checksum=record(path,payload)
        assert digest(read(path))==checksum
        export[name]=dict(index=idx,recipe=MENU[idx],sha=checksum,bytes=path.stat().st_size,
              theta=digest(model['theta']),numerical=digest(model),runtime=RUNTIME,eligible=idx in decision['eligible'])
    lock(HERE/'full.json',dict(utc=now(),complete_train=True,repeat=True,fit=meta,models=export,
              results=sha(HERE/'results.json'),lock=sha(HERE/'lock.json')))
    print('XF all models',list(export),sha(HERE/'full.json'),now(),flush=True)

def verify(g):
    assert all(r['split']=='train' for r in g) and len(g)==551
    buf=jbytes([[r['document_text'],r['model_output']] for r in g])
    outputs={}
    for exe in (Path(os.environ['PY10']),Path(sys.executable)):
        print('XF isolated CPU check',sha(exe),now(),flush=True)
        # Only the current process reads train. This process waits for one worker,
        # which receives two open fields per input via a private local pipe.
        task=subprocess.run([str(exe),'-I','-B','-S','-X','utf8',str(HERE/'check_xf.py')],
                            input=buf,stdout=subprocess.PIPE,stderr=subprocess.PIPE,cwd=HERE)
        if task.returncode:
            print('XF child code',task.returncode,'stderr SHA256',hashlib.sha256(task.stderr).hexdigest(),flush=True)
            for msg in task.stderr.decode('utf8','replace').splitlines():
                if msg.lstrip().startswith('File ') and 'check_xf.py' in msg:print(msg,flush=True)
            raise RuntimeError('isolated check failed')
        summary=json.loads(task.stdout)
        assert summary['runtime']==RUNTIME and summary['rows']==len(g)
        p=summary['python']
        assert p in ('3.10.11','3.12.14')
        outputs[p]=summary
        record(HERE/('standalone-'+p+'.json'),summary)
        print('XF actual API',p,summary['equal'],summary['tested'],now(),flush=True)
    assert len(outputs)==2
    assert len({x['coordinates'] for x in outputs.values()})==1
    assert git_state()==read(HERE/'start.json')['definition']['git']
    lock(HERE/'complete.json',dict(utc=now(),start=sha(HERE/'start.json'),models=sha(HERE/'full.json'),
             results=sha(HERE/'results.json'),cross_version=True,standard_library=outputs,
             splits=['train'],held_access=False,val_access=False))
    print('XF complete',sha(HERE/'complete.json'),now(),flush=True)

def main():
    g,splits,weights=start()
    blocks=snapshots(g)
    approved,grids,c_states=fit_C(g,splits,weights,blocks)
    measure(g,splits,blocks,approved,grids,c_states)
    full_fit(g,blocks,weights,approved)
    del blocks,grids,c_states
    verify(g)

if __name__=='__main__':main()
