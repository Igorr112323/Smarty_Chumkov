"""XG 64. Learn a coupled decision policy on explicitly allowed training documents."""
from pathlib import Path
import csv,os,io,sys,json,itertools,math,hashlib
from fractions import Fraction
if not __debug__:raise RuntimeError('Assertions must be enabled')
def offline(event,args):
    if event in ('socket.connect','socket.bind','socket.getaddrinfo','socket.sendto'):
        raise RuntimeError('Offline execution only')
sys.addaudithook(offline)
import numpy as np
import scipy
HERE=Path(__file__).resolve().parent
BASE=Path(os.environ['WORK64']).resolve()
OLD=Path(os.environ['WORK63']).resolve()/'code'
assert HERE==BASE/'xg' and HERE==Path('F:/Smarty_Chumkov_work/work/w64/xg') and HERE.resolve()==HERE
sys.path[:0]=[str(HERE),str(BASE),str(OLD)]
from data64 import source_train
from common63 import digest,jbytes,sha,lock,read,now,role,rank63,ROOT,SCHEMES,slim,test_set,table,contribution,unvec,scores,brief
from common62 import data_keys
from fitA63 import language
import lean63
import ground63
import xg64 as rt
import policy_xg as opt

PLAN='5b198b5aceca8ce091633d3a23d8ad832881755837bc05d3d408c9e2faa45072'
DATA='112bb8673abb05b1478424662b9de0de13f493a757bc3966c8a206e939469145'
RUNTIME='ffb6f3e5ccffa847f91b107539bcb0c18267de3dcfd1f8759d94be61eda29a18'
HEADS=range(25)
MENU=list(itertools.product(HEADS,rt.ETAS,rt.COSTS,rt.CUT))
SECTOR=len(MENU)//len(opt.STYLES)
assert len(MENU)==2550 and SECTOR==510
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
    assert RUNTIME==sha(HERE/'xg64.py') and Path(rt.__file__).resolve()==HERE/'xg64.py'
    rec=read(BASE/'registration.json')
    assert rec['loader']==DATA and rec['base_plan']==sha(BASE/'plan.md')
    assert rec['above_threshold']==0 and rec['read_splits']==['train']
    old={p:sha(OLD/p) for p in ('fitA63.py','ground63.py','lean63.py','common63.py','continuity63.py')}
    old.update({'tools/wave62/'+p:sha(ROOT/'tools/wave62'/p) for p in ('common62.py','grid62.py')})
    assert all(sha(ROOT/p)==dig for p,dig in rec['evaluators'].items())
    assert all(os.environ[k]=='1' for k in ['OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS'])
    assert all(Path(os.environ[k]).drive=='F:' for k in ['TEMP','TMP','TMPDIR','XDG_CACHE_HOME'])
    params=dict(grid_n=len(MENU),grid=digest(MENU),schema='xg64.1',theta='fitA63.language',
                criteria=['M','S','W','filtered'],nested=['M','S'],styles=opt.STYLES,objective=opt.PARAMS,
                settings=opt.REGULARIZERS,grid_by_mode=SECTOR,versions=rec['trainer'],source_train=rec['registry'],
                assignments=rec['schemes'],numpy=np.__version__,scipy=scipy.__version__)
    scripts={q.name:sha(q) for q in sorted(HERE.glob('*.py'))}
    scripts['run_xg.ps1']=sha(HERE/'run_xg.ps1')
    lock(HERE/'start.json',dict(utc=now(),plan=PLAN,registration=sha(HERE/'registration.json'),
                trainer=sha(Path(__file__)),source=DATA,global_plan=rec['base_plan'],
                global_registration=sha(BASE/'registration.json'),other_modules=old,
                scripts=scripts,evaluator=rec['evaluators'],parameters=params))
    archive(HERE/'menu.json',dict(menu=MENU,styles=opt.STYLES,by_style=SECTOR,
            head_order=list(opt.REGULARIZERS)+['equal_mean'],eta=rt.ETAS,cost=rt.COSTS,cut=rt.CUT))
    print('XG preregistration',PLAN,sha(HERE/'start.json'),now(),flush=True)
    synthetic=opt.synthetic()
    archive(HERE/'synthetic.json',synthetic)
    print('XG mask verification',synthetic,flush=True)
    g,none,train,splits,groups,receipt=source_train()
    assert none==[] and len(g)==551 and len(train)==2584 and len(groups)==533
    assert receipt['schemes']==rec['schemes']
    assert sum(bool(r['spans']) for r in g)==195
    assert sum(len(r['spans']) for r in g)==213
    above=sum(len(r['model_output'])>4096 or len(r['document_text'])>65536 for r in g)
    print('XG core over shared length limits',above,'of',len(g),flush=True)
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
    print('XG static LM indices match wave 63, tokens',n,flush=True)
    return blocks

