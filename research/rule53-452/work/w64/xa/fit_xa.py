"""XA frozen open-train fitting. CPU, one process, no evaluation outside the open core."""
from pathlib import Path
import csv, os, io, sys, json, itertools, math, hashlib
from fractions import Fraction
import numpy as np
from sklearn.tree import DecisionTreeRegressor
from scipy.optimize import minimize
from scipy.special import expit

if not __debug__:raise RuntimeError('Assertions must be enabled')
HERE=Path(__file__).resolve().parent
BASE=Path(os.environ['WORK64']).resolve()
OLD=Path(os.environ['WORK63']).resolve()/'code'
assert HERE==BASE/'xa' and HERE==Path('F:/Smarty_Chumkov_work/work/w64/xa') and HERE.resolve()==HERE
sys.path[:0]=[str(HERE),str(BASE),str(OLD)]
from data64 import source_train
from common63 import digest,jbytes,sha,lock,read,now,role,rank63,ROOT,SCHEMES,slim,test_set,table,contribution,unvec,scores,brief
from common62 import data_keys
from fitA63 import language
import lean63
import ground63
import xa64 as rt

PLAN='705d6b95f66bceaf0a2a6176950013b541024962ce50a17713a22237715e6f70'
DATA='112bb8673abb05b1478424662b9de0de13f493a757bc3966c8a206e939469145'
RUNTIME='587c444c81d2c16ce9b42fcc4c3cdae8a50199339625909cf7a644fe2e5c0381'
ACTIONS=list(itertools.product(range(len(rt.MIX)),range(len(rt.WEIGHT)),range(2),range(len(rt.COST))))
MENU=[(*a,c) for a in ACTIONS for c in rt.CUT]
assert len(MENU)==1820 and len(ACTIONS)==140 and len(rt.CUT)==13

def put(path,data):
    assert HERE in path.parents and path.resolve()==path
    path.parent.mkdir(parents=True,exist_ok=True)
    if path.exists():assert path.read_bytes()==data,path
    else:
        with path.open('xb') as f:
            assert f.write(data)==len(data)
            f.flush()
            os.fsync(f.fileno())
    assert sha(path)==hashlib.sha256(data).hexdigest()
    return sha(path)

def archive(path,obj):
    return put(path,jbytes(obj))

def registry():
    assert PLAN==read(HERE/'registration.json')['plan_sha256']==sha(HERE/'plan.md')
    assert DATA==sha(BASE/'data64.py')
    assert RUNTIME==sha(HERE/'xa64.py') and Path(rt.__file__).resolve()==HERE/'xa64.py'
    rec=read(BASE/'registration.json')
    assert rec['loader']==DATA and rec['base_plan']==sha(BASE/'plan.md')
    assert rec['above_threshold']==0 and rec['read_splits']==['train']
    old={p:sha(OLD/p) for p in ('fitA63.py','ground63.py','lean63.py','common63.py','continuity63.py')}
    old.update({'tools/wave62/'+p:sha(ROOT/'tools/wave62'/p) for p in ('common62.py','grid62.py')})
    assert all(sha(ROOT/p)==dig for p,dig in rec['evaluators'].items())
    params=dict(grid_n=len(MENU),grid=digest(MENU),schema='xa64.1',
                theta='fitA63.language',tree_n=64,depth=3,min_leaf=10,lr=.055,
                max_features=.45,seeds=[64001,64101],linear_L2=48,criteria=['M','S','W','filtered'],
                nested=['M','S'],versions=rec['trainer'],source_train=rec['registry'],assignments=rec['schemes'])
    scripts={q.name:sha(q) for q in sorted(HERE.glob('*.py'))}
    lock(HERE/'start.json',dict(utc=now(),plan=PLAN,registration=sha(HERE/'registration.json'),
                trainer=sha(Path(__file__)),source=DATA,global_plan=rec['base_plan'],
                global_registration=sha(BASE/'registration.json'),other_modules=old,
                scripts=scripts,evaluator=rec['evaluators'],parameters=params))
    archive(HERE/'menu.json',dict(menu=MENU,mix=rt.MIX,weights=rt.WEIGHT,cost=rt.COST))
    print('XA preregistration',PLAN,sha(HERE/'start.json'),now(),flush=True)
    g,none,train,splits,groups,receipt=source_train()
    assert none==[] and len(g)==551 and len(train)==2584 and len(groups)==533
    assert receipt['schemes']==rec['schemes']
    assert sum(bool(r['spans']) for r in g)==195
    assert sum(len(r['spans']) for r in g)==213
    above=sum(len(r['model_output'])>4096 or len(r['document_text'])>65536 for r in g)
    print('XA core over shared length limits',above,'of',len(g),flush=True)
    assert above==0
    assert sorted(j for z in groups for j in z)==list(range(len(g)))
    weights=[0.]*len(g)
    membership=[-1]*len(g)
    for k,grp in enumerate(groups):
        for i in grp:
            weights[i]=1./len(grp)
            membership[i]=k
    assert abs(math.fsum(weights)-len(groups))<1e-10
    fold={}
    keys=[data_keys(r) for r in g]
    for s,f in splits.items():
        for k in range(5):
            a,c,t=role(f,k)
            aa,cc,tt=[set().union(*(keys[i] for i in ix)) for ix in (a,c,t)]
            assert not (aa&cc or aa&tt or cc&tt)
            ag,cg,tg=[{membership[j] for j in ix} for ix in (a,c,t)]
            assert not (ag&cg or ag&tg or cg&tg)
            fold[s+str(k)]={key:dict(rows=len(idx),components=len(group),indices=digest(idx))
                for key,idx,group in zip('ACT',(a,c,t),(ag,cg,tg))}
    archive(HERE/'local/fold-indices.json',dict(groups=membership,splits=splits))
    lock(HERE/'isolation.json',dict(start=sha(HERE/'start.json'),schemes=rec['schemes'],folds=fold,
               pairs=len(g),components=len(groups),over_limits=above,indices=sha(HERE/'local/fold-indices.json'),
               intersections=0,positive=195,spans=213))
    return g,splits,weights

