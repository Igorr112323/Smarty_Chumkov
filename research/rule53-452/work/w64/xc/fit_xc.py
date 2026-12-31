"""XC frozen open-train fitting. CPU, one process, no evaluation outside the open core."""
from pathlib import Path
import csv, os, io, sys, json, itertools, math, hashlib
from fractions import Fraction
import numpy as np
from sklearn.tree import DecisionTreeRegressor


if not __debug__:raise RuntimeError('Assertions must be enabled')
HERE=Path(__file__).resolve().parent
BASE=Path(os.environ['WORK64']).resolve()
OLD=Path(os.environ['WORK63']).resolve()/'code'
assert HERE==BASE/'xc' and HERE==Path('F:/Smarty_Chumkov_work/work/w64/xc') and HERE.resolve()==HERE
sys.path[:0]=[str(HERE),str(BASE),str(OLD)]
from data64 import source_train
from common63 import digest,jbytes,sha,lock,read,now,role,rank63,ROOT,SCHEMES,slim,test_set,table,contribution,unvec,scores,brief
from common62 import data_keys
from fitA63 import language
import lean63
import ground63
import xc64 as rt
import align_xc as al
import teach_xc as te
sys.addaudithook(al.no_network)

PLAN='e95d850748f7faa6c0c28806b5875f17cb0df49871e7a173c36d3c50cb27d1e1'
DATA='112bb8673abb05b1478424662b9de0de13f493a757bc3966c8a206e939469145'
RUNTIME='654bf07c68b39c28d585641ace73f603d06457b144117e8423567950d505f5fa'
ACTIONS=list(itertools.product(range(4),range(len(rt.WEIGHT)),range(2),range(len(rt.COST))))
TEACH_MENU=[(*a,c) for a in ACTIONS for c in rt.CUT]
MENU=[(j,*row) for j in range(len(rt.BLENDS)) for row in TEACH_MENU]
assert len(MENU)==3120 and len(TEACH_MENU)==1040 and len(ACTIONS)==80 and len(rt.CUT)==13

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
    assert RUNTIME==sha(HERE/'xc64.py') and Path(rt.__file__).resolve()==HERE/'xc64.py'
    rec=read(BASE/'registration.json')
    assert rec['loader']==DATA and rec['base_plan']==sha(BASE/'plan.md')
    assert rec['above_threshold']==0 and rec['read_splits']==['train']
    old={p:sha(OLD/p) for p in ('fitA63.py','ground63.py','lean63.py','common63.py','continuity63.py')}
    old.update({'tools/wave62/'+p:sha(ROOT/'tools/wave62'/p) for p in ('common62.py','grid62.py')})
    assert all(sha(ROOT/p)==dig for p,dig in rec['evaluators'].items())
    params=dict(grid_n=len(MENU),grid=digest(MENU),schema='xc64.1',
                theta='fitA63.language',tree_n=64,depth=3,min_leaf=10,lr=.055,
                max_features=.45,seeds=[64201,64301],teacher_menus=3,teacher_grid=1040,blends=rt.BLENDS,teachers=te.TEACHERS,criteria=['M','S','W','filtered'],
                nested=['M','S'],versions=rec['trainer'],source_train=rec['registry'],assignments=rec['schemes'])
    checked=al.check_source()
    scripts={q.name:sha(q) for q in sorted(HERE.glob('*.py'))}
    lock(HERE/'start.json',dict(utc=now(),plan=PLAN,registration=sha(HERE/'registration.json'),
                trainer=sha(Path(__file__)),source=DATA,global_plan=rec['base_plan'],
                global_registration=sha(BASE/'registration.json'),other_modules=old,
                frozen_context=checked,scripts=scripts,evaluator=rec['evaluators'],parameters=params))
    archive(HERE/'menu.json',dict(menu=MENU,teacher=TEACH_MENU,blend=rt.BLENDS,weights=rt.WEIGHT,cost=rt.COST))
    print('XC preregistration',PLAN,sha(HERE/'start.json'),now(),flush=True)
    g,none,train,splits,groups,receipt=source_train()
    assert none==[] and len(g)==551 and len(train)==2584 and len(groups)==533
    assert receipt['schemes']==rec['schemes']
    assert sum(bool(r['spans']) for r in g)==195
    assert sum(len(r['spans']) for r in g)==213
    above=sum(len(r['model_output'])>4096 or len(r['document_text'])>65536 for r in g)
    print('XC core over shared length limits',above,'of',len(g),flush=True)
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
    print('XC static LM indices match wave 63, tokens',n,flush=True)
    return blocks