def design(g,blocks,i,theta):
    item=rt.design64(g[i]['model_output'],blocks[i],theta)
    ref=ground63.channels(blocks[i][0]['lm'],theta)
    assert item[-1]==ref and len(ref)==item[-2] and all(len(t)==5 for t in ref)
    validate_masks(blocks[i],item)
    return item

def validate_masks(block,item):
    mask=opt.mask_of(block)
    assert bool(mask[1])==bool(item[3]) and len(item[1])<=16
    assert bool(item[1])==bool(mask[1] or mask[2])
    for spans,b,_ in item[1]:
        opt.check_prediction(spans,mask)
        count=sum(any(x<=l and r<=y for x,y in spans) for l,r in block[0]['coords'])
        assert count==b
    if not mask[1]:opt.check_prediction((),mask)

def row_grid(memo,scores):
    encode,_=memo
    empty=encode(())
    code=[]
    for key in HEADS:
        z=scores[str(key)]
        for eta in rt.ETAS:
            coords,p,extra,force=rt._best(z,eta)
            item=encode(coords)
            for cost in rt.COSTS:
                gate=round(p-cost*extra,10)
                code.extend(item if force or gate>cut else empty for cut in rt.CUT)
    assert len(code)==len(MENU)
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


def train(g,blocks,idx,weights):
    lm=[t for i in idx for t in blocks[i][0]['lm']]
    theta,receipt=language(lm)
    values={i:design(g,blocks,i,theta) for i in idx}
    scales,heads,proof=opt.train(g,idx,values,weights)
    model=dict(schema='xg64.1',theta=theta,heads=heads,scales=scales)
    evidence=dict(indices=digest(idx),n=len(idx),effective_docs=math.fsum(weights[i] for i in idx),
                  language=receipt,theta=digest(theta),policy=proof,sha=digest(model))
    return model,evidence

def fit(g,blocks,idx,weights,key):
    model,receipt=train(g,blocks,idx,weights)
    repeat,again=train(g,blocks,idx,weights)
    assert jbytes((model,receipt))==jbytes((repeat,again))
    path=HERE/'models'/(key+'.json')
    assert archive(path,model)==receipt['sha'] and read(path)==json.loads(jbytes(repeat))
    receipt.update(repeat_exact=True,file=path.name)
    archive(HERE/'proof'/(key+'.json'),receipt)
    details=receipt['policy']['details'].values()
    error=max(max(row.get('gradient_errors',[0])) for row in details)
    print('XG fit',key,len(idx),receipt['sha'][:16],f'max derivative error {error:.2e}',now(),flush=True)
    return read(path),receipt

def score(g,blocks,ids,model):
    return {i:rt.scores64(design(g,blocks,i,model['theta']),model) for i in ids}

def choose(grids):
    sums=[v.sum(axis=0,dtype=np.int64) for v in grids.values()]
    fixed={key:pick_exact(sums,key) for key in ['M','S','W']}
    fixed['filtered']=pick_exact(sums,'S',True)
    nested={p:{s:[pick_exact([grids[s][k]],p) for k in range(5)] for s in grids} for p in ('M','S')}
    modes={}
    for j,style in enumerate(opt.STYLES):
        ar=[v[j*SECTOR:(j+1)*SECTOR] for v in sums]
        modes[style]=j*SECTOR+pick_exact(ar,'M')
    frozen=list(dict.fromkeys(i for i in [*fixed.values(),*modes.values()] if i is not None))
    inds=sorted(set(frozen+sum([nested[p][s] for p in nested for s in grids],[])))
    lockrow=dict(utc=now(),start=sha(HERE/'start.json'),training=sha(HERE/'training.json'),
                 menu=sha(HERE/'menu.json'),chosen=fixed,frozen=frozen,nested=nested,
                 modes=modes,definitions={str(i):MENU[i] for i in inds},
                 C={s:{str(i):grids[s][:,i].sum(0).tolist() for i in frozen} for s in grids})
    return lock(HERE/'lock.json',lockrow)

def train_C(g,blocks,splits,weights):
    assignments={};grids={};grid_hash={};c_scores={}
    for s,part in splits.items():
        grids[s]=np.zeros((5,len(MENU),25),dtype=np.int64)
        c_scores[s]=[None]*len(g)
        for k in range(5):
            a,c,_=role(part,k)
            key=s+str(k)
            model,evidence=fit(g,blocks,a,weights,key)
            assignments[key]=evidence
            prediction=score(g,blocks,c,model)
            for i in c:
                assert c_scores[s][i] is None
                c_scores[s][i]=prediction[i]
                memo=table(g[i])
                codes=row_grid(memo,prediction[i])
                matrix=memo[1]()
                grids[s][k]+=matrix[codes]
        assert all(x is not None for x in c_scores[s])
        grid_hash[s]=archive(HERE/'grid'/(s+'-C.json'),grids[s].tolist())
    lock(HERE/'training.json',dict(utc=now(),start=sha(HERE/'start.json'),
          isolation=sha(HERE/'isolation.json'),schemes=read(HERE/'isolation.json')['schemes'],
          masks=sha(HERE/'synthetic.json'),fits=assignments,grid=grid_hash,C_scores=digest(c_scores)))
    selected=choose(grids)
    print('XG locked before T',selected['chosen'],selected['modes'],sha(HERE/'lock.json'),now(),flush=True)
    return selected,grids,c_scores

