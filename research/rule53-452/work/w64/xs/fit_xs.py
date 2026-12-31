"""One-process XS experiment. No non-training registry or evaluation data."""
from pathlib import Path
import csv, hashlib, io, itertools, json, math, os, subprocess, sys
from fractions import Fraction

if not __debug__:raise RuntimeError('Run without -O')
HERE=Path(__file__).resolve().parent
BASE=Path(os.environ['WORK64']).resolve()
OLD=Path(os.environ['WORK63']).resolve()/'code'
KIT=Path(os.environ['KIT63']).resolve()/'source/compact/spanver'
SEM=BASE/'semantics'
DRIVE=Path('F:/Smarty_Chumkov_work')
assert HERE==BASE/'xs' and BASE==DRIVE/'work/w64' and OLD==DRIVE/'work/w63/code'
assert os.environ['GIT_NO_LAZY_FETCH']=='1' and os.environ['GIT_ALLOW_PROTOCOL']=='file'
PLAN='9f94206250ab4d5ff02164b32f71060d91320d80faf3c632cdd2faedd007460b'
REG='7b78b5e36e8f11aea6e091b7ab470a7d033dea3d81f330d0242a38e11527513d'
RUNTIME='2e1fd60d77c3b996a291eec29b100a718fe02e96f8e35802e44926faced8c633'
NAMES=('coverage','one','iou','tokens','answers','audit')

def safe_file(p):
    assert p.resolve(strict=True)==p and p.is_file() and DRIVE in p.parents,p
    return hashlib.sha256(p.read_bytes()).hexdigest()

assert safe_file(HERE/'registration.json')==REG
registration=json.loads((HERE/'registration.json').read_bytes())
assert registration['plan_sha256']==PLAN
assert all(safe_file(DRIVE/f)==v for f,v in registration['inputs'].items())
assert safe_file(HERE/'xs64.py')==RUNTIME
sys.path[:0]=[str(HERE),str(BASE),str(SEM),str(OLD)]
from data64 import source_train
from common63 import digest,jbytes,sha,lock,read,now,role,rank63,ROOT,SCHEMES,slim,test_set,table,unvec,scores
from common62 import data_keys
from fitA63 import language
from spanver.evaluate import covered_tokens
import spanver
import ground63
import lean63
import numpy as np
from scipy.optimize import minimize
import sem64
spanver.__path__.append(str(KIT))
import xs64 as rt
assert Path(rt.__file__).resolve()==HERE/'xs64.py' and Path(sem64.__file__).resolve()==SEM/'sem64.py'
assert Path(rt._q.__file__).resolve()==KIT/'entry63.py'
MENU=rt.menu64()
PRIMARY=833
assert len(MENU)==1666 and all(a[0]==1 and b[0]==0 and a[1:]==b[1:] for a,b in zip(MENU[:PRIMARY],MENU[PRIMARY:],strict=True))
for f in ('module.py','locate.py','types.py'):
    assert safe_file(KIT/f)==safe_file(ROOT/'spanver'/f),f

def put(p,data):
    assert HERE in p.parents and p.resolve()==p,p
    p.parent.mkdir(parents=True,exist_ok=True)
    if p.exists():assert p.read_bytes()==data,p
    else:
        with p.open('xb') as stream:
            assert stream.write(data)==len(data)
            stream.flush()
            os.fsync(stream.fileno())
    assert safe_file(p)==hashlib.sha256(data).hexdigest()
    return sha(p)

def record(p,x):
    return put(p,jbytes(x))