def design(g,blocks,i,theta):
    item=rt.design64(g[i]['model_output'],blocks[i],theta)
    ref=ground63.channels(blocks[i][0]['lm'],theta)
    assert item[-1]==ref and len(ref)==item[-2] and all(len(t)==5 for t in ref)
    return item

def row_grid(memo,z):
    encode,mat=memo
    empty=encode(())
    code=[]
    for basis in ACTIONS:
        coords,gain,force=rt._best(z,basis)
        item=encode(coords)
        code.extend(item if force or gain>cut else empty for cut in rt.CUT)
    return np.asarray(code,dtype=np.int32)

def pick_exact(arrays,policy='M',filtered=False):
    best=winner=None
    seen=set()
    for i in range(len(arrays[0])):
        if filtered and any(20*int(t[i,13])>7*int(t[i,13]+t[i,15]) or
                            10*int(t[i,17])>3*int(t[i,17]+t[i,19]) for t in arrays):continue
        identity=tuple(t[i,:24].tobytes() for t in arrays)
        if identity in seen:continue
        seen.add(identity)
        rank=rank63([unvec(t[i]) for t in arrays],policy)
        if best is None or rank>best:best=rank;winner=i
    return winner

NAMES=('coverage','one','iou','tokens','answers','audit')
def results_table(results,filename='counts.csv'):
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
    return put(HERE/filename,buf.getvalue().encode('utf8'))


def samples_for(g,blocks,features,ids,theta):
    result={}
    for i in ids:
        obs=design(g,blocks,i,theta)
        assert [(x[0],x[1]) for x in obs[1]]==features[3][i]
        result[i]=obs
    return result

def train(g,blocks,features,groups,idx,partition,weights,diagnostics):
    lm=[t for i in idx for t in blocks[i][0]['lm']]
    theta,receipt=language(lm)
    values=samples_for(g,blocks,features,idx,theta)
    labels=te.targets(g,idx,features[3])
    inner,hist=te.inner(features,idx,partition,labels,weights,groups)
    heads,stud=te.student(idx,values,labels,inner,weights,boost)
    teachers={};teacher_evidence={}
    if diagnostics:
        for kind in te.TEACHERS:
            teachers[kind],teacher_evidence[kind]=te.teach(kind,features,idx,labels,weights)
    model=dict(schema='xc64.1',theta=theta,heads=heads)
    evidence=dict(indices=digest(idx),n=len(idx),effective_docs=math.fsum(weights[i] for i in idx),
                  language=receipt,theta=digest(theta),students=stud,teachers=teacher_evidence,
                  inner=hist,nested_targets=digest(inner),labels=digest(labels),sha=digest(model))
    return model,teachers,evidence

def fit(g,blocks,features,groups,idx,partition,weights,key):
    def replay():
        return train(g,blocks,features,groups,idx,partition,weights,key!='full')
    model,teachers,receipt=replay()
    repeat,other,again=replay()
    # The receipts include hashes of all dense teacher parameters and predictions.
    assert jbytes((model,receipt))==jbytes((repeat,again)) and other.keys()==teachers.keys()
    path=HERE/'models'/(key+'.json')
    assert archive(path,model)==receipt['sha'] and read(path)==json.loads(jbytes(repeat))
    receipt.update(repeat_exact=True,file=path.name)
    archive(HERE/'proof'/(key+'.json'),receipt)
    print('XC fit',key,len(idx),receipt['sha'][:16],now(),flush=True)
    return read(path),teachers,receipt