def _predict_output(tr,x,lr):
    spec=tr.tree_
    out=[]
    vals={}
    for j,feat in enumerate(spec.feature):
        if feat<0:
            leaf=tuple(int(round(float(v)*lr*1000000.)) for v in spec.value[j].ravel())
            out.append([-1,*leaf])
            vals[j]=leaf
        else:
            assert spec.children_left[j]==j+1
            out.append([int(feat),math.floor(spec.threshold[j]),int(spec.children_right[j])])
    update=np.array([vals[j] for j in tr.apply(x)],np.int64)
    reference=tr.predict(x).reshape(update.shape)*lr
    assert np.max(np.abs(update/1000000.-reference))<=.000000500001
    return out,update

def boost(features,y,weights,seed):
    x=np.asarray(features,np.float64)
    assert np.max(np.abs(x))<2**24 and np.array_equal(x,np.rint(x))
    target=np.asarray(y,np.float64).reshape(len(features),-1)
    w=np.asarray(weights,np.float64)
    assert len(x)==len(y)==len(w) and np.min(w)>0
    scale=1000000.
    init=np.rint(np.average(target,axis=0,weights=w)*scale).astype(np.int64)
    pred=np.tile(init,(len(features),1))
    ensemble=[]
    for j in range(64):
        tr=DecisionTreeRegressor(max_depth=3,min_samples_leaf=10,max_features=.45,splitter='best',
                                 criterion='squared_error',random_state=seed+j)
        residual=target-pred/scale
        tr.fit(x,residual.ravel() if residual.shape[1]==1 else residual,sample_weight=w)
        tree,delta=_predict_output(tr,x,.055)
        pred+=delta
        ensemble.append(tree)
    result=[init.tolist(),ensemble]
    direct=np.array([rt._tree(result,row) for row in features])
    assert np.array_equal(direct,pred/scale)
    ev=dict(model=digest(result),dims=x.shape,outputs=target.shape[1],max_export_err=0,
            design=hashlib.sha256(x.tobytes()+target.tobytes()+w.tobytes()).hexdigest(),
            nodes=sum(len(t) for t in ensemble),steps=len(ensemble),seed=seed)
    return result,ev

def linear(features,target,weights):
    x=np.asarray(features,np.float64)/4096.
    wt=np.asarray(weights,np.float64)
    y=np.asarray(target,np.float64)
    m=np.average(x,weights=wt,axis=0)
    sigma=np.sqrt(np.average((x-m)**2,weights=wt,axis=0))
    inv=1./np.maximum(.05,sigma)
    design=np.c_[np.clip((x-m)*inv,-3.,3.),np.ones(len(features))]
    def obj(v):
        score=design@v
        value=float(wt@(np.logaddexp(score,0.)-score*y)+24.*(v[:-1]@v[:-1]))
        gradient=design.T@(wt*(expit(score)-y))
        gradient[:-1]+=48.*v[:-1]
        return value,gradient
    res=minimize(obj,np.zeros(design.shape[1]),jac=True,method='L-BFGS-B',
                 options=dict(maxiter=500,ftol=1e-13,gtol=1e-7))
    assert res.success and np.all(np.isfinite(res.x)) and max(abs(res.jac))<=.001,res.message
    linear_model=m.tolist(),inv.tolist(),res.x.tolist()
    pred=np.array([rt._logistic(linear_model,row) for row in features])
    err=float(np.max(abs(pred-expit(design@res.x))))
    assert err<1e-10
    return linear_model,dict(model=digest(linear_model),loss=float(res.fun),it=int(res.nit),
             gradient=float(np.max(abs(res.jac))),max_export_err=err)