def git_state():
    def git(*a):
        args=['git','--no-lazy-fetch','--no-optional-locks','-c','safe.directory='+ROOT.as_posix(),
              '-c','core.fsmonitor=false','-C',str(ROOT),*a]
        return subprocess.check_output(args)
    assert git('rev-parse','HEAD').strip().decode()==registration['base']
    assert git('branch','--show-current').strip()==b'arena/a2172796-smarty-chumkov'
    raw=git('status','--porcelain=v1','-uall')
    stamp=hashlib.sha256(raw).hexdigest()
    assert stamp=='3d8bc45f712bf4621c6c3d36d3bef37f875decce3dada741354d79db86ba75e2'
    assert len(raw.splitlines())==608
    return dict(commit=registration['base'],status=stamp,local_untracked=len(raw.splitlines()))

def source_files():
    files={f:safe_file(KIT/f) for f in ('__init__.py','module.py','types.py','locate.py','entry63.py')}
    files.update({'sem64.py':safe_file(SEM/'sem64.py'),'xs64.py':RUNTIME})
    for path,checksum in files.items():
        source=HERE/'xs64.py' if path=='xs64.py' else SEM/path if path=='sem64.py' else KIT/path
        assert put(HERE/'transport/spanver'/path,source.read_bytes())==checksum
    return files

def start():
    repo=git_state()
    top=read(BASE/'registration.json')
    assert top['loader']==sha(BASE/'data64.py') and top['base_plan']==sha(BASE/'plan.md')
    assert top['above_threshold']==0 and top['read_splits']==['train']
    assert all(safe_file(ROOT/p)==dig for p,dig in top['evaluators'].items())
    other={p:sha(OLD/p) for p in ('fitA63.py','ground63.py','lean63.py','common63.py','continuity63.py')}
    other.update({'tools/wave62/'+p:safe_file(ROOT/'tools/wave62'/p) for p in ('common62.py','grid62.py')})
    scripts={q.name:safe_file(q) for q in sorted(HERE.glob('*.py'))}
    support=source_files()
    info=lock(HERE/'start.json',dict(utc=now(),git=repo,base=top['base'],plan=PLAN,registration=REG,
         global_plan=top['base_plan'],global_registration=sha(BASE/'registration.json'),source=top['loader'],
         train=top['registry'],versions=top['trainer'],scripts=scripts,evaluator=top['evaluators'],other=other,
         transport=support,menu_sha=digest(MENU),schema='xs64.1',count=len(MENU),n_primary=PRIMARY,
         q_recipe=rt.Q_RECIPE,regularization=[48,12],theta='fitA63.language',sem64=sha(SEM/'sem64.py')))
    record(HERE/'menu.json',dict(menu=MENU,primary=PRIMARY,columns=['sem64','learned','alpha','beta','gamma','form'],
                direct_Q=PRIMARY,direct_semantic=0,shadow_offset=PRIMARY,version='1.0.0'))
    print('XS locked code before reading train',sha(HERE/'start.json'),now(),flush=True)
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
    print('XS identities verified',len(g),len(groups),len(folds),now(),flush=True)
    return g,splits,weights

def snapshots(g):
    blocks=[]
    seen=0
    for item in g:
        doc,a=item['document_text'],item['model_output']
        z=rt.prepare64(doc,a)
        (b,rows,*_),_,_=z
        [old]=lean63.prepare(a,doc)
        assert (b,rows)==old
        seen+=len(rows)
        blocks.append(z)
    assert seen==20836
    print('XS input parity over token positions',seen,now(),flush=True)
    return blocks

def design(g,blocks,i,theta,need_positions=True):
    item=rt.design64(g[i]['model_output'],blocks[i],theta,need_positions)
    original=ground63.channels(blocks[i][0][0]['lm'],theta)
    assert item[3]==original and all(len(z)==5 for z in original)
    return item

def normalization(rows,weights):
    x=np.asarray(rows,dtype=np.float64)/rt.SCALE
    weights=np.asarray(weights,dtype=np.float64)
    assert len(weights)==len(x) and np.all(weights>0)
    mu=np.average(x,axis=0,weights=weights)
    inv=1./np.maximum(.05,np.sqrt(np.average((x-mu)**2,axis=0,weights=weights)))
    norm=np.clip((x-mu)*inv,-3.,3.)
    return mu.tolist(),inv.tolist(),norm