def assess(scope,g,masks,assigned,label,options,states,grid):
    s,side=scope.split('.')
    coords=[]
    for state,k in zip(states,assigned,strict=True):
        z=rt.choose64(state,MENU[options[k]])
        coords.append(z)
    for r,spans,flags in zip(g,coords,masks,strict=True):
        assert all(0<=lo<=hi<len(r['model_output']) for lo,hi in spans)
        opt.check_prediction(spans,flags)
    row=slim(test_set(g,coords,assigned))
    if side=='C':
        for k,option in enumerate(options):
            assert tuple(grid[s][k,option])==tuple(row['folds'][k])
    assert all(sum(rr[j] for rr in row['folds'])==row['total'][j] for j in range(25))
    assert row['coords']==digest(coords)
    print('XG',scope,label,brief(unvec(row['total'])),row['passed_folds'],flush=True)
    by_fold=[opt.inventory([m for m,h in zip(masks,assigned) if h==k]) for k in range(5)]
    return dict(row,options=options,masks=opt.inventory(masks),fold_masks=by_fold),coords

def measure(g,blocks,splits,dec,grids,c_scores):
    assert dec==read(HERE/'lock.json') and dec['training']==sha(HERE/'training.json')
    results={};forecast={}
    masks=[opt.mask_of(block) for block in blocks]
    for s,f in splits.items():
        variants={str(i):[i]*5 for i in dec['frozen']}
        variants.update({'nested_'+p:dec['nested'][p][s] for p in dec['nested']})
        t_scores=[None]*len(g)
        for k in range(5):
            _,_,t=role(f,k)
            key=s+str(k)
            model=read(HERE/'models'/(key+'.json'))
            assert digest(model)==read(HERE/'training.json')['fits'][key]['sha']
            scored=score(g,blocks,t,model)
            for i in t:
                assert t_scores[i] is None
                t_scores[i]=scored[i]
        assert all(q is not None for q in t_scores)
        for side,values in [('C',c_scores[s]),('T',t_scores)]:
            assigned=[(j-(side=='C'))%5 for j in f]
            scope=s+'.'+side
            results[scope]={};forecast[scope]={}
            for label,options in variants.items():
                row,coords=assess(scope,g,masks,assigned,label,options,values,grids)
                results[scope][label]=row
                forecast[scope][label]=coords
    coords_hash=archive(HERE/'local'/'coords.json',forecast)
    csv_hash=results_table(results)
    lock(HERE/'results.json',dict(utc=now(),plan=PLAN,version='1.0.0',lock=sha(HERE/'lock.json'),
         levels=NAMES,metrics=results,csv=csv_hash,local_coords=coords_hash,diagnostic=False,
         note='Six groups of TP FP FN TN in level order plus outside. TN undefined with zero padding only at the first three levels.'))
    print('XG open folds complete',sha(HERE/'results.json'),now(),flush=True)

def final_fit(g,blocks,weights,dec):
    model,proof=fit(g,blocks,list(range(len(g))),weights,'full')
    export={}
    for idx in dec['frozen']:
        name='XG-'+str(idx)
        j=str(MENU[idx][0])
        data=dict(model,heads={j:model['heads'][j]},recipe=MENU[idx])
        path=HERE/'models'/(name+'.json')
        dig=archive(path,data)
        export[name]=dict(index=idx,recipe=MENU[idx],sha=dig,bytes=path.stat().st_size,
                          theta=digest(data['theta']),numerical=digest(data['heads']),
                          scales=digest(data['scales']),runtime=RUNTIME)
    lock(HERE/'full.json',dict(utc=now(),complete_train=True,repeat=True,fit=proof,
              models=export,results=sha(HERE/'results.json'),lock=sha(HERE/'lock.json')))
    print('XG full models',list(export),sha(HERE/'full.json'),now(),flush=True)

def main():
    g,splits,weights=registry()
    blocks=samples(g)
    selected,grids,c=train_C(g,blocks,splits,weights)
    measure(g,blocks,splits,selected,grids,c)
    final_fit(g,blocks,weights,selected)
if __name__=='__main__':main()