def samples(g):
    blocks=[]
    n=0
    for r in g:
        doc,a=r['document_text'],r['model_output']
        raw=rt.prepare64(doc,a)
        old=list(lean63.prepare(a,doc))
        assert len(raw)==len(old)==1
        for (b,rows,*_),other in zip(raw,old,strict=True):
            assert {k:v for k,v in b.items() if k!='witness'}==other[0] and rows==other[1]
            n+=len(rows)
        blocks.append(raw[0])
    assert n==20836
    print('XA static LM indices match wave 63, tokens',n,flush=True)
    return blocks

def design(g,blocks,i,theta):
    item=rt.design64(g[i]['model_output'],blocks[i],theta)
    ref=ground63.channels(blocks[i][0]['lm'],theta)
    assert item[-1]==ref and len(ref)==item[-2] and all(len(t)==5 for t in ref)
    return item

def train(g,blocks,index,weights):
    lm=[t for j in index for t in blocks[j][0]['lm']]
    theta,receipt=language(lm)
    x=[];y=[];wt=[]
    z=[];u=[];v=[]
    for i in index:
        r=g[i]
        vec,actions,h,force,n,ch=design(g,blocks,i,theta)
        x.append(vec);y.append(int(bool(r['spans'])));wt.append(weights[i])
        if not r['spans']:continue
        for spans,b,local in actions:
            cnt=contribution(r,spans)
            assert cnt[12]+cnt[13]==b and cnt[8]+cnt[9]==len(spans) and cnt[16]==1
            z.append(local)
            u.append((cnt[0],cnt[1],cnt[8],cnt[12]/b))
            v.append(weights[i]/len(actions))
    response,rpf=boost(x,y,wt,64001)
    linear_m,lpf=linear(x,y,wt)
    action,apf=boost(z,u,v,64101)
    model=dict(schema='xa64.1',theta=theta,response=response,linear=linear_m,action=action)
    meta=dict(indices=digest(index),n=len(index),language=receipt,theta=digest(theta),pair=rpf,
              linear=lpf,action=apf,sha=digest(model),positives=sum(y),effective_docs=math.fsum(wt))
    return model,meta

def fit(g,blocks,index,weights,key):
    model,meta=train(g,blocks,index,weights)
    rep,repmeta=train(g,blocks,index,weights)
    assert jbytes((model,meta))==jbytes((rep,repmeta))
    path=HERE/'models'/(key+'.json')
    checksum=archive(path,model)
    assert checksum==meta['sha'] and read(path)==json.loads(jbytes(rep))
    meta.update(repeat_exact=True,file=path.name)
    archive(HERE/'proof'/(key+'.json'),meta)
    print('XA fitted',key,meta['n'],meta['positives'],meta['action']['dims'],meta['sha'][:14],now(),flush=True)
    return read(path),meta

def row_grid(r,z):
    encode,mat=table(r)
    empty=encode(())
    code=[]
    for basis in ACTIONS:
        coords,gain,force=rt._best(z,basis)
        item=encode(coords)
        code.extend(item if force or gain>cut else empty for cut in rt.CUT)
    return mat()[np.asarray(code,dtype=np.int32)]

def pick_exact(arrays,policy='M',filtered=False):
    best=winner=None
    seen=set()
    for i in range(len(MENU)):
        if filtered and any(20*int(t[i,13])>7*int(t[i,13]+t[i,15]) or
                            10*int(t[i,17])>3*int(t[i,17]+t[i,19]) for t in arrays):continue
        identity=tuple(t[i,:24].tobytes() for t in arrays)
        if identity in seen:continue
        seen.add(identity)
        rank=rank63([unvec(t[i]) for t in arrays],policy)
        if best is None or rank>best:best=rank;winner=i
    return winner