def solve(objective,dim):
    ans=minimize(objective,np.zeros(dim),jac=True,method='L-BFGS-B',
           options={'maxiter':500,'ftol':1e-13,'gtol':1e-7})
    if not ans.success:raise RuntimeError(str(ans.message))
    assert np.all(np.isfinite(ans.x)) and np.isfinite(ans.fun)
    return ans.x,dict(loss=float(ans.fun),iters=int(ans.nit),max_grad=float(np.max(abs(ans.jac))))

def identity(spec,x,z):
    a=np.array([rt._scores(spec,row) for row in x])
    err=float(np.max(abs(z-a)))
    assert err<1e-10,err
    return err

def gate(x,y,w):
    mu,inv,a=normalization(x,w)
    a=np.c_[a,np.ones(len(a))]
    labels=np.eye(3)[np.array(y,dtype=np.int64)]
    assert np.min(labels.sum(0))>0
    wt=np.asarray(w,dtype=np.float64)[:,None]
    def obj(v):
        M=v.reshape(3,-1)
        z=a@M.T
        z-=np.max(z,axis=1,keepdims=True)
        e=np.exp(z)
        norm=e.sum(1,keepdims=True)
        nll=np.sum(wt*labels*(np.log(norm)-z))+24.*np.sum(M[:,:-1]**2)
        grad=((e/norm-labels)*wt).T@a
        grad[:,:-1]+=48.*M[:,:-1]
        return nll,grad.ravel()
    params,info=solve(obj,a.shape[1]*3)
    W=params.reshape(3,-1)
    spec=[mu,inv,W.tolist()]
    info.update(parameters=digest(spec),shape=a.shape,design=digest([x,y,w]),export_error=identity(spec,x,a@W.T))
    return spec,info

def localize(x,targets,weights):
    sizes=np.asarray([len(t) for t in targets],dtype=int)
    starts=np.r_[0,np.cumsum(sizes)[:-1]]
    assert len(starts)==len(weights) and (sizes>0).all()
    source=np.repeat(np.arange(len(sizes)),sizes)
    truth=np.vstack(targets)
    assert np.max(abs(np.add.reduceat(truth,starts,axis=0)-1.))<1e-12
    w=np.asarray(weights,dtype=np.float64)
    wt=w[source,None]
    mu,inv,a=normalization(x,(w/sizes)[source])
    assert len(a)==sum(map(int,sizes))
    def obj(v):
        W=v.reshape(2,-1)
        z=a@W.T
        z-=np.maximum.reduceat(z,starts,axis=0)[source]
        e=np.exp(z)
        norm=np.add.reduceat(e,starts,axis=0)[source]
        nll=np.sum(wt*truth*(np.log(norm)-z))+6.*np.sum(W**2)
        grad=((e/norm-truth)*wt).T@a+12.*W
        return nll,grad.ravel()
    params,info=solve(obj,a.shape[1]*2)
    W=params.reshape(2,-1)
    spec=[mu,inv,[t+[0.] for t in W.tolist()]]
    info.update(parameters=digest(spec),shape=a.shape,examples=len(sizes),
         design=digest([x,truth.tolist(),weights]),export_error=identity(spec,x,a@W.T))
    return spec,info

def targets(row,coords):
    spans=[(int(e['start']),int(e['end'])) for e in row['spans']]
    if not spans:return 0,None
    answer=row['model_output']
    if len(covered_tokens(answer,spans))==len(coords):return 1,None
    tgt=np.zeros((len(coords),2),np.float64)
    for l,r in spans:
        hits=covered_tokens(answer,[(l,r)])
        if not hits:hits={i for i,(p,q) in enumerate(coords) if l<=q and p<=r}
        if not hits:raise RuntimeError('No positions for boundary model')
        tgt[min(hits),0]+=1./len(spans)
        tgt[max(hits),1]+=1./len(spans)
    return 2,tgt