def score(g,blocks,features,ids,model,teachers):
    values=samples_for(g,blocks,features,ids,model['theta'])
    precomputed={k:te.infer(k,teachers[k],features,ids) for k in teachers}
    rows={}
    for i in ids:
        v=values[i]
        students=[rt._scores(v,model['heads'][str(j)]) for j in range(3)]
        tests={kind:rt.direct64(v,*precomputed[kind][i]) for kind in teachers}
        rows[i]=(students,tests)
    return rows

def choose(grids,experts):
    sums=[v.sum(axis=0,dtype=np.int64) for v in grids.values()]
    fixed={key:pick_exact(sums,key) for key in ['M','S','W']}
    fixed['filtered']=pick_exact(sums,'S',True)
    nested={p:{s:[pick_exact([grids[s][k]],p) for k in range(5)] for s in grids} for p in ('M','S')}
    diagnostic=[]
    size=len(TEACH_MENU)
    for j in range(3):
        ar=[v[j*size:(j+1)*size] for v in sums]
        diagnostic.append(j*size+pick_exact(ar,'M'))
    assignment={}
    for kind in te.TEACHERS:
        local=experts[kind]
        chosen=pick_exact([w.sum(axis=0,dtype=np.int64) for w in local.values()],'M')
        per_fold={s:[pick_exact([local[s][k]],'M') for k in range(5)] for s in local}
        assignment[kind]=dict(fixed_M=chosen,nested_M=per_fold,
                             C={s:a[:,chosen].sum(0).tolist() for s,a in local.items()})
    frozen=list(dict.fromkeys(i for i in [*fixed.values(),*diagnostic] if i is not None))
    inds=sorted(set(frozen+sum([nested[p][s] for p in nested for s in grids],[])))
    lockrow=dict(utc=now(),start=sha(HERE/'start.json'),training=sha(HERE/'training.json'),
                 menu=sha(HERE/'menu.json'),chosen=fixed,frozen=frozen,nested=nested,
                 teachers=assignment,student_blend=diagnostic,definitions={str(i):MENU[i] for i in inds},
                 C={s:{str(i):grids[s][:,i].sum(0).tolist() for i in frozen} for s in grids})
    return lock(HERE/'lock.json',lockrow)

def train_C(g,blocks,features,splits,groups,weights):
    assignments={};students={};experts={tag:{} for tag in te.TEACHERS}
    held_models={}
    grid_hash={};diagnostic_hash={}
    c_scores={}
    for s,part in splits.items():
        for kind in te.TEACHERS:
            experts[kind][s]=np.zeros((5,len(TEACH_MENU),25),dtype=np.int64)
        students[s]=np.zeros((5,len(MENU),25),dtype=np.int64)
        c_scores[s]=[None]*len(g)
        for k in range(5):
            a,c,t=role(part,k)
            key=s+str(k)
            model,trainers,evidence=fit(g,blocks,features,groups,a,part,weights,key)
            held_models[key]=trainers
            assignments[key]=evidence
            prediction=score(g,blocks,features,c,model,trainers)
            for i in c:
                assert c_scores[s][i] is None
                c_scores[s][i]=prediction[i]
                all_heads,teacher=prediction[i]
                memo=table(g[i])
                codes=np.concatenate([row_grid(memo,z) for z in all_heads])
                by_teacher={tag:row_grid(memo,vec) for tag,vec in teacher.items()}
                counts=memo[1]()
                students[s][k]+=counts[codes]
                for tag,actions in by_teacher.items():
                    experts[tag][s][k]+=counts[actions]
        assert all(x is not None for x in c_scores[s])
        grid_hash[s]=archive(HERE/'grid'/(s+'-C.json'),students[s].tolist())
        diagnostic_hash[s]={tag:archive(HERE/'grid'/(tag+'-'+s+'-C.json'),parts[s].tolist())
                            for tag,parts in experts.items()}
    assert sum(len(q['inner']) for q in assignments.values())==30
    lock(HERE/'training.json',dict(utc=now(),start=sha(HERE/'start.json'),
          isolation=sha(HERE/'isolation.json'),schemes=read(HERE/'isolation.json')['schemes'],
          alignment=sha(HERE/'alignment.json'),fits=assignments,grid=grid_hash,
          teacher_grid=diagnostic_hash,C_scores=digest(c_scores)))
    selected=choose(students,experts)
    print('XC locked before T',selected['chosen'],selected['student_blend'],sha(HERE/'lock.json'),now(),flush=True)
    return selected,students,experts,c_scores,held_models