def choose(grids,training):
    sums=[v.sum(axis=0,dtype=np.int64) for v in grids.values()]
    fixed={key:pick_exact(sums,key) for key in ['M','S','W']}
    fixed['filtered']=pick_exact(sums,'S',True)
    nested={p:{s:[pick_exact([grids[s][k]],p) for k in range(5)] for s in grids} for p in ('M','S')}
    chosen=list(dict.fromkeys(i for i in fixed.values() if i is not None))
    inds=sorted(set(chosen+sum([nested[p][s] for p in nested for s in grids],[])))
    lockrow=dict(utc=now(),start=sha(HERE/'start.json'),training=sha(HERE/'training.json'),
                 menu=sha(HERE/'menu.json'),chosen=fixed,frozen=chosen,nested=nested,
                 definitions={str(i):MENU[i] for i in inds},
                 C={s:{str(i):grids[s][:,i].sum(0).tolist() for i in chosen} for s in grids})
    return lock(HERE/'lock.json',lockrow)

def train_C(g,splits,weights,blocks):
    assignments={}
    statuses={}
    grids={}
    grid_hash={}
    for s,f in splits.items():
        buckets=np.zeros((5,len(MENU),25),dtype=np.int64)
        statuses[s]=[None]*len(g)
        for k in range(5):
            a,c,_=role(f,k)
            key=s+str(k)
            model,proof=fit(g,blocks,a,weights,key)
            assignments[key]=proof
            for i in c:
                assert statuses[s][i] is None
                statuses[s][i]=rt._scores(design(g,blocks,i,model['theta']),model)
                buckets[k]+=row_grid(g[i],statuses[s][i])
        grids[s]=buckets
        grid_hash[s]=archive(HERE/'grid'/(s+'-C.json'),buckets.tolist())
        assert all(t is not None for t in statuses[s])
    training=lock(HERE/'training.json',dict(utc=now(),start=sha(HERE/'start.json'),
        isolation=sha(HERE/'isolation.json'),schemes=read(HERE/'isolation.json')['schemes'],
        fits=assignments,grid=grid_hash,C_scores=digest(statuses)))
    selected=choose(grids,training)
    print('XA locked before T',selected['chosen'],sha(HERE/'lock.json'),now(),flush=True)
    return selected,grids,statuses

NAMES=('coverage','one','iou','tokens','answers','audit')
def results_table(results):
    buf=io.StringIO(newline='')
    writer=csv.writer(buf,lineterminator='\n')
    writer.writerow(['scheme','part','method','fold','option','metric','TP','FP','FN','TN','outside',
                     'precision','recall','f1','fpr','D','M1_M6'])
    def ratio(a,b):return str(Fraction(a,b) if b else Fraction(0))
    for scope,variants in results.items():
        s,side=scope.split('.')
        for name,trial in variants.items():
            for fold,raw in enumerate([*trial['folds'],trial['total']]):
                option=trial['options'][fold] if fold<5 else name if not name.startswith('nested') else ''
                f,g,h,q,r,v,j,o=scores(unvec(raw))
                d=min(f,g,h)>=Fraction(1,2) and max(q,r,v)<=Fraction(2,5)
                m=(j>=Fraction(11,20) and g>=Fraction(29,50) and h>=Fraction(13,20) and
                   q<=Fraction(7,20) and r<=Fraction(3,10) and v<=Fraction(1,5))
                for level,(tp,fp,fn,tn) in enumerate(unvec(raw)):
                    writer.writerow([s,side,name,fold if fold<5 else 'micro',option,NAMES[level],
                                     tp,fp,fn,'' if tn is None else tn,raw[24] if level==5 else '',
                                     ratio(tp,tp+fp),ratio(tp,tp+fn),ratio(2*tp,2*tp+fp+fn),
                                     ratio(fp,tn+fp) if tn is not None else '',d,m])
    return put(HERE/'counts.csv',buf.getvalue().encode('utf8'))

def fold_model(key,index):
    m=read(HERE/'models'/(key+'.json'))
    assert digest(m)==read(HERE/'proof'/(key+'.json'))['sha']
    return dict(m,recipe=MENU[index])