def train(g,blocks,index,weights):
    lm=[t for i in index for t in blocks[i][0][0]['lm']]
    theta,receipt=language(lm)
    x,xx,y,w=[],[],[],[]
    z,tgt,v=[],[],[]
    for i in index:
        label,pairs=targets(g[i],blocks[i][0][0]['coords'])
        vec,sem,pos,*_=design(g,blocks,i,theta,label==2)
        x.append(vec)
        xx.append(vec+sem)
        y.append(label)
        w.append(weights[i])
        if label==2:
            z.extend(pos)
            tgt.append(pairs)
            v.append(weights[i])
    gate1,proof1=gate(xx,y,w)
    gate0,proof0=gate(x,y,w)
    edge,pfe=localize(z,tgt,v)
    model=dict(schema='xs64.1',theta=theta,gate=gate1,gate0=gate0,boundary=edge)
    meta=dict(indices=digest(index),n=len(index),effective_docs=math.fsum(w),classes=[y.count(i) for i in range(3)],
              language=receipt,theta=digest(theta),gate=proof1,gate0=proof0,boundary=pfe,sha=digest(model))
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
    print('XS fit',key,meta['n'],meta['classes'],meta['sha'][:14],now(),flush=True)
    return read(path),meta

def row_grid(row,state):
    encode,materialize=table(row)
    code=np.fromiter((encode(rt.choose64(state,r)) for r in MENU),np.int32,count=len(MENU))
    return materialize()[code]

def pick_exact(mats,policy,filtered=False):
    best=winner=None
    seen=set()
    for i in range(PRIMARY):
        if filtered and any(20*int(z[i,13])>7*int(z[i,13]+z[i,15]) or
                            10*int(z[i,17])>3*int(z[i,17]+z[i,19]) for z in mats):continue
        identity=tuple(z[i,:24].tobytes() for z in mats)
        if identity in seen:continue
        seen.add(identity)
        exact=rank63([unvec(z[i]) for z in mats],policy)
        if best is None or exact>best:best=exact;winner=i
    return winner

def choose(grids):
    totals=[arr.sum(axis=0,dtype=np.int64) for arr in grids.values()]
    fixed={p:pick_exact(totals,p) for p in ('M','S','W')}
    fixed['filtered']=pick_exact(totals,'S',True)
    nested={p:{s:[pick_exact([grids[s][k]],p) for k in range(5)] for s in grids} for p in ('M','S')}
    eligible=list(dict.fromkeys(i for i in fixed.values() if i is not None))
    controls=list(dict.fromkeys([*eligible,0]))
    frozen=controls+[PRIMARY+i for i in controls]
    inds=sorted(set(frozen+sum([nested[p][s] for p in nested for s in grids],[])))
    result=dict(utc=now(),start=sha(HERE/'start.json'),training=sha(HERE/'training.json'),menu=sha(HERE/'menu.json'),
               chosen=fixed,eligible=eligible,frozen=frozen,nested=nested,
               definitions={str(i):MENU[i] for i in inds},
               C={s:{str(i):grids[s][:,i].sum(0).tolist() for i in frozen} for s in grids})
    return lock(HERE/'lock.json',result)

def fit_C(g,splits,weights,blocks):
    fits={}
    by_c={}
    grids={}
    receipts={}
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
        receipts[s]=record(HERE/'grid'/(s+'-C.json'),allfolds.tolist())
    lock(HERE/'training.json',dict(utc=now(),start=sha(HERE/'start.json'),
        isolation=sha(HERE/'isolation.json'),schemes=read(HERE/'isolation.json')['schemes'],
        fits=fits,grid=receipts,C_scores=digest(by_c)))
    chosen=choose(grids)
    print('XS lock before T',chosen['chosen'],sha(HERE/'lock.json'),now(),flush=True)
    return chosen,grids,by_c