def assess(scope,g,assigned,label,options,states,grid,kind=''):
    s,side=scope.split('.')
    coords=[]
    for state,k in zip(states,assigned,strict=True):
        if kind:
            z=rt.choose64(state[1][kind],TEACH_MENU[options[k]])
        else:
            amount,*recipe=MENU[options[k]]
            z=rt.choose64(state[0][amount],recipe)
        coords.append(z)
    for r,spans in zip(g,coords,strict=True):
        assert all(0<=lo<=hi<len(r['model_output']) for lo,hi in spans)
        assert all(t[1]<u[0] for t,u in zip(spans,spans[1:]))
    row=slim(test_set(g,coords,assigned))
    if side=='C':
        for k,opt in enumerate(options):
            assert tuple(grid[s][k,opt])==tuple(row['folds'][k])
    assert all(sum(rr[j] for rr in row['folds'])==row['total'][j] for j in range(25))
    assert row['coords']==digest(coords)
    print('XC',scope,label,brief(unvec(row['total'])),row['passed_folds'],flush=True)
    return dict(row,options=options),coords

def measure(g,blocks,features,splits,dec,student_grids,teacher_grids,c_scores,trained):
    assert dec==read(HERE/'lock.json') and dec['training']==sha(HERE/'training.json')
    results={};forecast={};teacher_results={};teacher_coords={}
    for s,f in splits.items():
        variants={str(i):[i]*5 for i in dec['frozen']}
        variants.update({'nested_'+p:dec['nested'][p][s] for p in dec['nested']})
        t_scores=[None]*len(g)
        for k in range(5):
            _,_,t=role(f,k)
            key=s+str(k)
            model=read(HERE/'models'/(key+'.json'))
            assert digest(model)==read(HERE/'training.json')['fits'][key]['sha']
            scored=score(g,blocks,features,t,model,trained[key])
            for i in t:
                assert t_scores[i] is None
                t_scores[i]=scored[i]
        assert all(q is not None for q in t_scores)
        for side,values in [('C',c_scores[s]),('T',t_scores)]:
            assigned=[(j-(side=='C'))%5 for j in f]
            scope=s+'.'+side
            results[scope]={};forecast[scope]={}
            teacher_results[scope]={};teacher_coords[scope]={}
            for label,options in variants.items():
                row,coords=assess(scope,g,assigned,label,options,values,student_grids)
                results[scope][label]=row
                forecast[scope][label]=coords
            for tag,expert in dec['teachers'].items():
                for label,options in [(tag+'-M',[expert['fixed_M']]*5),('nested_'+tag+'-M',expert['nested_M'][s])]:
                    row,coords=assess(scope,g,assigned,label,options,values,teacher_grids[tag],tag)
                    teacher_results[scope][label]=row
                    teacher_coords[scope][label]=coords
    for name,report,coords in (('',results,forecast),('teacher-',teacher_results,teacher_coords)):
        coords_hash=archive(HERE/'local'/(name+'coords.json'),coords)
        csv_hash=results_table(report,name+'counts.csv')
        lock(HERE/(name+'results.json'),dict(utc=now(),plan=PLAN,version='1.0.0',lock=sha(HERE/'lock.json'),
            levels=NAMES,metrics=report,csv=csv_hash,local_coords=coords_hash,diagnostic=bool(name),
            note='Six groups of TP FP FN TN in level order plus outside. TN undefined with zero padding only at the first three levels.'))
    print('XC open folds complete',sha(HERE/'results.json'),sha(HERE/'teacher-results.json'),now(),flush=True)