def measure(g,splits,blocks,dec,arrays,c_scores):
    assert dec==read(HERE/'lock.json')
    assert dec['training']==sha(HERE/'training.json')
    results={};forecast={}
    for s,f in splits.items():
        variants={str(i):[i]*5 for i in dec['frozen']}
        variants.update({'nested_'+p:dec['nested'][p][s] for p in dec['nested']})
        t_scores=[None]*len(g)
        for k in range(5):
            a,c,t=role(f,k)
            key=s+str(k)
            model=read(HERE/'models'/(key+'.json'))
            assert digest(model)==read(HERE/'training.json')['fits'][key]['sha']
            for i in t:
                assert t_scores[i] is None
                t_scores[i]=rt._scores(design(g,blocks,i,model['theta']),model)
        assert all(q is not None for q in t_scores)
        for side,values in [('C',c_scores[s]),('T',t_scores)]:
            assigned=[(j-(side=='C'))%5 for j in f]
            scope=s+'.'+side
            results[scope]={}
            forecast[scope]={}
            for label,options in variants.items():
                coords=[rt.choose64(x,MENU[options[k]]) for x,k in zip(values,assigned,strict=True)]
                for r,spans in zip(g,coords,strict=True):
                    assert all(0<=lo<=hi<len(r['model_output']) for lo,hi in spans)
                    assert all(t[1]<u[0] for t,u in zip(spans,spans[1:]))
                row=slim(test_set(g,coords,assigned))
                if side=='C':
                    for k,opt in enumerate(options):
                        assert tuple(arrays[s][k,opt])==tuple(row['folds'][k])
                assert all(sum(rr[j] for rr in row['folds'])==row['total'][j] for j in range(25))
                assert row['coords']==digest(coords)
                results[scope][label]=dict(row,options=options)
                forecast[scope][label]=coords
                print('XA',scope,label,brief(unvec(row['total'])),row['passed_folds'],flush=True)
    coords_hash=archive(HERE/'local/coords.json',forecast)
    csv_hash=results_table(results)
    lock(HERE/'results.json',dict(utc=now(),plan=PLAN,version='1.0.0',lock=sha(HERE/'lock.json'),
        levels=NAMES,metrics=results,csv=csv_hash,local_coords=coords_hash,
        note='Rows use six groups TP FP FN TN in level order plus outside. TN is undefined at the first three levels and has zero padding only.'))
    print('XA open folds complete',sha(HERE/'results.json'),now(),flush=True)

def final_fit(g,blocks,weights,dec):
    model,meta=fit(g,blocks,list(range(len(g))),weights,'full')
    export={}
    for idx in dec['frozen']:
        name='XA-'+str(idx)
        data=fold_model('full',idx)
        assert data['theta']==model['theta']
        path=HERE/'models'/(name+'.json')
        dig=archive(path,data)
        assert data==dict(model,recipe=MENU[idx])
        export[name]=dict(index=idx,recipe=MENU[idx],sha=dig,bytes=path.stat().st_size,
                          theta=digest(data['theta']),numerical=digest(model),runtime=RUNTIME)
    lock(HERE/'full.json',dict(utc=now(),complete_train=True,repeat=True,fit=meta,
              models=export,results=sha(HERE/'results.json'),lock=sha(HERE/'lock.json')))
    print('XA full models',list(export),sha(HERE/'full.json'),now(),flush=True)

def verify(g):
    import subprocess
    payload=jbytes([[r['document_text'],r['model_output']] for r in g])
    assert len(g)==551 and all(r['split']=='train' for r in g)
    outputs={}
    for exe in (Path(sys.executable),Path(os.environ['PY10'])):
        print('XA separate standard-library check',exe.name,sha(exe)[:12],now(),flush=True)
        job=subprocess.run([str(exe),'-I','-B','-S','-X','utf8',str(HERE/'check_xa.py')],
                           input=payload,stdout=subprocess.PIPE,stderr=subprocess.PIPE,cwd=HERE)
        if job.returncode:
            print('XA check exit',job.returncode,job.stderr.decode('utf8','replace')[-1250:],flush=True)
            raise RuntimeError('independent verification failed')
        summary=json.loads(job.stdout)
        assert summary['runtime']==RUNTIME and summary['rows']==len(g)
        assert summary['python'] in ('3.10.11','3.12.14')
        outputs[summary['python']]=summary
        print('XA independent check',summary['python'],summary['equal'],summary['tested'],now(),flush=True)
        archive(HERE/('standalone-'+summary['python']+'.json'),summary)
    assert len(outputs)==2
    assert len({q['coordinates'] for q in outputs.values()})==1
    lock(HERE/'complete.json',dict(utc=now(),start=sha(HERE/'start.json'),models=sha(HERE/'full.json'),
             results=sha(HERE/'results.json'),cross_version=True,standard_library=outputs,
             splits=['train'],held_access=False,val_access=False))
    print('XA complete',sha(HERE/'complete.json'),now(),flush=True)

def main():
    g,splits,weights=registry()
    blocks=samples(g)
    choices,arrays,c_scores=train_C(g,splits,weights,blocks)
    measure(g,splits,blocks,choices,arrays,c_scores)
    final_fit(g,blocks,weights,choices)
    verify(g)
if __name__=='__main__':main()