def ratio(a,b):return str(Fraction(a,b) if b else Fraction(0))

def output_csv(results):
    buf=io.StringIO(newline='')
    writer=csv.writer(buf,lineterminator='\n')
    writer.writerow(['scheme','part','method','fold','option','metric','TP','FP','FN','TN','outside',
                     'precision','recall','f1','fpr','D','M1_M6'])
    for scope,variants in results.items():
        s,part=scope.split('.')
        for name,trial in variants.items():
            for k,raw in enumerate([*trial['folds'],trial['total']]):
                option=trial['options'][k] if k<5 else name if not name.startswith('nested') else ''
                f,g,h,q,r,v,j,o=scores(unvec(raw))
                d=min(f,g,h)>=Fraction(1,2) and max(q,r,v)<=Fraction(2,5)
                m=(j>=Fraction(11,20) and g>=Fraction(29,50) and h>=Fraction(13,20)
                   and q<=Fraction(7,20) and r<=Fraction(3,10) and v<=Fraction(1,5))
                for level,(tp,fp,fn,tn) in enumerate(unvec(raw)):
                    writer.writerow([s,part,name,k if k<5 else 'micro',option,NAMES[level],tp,fp,fn,
                        '' if tn is None else tn,raw[24] if level==5 else '',ratio(tp,tp+fp),ratio(tp,tp+fn),
                        ratio(2*tp,2*tp+fp+fn),ratio(fp,tn+fp) if tn is not None else '',d,m])
    return put(HERE/'counts.csv',buf.getvalue().encode('utf8'))

def measure(g,splits,blocks,decision,grids,c_scores):
    assert decision==read(HERE/'lock.json')
    assert decision['training']==sha(HERE/'training.json')
    trained=read(HERE/'training.json')
    assert trained['C_scores']==digest(c_scores)
    results={}
    prediction={}
    equivalence=0
    for s,f in splits.items():
        variants={str(i):[i]*5 for i in decision['frozen']}
        variants.update({'nested_'+p:decision['nested'][p][s] for p in decision['nested']})
        t_scores=[None]*len(g)
        for k in range(5):
            a,c,t=role(f,k)
            key=s+str(k)
            model=read(HERE/'models'/(key+'.json'))
            assert digest(model)==trained['fits'][key]['sha']
            for i in t:
                assert t_scores[i] is None
                t_scores[i]=rt.state64(design(g,blocks,i,model['theta']),model)
            for inputs,indices in ((c_scores[s],c),(t_scores,t)):
                for i in indices:
                    q=rt._reference(g[i]['document_text'],g[i]['model_output'],model['theta'])
                    assert inputs[i][0]==q==rt.choose64(inputs[i],MENU[PRIMARY])
                    equivalence+=1
        assert all(v is not None for v in t_scores)
        for side,states in [('C',c_scores[s]),('T',t_scores)]:
            assignment=[(j-(side=='C'))%5 for j in f]
            scope=s+'.'+side
            results[scope]={}
            prediction[scope]={}
            for label,options in variants.items():
                coords=[rt.choose64(v,MENU[options[k]]) for v,k in zip(states,assignment,strict=True)]
                for r,spans in zip(g,coords,strict=True):
                    assert all(type(l) is int and type(h) is int and 0<=l<=h<len(r['model_output']) for l,h in spans)
                    assert all(t[1]<u[0] for t,u in zip(spans,spans[1:]))
                metrics=slim(test_set(g,coords,assignment))
                if side=='C':
                    for k,opt in enumerate(options):assert tuple(grids[s][k,opt])==tuple(metrics['folds'][k])
                assert all(sum(v[j] for v in metrics['folds'])==metrics['total'][j] for j in range(25))
                assert metrics['coords']==digest(coords)
                results[scope][label]=dict(metrics,options=options)
                prediction[scope][label]=coords
                print('XS',scope,label,' '.join(map(str,scores(unvec(metrics['total'])))),metrics['passed_folds'],flush=True)
    assert equivalence==2204
    coords_sha=record(HERE/'local/coords.json',prediction)
    csv_sha=output_csv(results)
    lock(HERE/'results.json',dict(utc=now(),plan=PLAN,version='1.0.0',lock=sha(HERE/'lock.json'),
        levels=NAMES,metrics=results,csv=csv_sha,local_coords=coords_sha,Q_exact=equivalence,
        note='Order TP FP FN TN per level then outside. TN is undefined for coverage, one and iou. Zeros in these slots are padding.'))
    print('XS open checks complete',sha(HERE/'results.json'),now(),flush=True)