def final_fit(g,blocks,features,splits,groups,weights,dec):
    model,_,proof=fit(g,blocks,features,groups,list(range(len(g))),splits['v7'],weights,'full')
    assert len(proof['inner'])==5 and proof['teachers']=={}
    export={}
    for idx in dec['frozen']:
        name='XC-'+str(idx)
        j=str(MENU[idx][0])
        data=dict(model,heads={j:model['heads'][j]},recipe=MENU[idx])
        path=HERE/'models'/(name+'.json')
        dig=archive(path,data)
        export[name]=dict(index=idx,recipe=MENU[idx],sha=dig,bytes=path.stat().st_size,
                          theta=digest(data['theta']),numerical=digest(data['heads']),runtime=RUNTIME)
    lock(HERE/'full.json',dict(utc=now(),complete_train=True,repeat=True,fit=proof,
              models=export,results=sha(HERE/'results.json'),lock=sha(HERE/'lock.json')))
    print('XC full models',list(export),sha(HERE/'full.json'),now(),flush=True)
def verify(g):
    import subprocess
    payload=jbytes([[r['document_text'],r['model_output']] for r in g])
    assert len(g)==551 and all(r['split']=='train' for r in g)
    outputs={}
    for exe in (Path(sys.executable),Path(os.environ['PY10'])):
        print('XC separate standard-library check',exe.name,sha(exe)[:12],now(),flush=True)
        job=subprocess.run([str(exe),'-I','-B','-S','-X','utf8',str(HERE/'check_xc.py')],
                           input=payload,stdout=subprocess.PIPE,stderr=subprocess.PIPE,cwd=HERE)
        if job.returncode:
            print('XC check exit',job.returncode,job.stderr.decode('utf8','replace')[-1250:],flush=True)
            raise RuntimeError('independent verification failed')
        summary=json.loads(job.stdout)
        assert summary['runtime']==RUNTIME and summary['rows']==len(g)
        assert summary['python'] in ('3.10.11','3.12.14')
        outputs[summary['python']]=summary
        print('XC independent check',summary['python'],summary['equal'],summary['tested'],now(),flush=True)
        archive(HERE/('standalone-'+summary['python']+'.json'),summary)
    assert len(outputs)==2
    assert len({q['coordinates'] for q in outputs.values()})==1
    lock(HERE/'complete.json',dict(utc=now(),start=sha(HERE/'start.json'),models=sha(HERE/'full.json'),
             results=sha(HERE/'results.json'),cross_version=True,standard_library=outputs,
             splits=['train'],held_access=False,val_access=False))
    print('XC complete',sha(HERE/'complete.json'),now(),flush=True)


def main():
    g,splits,weights=registry()
    texts=[(r['document_text'],r['model_output']) for r in g]
    inputs=al.inputs(texts,read(HERE/'start.json')['frozen_context'],put)
    blocks=samples(g)
    features=te.static(g,blocks,inputs)
    groups=read(HERE/'local/fold-indices.json')['groups']
    print('XC fixed proposals',len(features[3]),sum(map(len,features[3])),now(),flush=True)
    selected,arrays,compare,c,teachers=train_C(g,blocks,features,splits,groups,weights)
    measure(g,blocks,features,splits,selected,arrays,compare,c,teachers)
    final_fit(g,blocks,features,splits,groups,weights,selected)
    verify(g)
if __name__=='__main__':main()