def full_fit(g,blocks,weights,decision):
    model,meta=fit(g,blocks,list(range(len(g))),weights,'full')
    assert meta['classes']==[356,134,61],meta['classes']
    export={}
    for idx in decision['frozen']:
        name='XS-'+str(idx)
        payload=dict(model,recipe=MENU[idx])
        path=HERE/'models'/(name+'.json')
        checksum=record(path,payload)
        assert digest(read(path))==checksum
        export[name]=dict(index=idx,recipe=MENU[idx],sha=checksum,bytes=path.stat().st_size,
              theta=digest(model['theta']),numerical=digest(model),runtime=RUNTIME,eligible=idx in decision['eligible'])
    lock(HERE/'full.json',dict(utc=now(),complete_train=True,repeat=True,fit=meta,models=export,
              results=sha(HERE/'results.json'),lock=sha(HERE/'lock.json')))
    print('XS all models',list(export),sha(HERE/'full.json'),now(),flush=True)

def verify(g):
    assert all(r['split']=='train' for r in g) and len(g)==551
    buf=jbytes([[r['document_text'],r['model_output']] for r in g])
    outputs={}
    for exe in (Path(os.environ['PY10']),Path(sys.executable)):
        print('XS isolated CPU check',sha(exe),now(),flush=True)
        # Only the current process reads train. This process waits for one worker,
        # which receives two open fields per input via a private local pipe.
        task=subprocess.run([str(exe),'-I','-B','-S','-X','utf8',str(HERE/'check_xs.py')],
                            input=buf,stdout=subprocess.PIPE,stderr=subprocess.PIPE,cwd=HERE)
        if task.returncode:
            print('XS child code',task.returncode,'stderr SHA256',hashlib.sha256(task.stderr).hexdigest(),flush=True)
            for msg in task.stderr.decode('utf8','replace').splitlines():
                if msg.lstrip().startswith('File ') and 'check_xs.py' in msg:print(msg,flush=True)
            raise RuntimeError('isolated check failed')
        summary=json.loads(task.stdout)
        assert summary['runtime']==RUNTIME and summary['rows']==len(g)
        p=summary['python']
        assert p in ('3.10.11','3.12.14')
        outputs[p]=summary
        record(HERE/('standalone-'+p+'.json'),summary)
        print('XS actual API',p,summary['equal'],summary['tested'],now(),flush=True)
    assert len(outputs)==2
    assert len({x['coordinates'] for x in outputs.values()})==1
    assert git_state()==read(HERE/'start.json')['git']
    lock(HERE/'complete.json',dict(utc=now(),start=sha(HERE/'start.json'),models=sha(HERE/'full.json'),
             results=sha(HERE/'results.json'),cross_version=True,standard_library=outputs,
             splits=['train'],held_access=False,val_access=False))
    print('XS complete',sha(HERE/'complete.json'),now(),flush=True)

def main():
    g,splits,weights=start()
    blocks=snapshots(g)
    approved,grids,c_states=fit_C(g,splits,weights,blocks)
    measure(g,splits,blocks,approved,grids,c_states)
    full_fit(g,blocks,weights,approved)
    del blocks,grids,c_states
    verify(g)

if __name__=='__main__':main()
