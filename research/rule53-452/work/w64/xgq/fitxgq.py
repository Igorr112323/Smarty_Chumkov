"""Open train only. Learn the XGQ partial-error policy and reproduce all active controls."""
from pathlib import Path
import sys,os,shutil,collections,itertools,subprocess,math,importlib.util,time,hashlib
D=Path(__file__).resolve().parent;W=D.parent
Z=W/'xz';E=W/'xge';J=W/'xgj';N=W/'xgn'
assert D==Path('F:/Smarty_Chumkov_work/work/w64/xgq') and D==Path.cwd() and __debug__
assert Path(os.environ['WORK64'])==W and sys.version_info[:3]==(3,12,14) and sys.dont_write_bytecode
assert all(os.environ[k]=='1' for k in ('OMP_NUM_THREADS','MKL_NUM_THREADS','OPENBLAS_NUM_THREADS','NUMEXPR_NUM_THREADS'))
assert all(Path(os.environ[k]).resolve().is_relative_to(D) for k in ('TMP','TEMP','TMPDIR'))
def boundary(event,args):
    if event in ('socket.connect','socket.bind','socket.getaddrinfo','os.system','socket.sendto'):raise PermissionError('XGQ offline')
    if event=='open' and not isinstance(args[0],int) and args[2]&(os.O_WRONLY|os.O_RDWR|os.O_TRUNC|os.O_CREAT|os.O_APPEND):
        p=Path(os.fsdecode(args[0])).resolve()
        if os.fsdecode(args[0]).casefold()!=os.devnull.casefold() and not p.is_relative_to(D):raise PermissionError('XGQ scope')
sys.addaudithook(boundary)
sys.path[:0]=[str(D),str(W),str(Z),str(E),str(N)]
from flow64 import *
from common62 import data_keys
N=W/'xgn'
assert sha(D/'plan.md')=='ba62440446e5935e6579953af8f59e66e4dbe2d83cc656d2c4041c8071897b09'
assert sha(D/'registration.json')=='7e743d406efb05f7a712bda362069bf70e44373df5232eec4d4d90d6105dff98'
reg=read(D/'registration.json')
pinned={'plan':D/'plan.md','context':D/'context.ps1','base':W/'plan.md','registration':W/'registration.json',
   'review':W/'review/plan.md','qualification':W/'qualification/plan.md','work':W/'review/status-301415.json',
   'remote':W/'review/github-301409.json','loader':W/'data64.py','flow':W/'flow64.py','register':D/'registerxgq.py',
   'decompose':W/'review/decompose/complete.json','observer':W/'xge/observe.py',
   'xgj_results':W/'xgj/results.json','xgj_lock':W/'xgj/lock.json','xgj_full':W/'xgj/full.json',
   'xgj_start':W/'xgj/start.json','xgj_fit':W/'xgj/fitxgj.py','xgj_runtime':W/'xgj/xgj64.py',
   **{fam:W/fam/'complete.json' for fam in ['xx','xga','xz','xgd','xge','xgc','xgj','xgk','xgi','xgn']}}
pinned.update({'xgn_'+n.replace('/','_').replace('.','_'):N/n for n in ('fitxgn.py','lossxgn.py','xgnlex.py','xgn64.py','slot64.py','registration.json','start.json','training.json','lock.json','full.json','results.json','RECEIPT.json','compare.json','bounds.json','p81/complete.json')})
for f,h in read(N/'RECEIPT.json')['files'].items():assert sha(N/f)==h,f
for k,p in pinned.items():assert sha(p)==reg[k]
git=read(pinned['work'])
assert [reg[k] for k in ('tree','branch','head')]==[git[k] for k in ('tree','branch','head')]
assert git['n']==608 and git['head']==read(W/'registration.json')['base']
for rel,h in git['evaluation'].items():assert sha(ROOT/rel)==h
assert sha(Z/'fit_xz.py')=='607d1baddb3b0fb7790985a0b149d9600b9033a0c36bbb33c14f46cb8c13faad'
assert sha(E/'complete.json')=='8769abd992e533a9be5c45b3e34518b21a5134c1c713176223afbf91d6538f23'
for sub in (Z,E,J,N):
    complete=read(sub/'complete.json')
    assert sha(sub/'results.json')==complete['results'] and sha(sub/'start.json')==complete['start']
    assert sha(sub/'full.json')==complete['models'] and complete['cross_version']
    assert not complete['val_access'] and not complete['held_access']
    for f,h in read(sub/'start.json')['inputs'].items():assert sha(W/f)==h
import fit_xz as train
from fit_xz import disjoint,lossxx
import observe as observer
import lossxgn as loss
import lossxgq as newloss
assert Path(loss.__file__).resolve()==N/'lossxgn.py'
assert Path(newloss.__file__).resolve()==D/'lossxgq.py'
assert observer.equivalent() and Path(observer.__file__).resolve()==E/'observe.py'
assert Path(train.__file__).resolve()==Z/'fit_xz.py'
for p in sorted((N/'core/spanver').glob('*.py')):
    assert sha(p)==read(N/'RECEIPT.json')['files'][p.relative_to(N).as_posix()]
    save_bytes(D/'core/spanver'/p.name,p.read_bytes())
save_bytes(D/'core/spanver/xgq64.py',(D/'xgq64.py').read_bytes())
spec=importlib.util.spec_from_file_location('xgncore',D/'core/spanver/__init__.py')
pkg=importlib.util.module_from_spec(spec)
sys.modules['xgncore']=pkg
spec.loader.exec_module(pkg)
from xgncore import xgq64 as rt
assert Path(rt.__file__).resolve()==D/'core/spanver/xgq64.py'
MENU=rt.menu64()
assert len(MENU)==len(set(MENU))==reg['count']==655
CONTROL=(('xx',1208),('xga',159),('xgd',523),('xz',2901),('xge',15),('xgj',799),('xgn',81))

def init():
    sources=['plan.md','registration.json','context.ps1','fitxgq.py','lossxgq.py','xgq64.py',
             'proofxgq.py','checkxgq.py','synthetic.json','exercisexgq.py']
    paths=[D/p for p in sources]+list(pinned.values())
    paths+=sorted((D/'core/spanver').glob('*.py'))
    for base in (Z,E,J,N):
        paths+=[W/p for p in read(base/'start.json')['inputs']]
        paths+=[base/p for p in ('complete.json','full.json','isolation.json','auxiliary.json','results.json','lock.json','menu.json','plan.md','start.json','registration.json','training.json')]
        paths+=[base/'models'/(tag+'.json') for tag in ['full']+[s+str(k) for s in ('v7','gkf') for k in range(5)]]
    for fam,num in CONTROL:
        paths+=[W/fam/p for p in ('results.json','lock.json','complete.json','full.json','training.json','start.json')]
    proof=read(D/'synthetic.json')
    for name,h in proof['files'].items():assert sha(D/name)==h
    choices=[read(W/fam/'lock.json')['definitions'][str(i)] for fam,i in CONTROL]
    assert choices==[[2,1,1,0,1,1,2],[0,12,0,.70,2,3],[0,0,2,0,2,2,3],list(rt.j.CTRL),[2,-1,0,0,0],list(rt.parent.PARENT),list(rt.PARENT)]
    versions=[sha(Path(p)) for p in (os.environ['PY10'],sys.executable)]
    assert versions==reg['versions']
    meta=dict(controls=CONTROL,control_recipes=choices,shapes=rt.SHAPES,votes=rt.VOTES,protection=rt.PROTECT,cost=rt.DEAD,
              ridge=rt.RIDGE,versions=versions,observer=observer.equivalent(),source_XZ=train.checks(),
              enrollment='Training core only. v26 exclusively for internal ranking in XX')
    return begin(D,MENU,paths,meta)
def isolation(g,splits,groups,receipt):
    assert len(g)==551 and len(groups)==533 and sum(len(r['spans']) for r in g)==213
    assert all(r['split']=='train' for r in g)
    assert receipt['schemes']==read(W/'registration.json')['schemes']
    assert sum(bool(r['spans']) for r in g)==195
    above=sum(len(r['model_output'])>4096 or len(r['document_text'])>65536 for r in g)
    assert not above
    weights={i:1./len(group) for group in groups for i in group}
    ids={i:h for h,group in enumerate(groups) for i in group}
    keys=[data_keys(r) for r in g]
    assert sorted(ids)==list(range(len(g)))
    result={}
    for scheme,fold in splits.items():
        for k in range(5):
            a,c,t=role(fold,k)
            for x,y in ((a,c),(c,t),(a,t)):disjoint(x,y,ids,keys)
            result[scheme+str(k)]={label:dict(indices=digest(v),rows=len(v),components=len({ids[i] for i in v}))
                                    for label,v in zip('ACT',(a,c,t))}
    lock(D/'isolation.json',dict(start=sha(D/'start.json'),pairs=551,components=len(groups),positive=195,
         spans=213,folds=result,schemes=receipt['schemes'],over_limits=above,intersections=0))
    write_json(D/'local/fold-indices.json',dict(splits=splits,groups=[ids[i] for i in range(len(g))]))
    return weights,ids,keys

def check_eligibility(aux,splits):
    expected={'v7':[141,136,135,148,145],'gkf':[143,159,152,142,135]}
    saved={}
    for s,f in splits.items():
        saved[s]=[]
        for k in range(5):
            tr,cal,test=role(f,k)
            allowed=aux.compatible(tr)
            assert len(allowed)==expected[s][k]
            by=[]
            for j in sorted(set(f[i] for i in tr)):
                inner=[i for i in tr if f[i]!=j]
                rows=aux.compatible(inner)
                assert set(rows)<=set(allowed)
                by.append(dict(excluded=j,n=len(inner),n_aux=len(rows),ids=digest(rows)))
            saved[s].append(dict(A=len(tr),C=len(cal),T=len(test),aux=len(allowed),ids=digest(allowed),inner=by))
    allrows=aux.compatible(list(range(551)))
    assert allrows==list(range(395))
    full=[len(aux.compatible([i for i in range(551) if splits['v7'][i]!=k])) for k in range(5)]
    proof=aux.summary(saved);proof.update(fit_full_aux=395,fit_full_exclusions=full,start=sha(D/'start.json'))
    reference=read(W/'xx/isolation.json')
    assert {k:v for k,v in reference.items() if k!='start'}=={k:v for k,v in proof.items() if k!='start'}
    write_json(D/'auxiliary.json',proof)
    print('XGQ v26 isolation for XX',expected,'full',full,now(),flush=True)



import xgnlex as lex
source_text=(J/"fitxgj.py").read_text("utf-8")
original=source_text[source_text.index("from scipy.optimize import minimize"):source_text.index("def onefit(")].strip()
assert Path(lex.__file__).resolve()==N/"xgnlex.py" and (N/"xgnlex.py").read_text("utf-8").strip().endswith(original)

def onefit(tag,marks,*args):
    idx,part,g,weights,ids,keys=args[:6]
    lexical=lex.Capture(idx,part,g,weights,ids,keys)
    witness=loss.Capture(rt.parent,idx,g,weights,marks)
    partial=newloss.Capture(rt,idx,part,g,weights,ids,keys,marks)
    def receive(*row):
        lexical(*row);witness(*row);partial(*row)
    prior,history=observer.fit(tag,*args,receive)
    entry=train.expectation(tag,'xz')
    assert jbytes(history)==jbytes(entry['details'])
    assert entry['sha256']==sha(Z/'models'/(tag+'.json')) and entry['fit_rows']==digest(idx)
    assert jbytes(prior)==jbytes(read(Z/'models'/(tag+'.json')))==jbytes(read(W/'xgd/models'/(tag+'.json')))
    enhanced=read(E/'models'/(tag+'.json'))
    assert jbytes(prior)==jbytes({k:v for k,v in enhanced.items() if k!='benefit'})
    for p in history['first_level']:
        inside=[i for i in idx if part[i]!=p['part']]
        excluded=[i for i in idx if part[i]==p['part']]
        assert p['inside']==digest(inside) and digest(excluded)==p['excluded']
        assert not set(inside)&set(excluded) and p['parent']['unchanged_labels']
    numbers,notes=lexical.learn()
    parent=dict(prior,**numbers)
    jlog=read(J/'full.json')['complete_train'] if tag=='full' else read(J/'training.json')['folds'][tag]
    assert jlog['twice'] and jlog['fit_rows']==digest(idx) and jlog['sha256']==sha(J/'models'/(tag+'.json'))
    assert jbytes(parent)==jbytes(read(J/'models'/(tag+'.json')))
    details=dict(sha_xz=entry['sha256'],original=history,pooled=notes)
    assert jbytes(details)==jbytes(jlog['details'])
    additions,report=witness.learn()
    nmodel=dict(parent,witness=additions)
    nlog=read(N/'progress'/(tag+'.json'))
    assert nlog['twice'] and nlog['fit_rows']==digest(idx) and nlog['sha256']==sha(N/'models'/(tag+'.json'))
    assert jbytes(nmodel)==jbytes(read(N/'models'/(tag+'.json')))
    note=dict(details,sha_xgj=jlog['sha256'],conditional=report)
    assert jbytes(note)==jbytes(nlog['details'])
    more,proof=partial.learn()
    return dict(nmodel,partial=more),dict(note,sha_xgn=nlog['sha256'],partial=proof)

def twice(tag,marks,*args):
    assert shutil.disk_usage(D).free>1024**3,'Check free space on F before training'
    path=D/'models'/(tag+'.json')
    stamp=D/'progress'/(tag+'.json')
    if stamp.exists():
        log=read(stamp)
        assert log['start']==sha(D/'start.json') and log['twice'] and log['fit_rows']==digest(args[0])
        assert log['sha256']==sha(path)
        return read(path),log
    model,info=onefit(tag,marks,*args)
    other,proof=onefit(tag,marks,*args)
    assert jbytes((model,info))==jbytes((other,proof))
    recorded=write_json(path,model)
    log=dict(sha256=recorded,fit_rows=digest(args[0]),twice=True,details=info,n=len(args[0]),start=sha(D/'start.json'))
    write_json(stamp,log)
    print('XGQ',tag,'two fits','rows',info['partial']['eligible'],'trials',[p['n'] for p in info['partial']['policies']],
            recorded[:14],now(),flush=True)
    return model,log

def calc_grid(g,view,ids):
    matrix=np.zeros((len(MENU),25),dtype=np.int32)
    for i in ids:
        code,mat=table(g[i])
        seq,op=view[i];assert len(seq)==1
        index={}
        values=[]
        for rec in MENU:
            out=rt.decide64(seq,op,rec)
            if out not in index:index[out]=code(out)
            values.append(index[out])
        vals=mat()[values]
        controls=vals[:7,16:20]
        for parent,indices in KEEP.items():
            assert np.all(vals[indices,16:20]==controls[parent])
        matrix+=vals
    return matrix
KEEP={6-b:np.asarray([i for i,x in enumerate(MENU) if x[0]==b and x[-1]==0],dtype=np.int32) for b in range(2)}
assert all(len(v)==81 for v in KEEP.values())
def diagnostics(arrays):
    result={fam+str(num):[j] for j,(fam,num) in enumerate(CONTROL)}
    ids=list(range(7,655));result.update(new_M=ids)
    axes=[('parent',0,2),('shape',1,3),('votes',2,3),('guard',3,3),('gap',4,3),('mode',5,4)]
    for name,col,n in axes:
        for value in range(n):result[name+str(value)]=[i for i in ids if MENU[i][col]==value]
    best=choose([a.sum(axis=0,dtype=np.int64) for a in arrays.values()],ids,'M')
    for name,col,n in (axes[1],axes[2],axes[3],axes[5]):
        for value in range(n):
            trial=list(MENU[best]);trial[col]=value
            result['paired_'+name+str(value)]=[MENU.index(tuple(trial))]
    return result

def check(g,splits):
    payload=jbytes(dict(data=[[row['document_text'],row['model_output']] for row in g],splits=splits))
    out={}
    locked=read(D/'lock.json')
    expected={k+'|'+j:h['coords'] for k,scope in read(D/'results.json')['metrics'].items() for j,h in scope.items()}
    for exe,version in zip((os.environ['PY10'],sys.executable),('3.10.11','3.12.14'),strict=True):
        path=D/('standalone-'+version+'.json')
        if path.exists():
            verified=read(path)
        else:
            job=subprocess.run([str(exe),'-I','-B','-S','-X','utf8',str(D/'checkxgq.py')],cwd=D,input=payload,stdout=subprocess.PIPE,check=True,
                               creationflags=subprocess.CREATE_NO_WINDOW)
            verified=json.loads(job.stdout)
            write_json(path,verified)
        assert verified['python']==version and verified['direct']==2204
        assert verified['equal']==verified['tested']==verified['policy_verified']==2204*(len(locked['frozen'])+2)
        assert verified['details']==expected and verified['coordinates']==digest(expected)
        out[verified['python']]=verified
        print('Direct XGQ',verified['python'],verified['equal'],now(),flush=True)
    assert len({z['word_outputs'] for z in out.values()})==1
    assert set(out)=={'3.10.11','3.12.14'} and len({z['coordinates'] for z in out.values()})==1
    lock(D/'complete.json',dict(utc=now(),models=sha(D/'full.json'),results=sha(D/'results.json'),start=sha(D/'start.json'),
         standard_library=out,cross_version=True,splits=['train'],held_access=False,val_access=False,isolation=sha(D/'isolation.json')))
    print('XGQ finished',sha(D/'complete.json'),now(),flush=True)

def main():
    cmd=sys.argv[1:]
    if cmd==['test']:
        from exercisexgq import synthetic
        synthetic();return
    assert cmd in (['fit'],['resume'],['finish'],['check'])
    if cmd==['fit']:
        assert not (D/'start.json').exists()
        init()
    else:
        st=read(D/'start.json')
        assert st['plan']==sha(D/'plan.md') and st['registration']==sha(D/'registration.json')
        for p,h in st['inputs'].items():assert sha(W/p)==h
        if cmd==['check']:
            assert (D/'full.json').exists()
            g,_,_,splits,_,_=source_train()
            check(g,splits);return
    g,none,allrows,splits,groups,receipt=source_train()
    assert none==[]
    assert shutil.disk_usage(D).free>1024**3
    weights,ids,keys=isolation(g,splits,groups,receipt)
    extended=[rt.z.prep64(row['document_text'],row['model_output']) for row in g]
    prep=[(blocks,op) for blocks,op,records in extended]
    assert all(len(blocks)==len(records)==1 for blocks,op,records in extended)
    permitted=[r for r in allrows if r['source_dataset']=='rushallu_style_v26_regenerated']
    del allrows
    assert len(permitted)==395
    aux=lossxx.Admission(rt.xx,g,permitted,groups,keys,extended,weights)
    check_eligibility(aux,splits)
    observations=[rt.z.describe64(row['document_text'],row['model_output'],storage) for row,storage in zip(g,extended)]
    stories,codes=zip(*observations)
    lex.OBS=lex.precalc(g,prep)
    marks=[]
    for row,item in zip(g,extended,strict=True):
        reference=rt.slots.source(rt.xm.clean_document(row['document_text']))
        marks.append([rt.slots.traces(row['model_output'],pair,reference) for pair,e in item[0]])
    extension=list(zip(extended,codes,marks,strict=True))
    ntok=sum(len(item[0][0][0][1]) for item in prep)
    assert ntok==20836
    assert all(len(story)==1 and len(story[0][0])==len(story[0][2]) for story in stories)
    assert sum(len(story[0][0]) for story in stories)==ntok
    assert all((len(a),len(b))==(16,24) for a,b in codes)
    print('XGQ approved switch inputs',len(g),'tokens',ntok,'only XX sees v26',now(),flush=True)
    options=weights,ids,keys,prep,stories,codes,extended,aux
    logs={};views={};grids={}
    def inference(model,index):
        return {i:rt.generate64(g[i]['model_output'],extension[i],model) for i in index}
    if not (D/'results.json').exists():
        assert cmd in (['fit'],['resume'])
        for s,f in splits.items():
            matrix=[]
            for k in range(5):
                a,c,_=role(f,k)
                tag=s+str(k)
                model,logs[tag]=twice(tag,marks,a,f,g,*options)
                views[tag]=inference(model,c)
                matrix.append(calc_grid(g,views[tag],c))
            grids[s]=np.asarray(matrix)
        training=dict(splits=receipt['schemes'],folds=logs,control=CONTROL,
             start=sha(D/'start.json'),isolation=sha(D/'isolation.json'),auxiliary=sha(D/'auxiliary.json'),tokens=ntok,core=len(g),groups=len(groups))
        if (D/'training.json').exists():
            assert jbytes(training)==jbytes({k:v for k,v in read(D/'training.json').items() if k!='utc'})
        else:
            lock(D/'training.json',dict(utc=now(),**training))

        for a,b in [('isolation.json','isolation.json'),('auxiliary.json','auxiliary.json')]:
            no_anchor=lambda obj:{k:v for k,v in obj.items() if k!='start'}
            assert no_anchor(read(D/a))==no_anchor(read(Z/b))
        if (D/'lock.json').exists():
            locked=read(D/'lock.json')
            assert locked['grid']==grid_sha(grids) and locked['training']==sha(D/'training.json')
        else:
            locked=freeze(D,MENU,grids,diagnostics=diagnostics(grids))
        assert all(j in locked['frozen'] for j in range(len(CONTROL)))
        for s,f in splits.items():
            for k in range(5):
                _,_,t=role(f,k)
                tag=s+str(k)
                path=D/'models'/(tag+'.json')
                assert sha(path)==logs[tag]['sha256']
                model=read(path)
                assert not set(t)&views[tag].keys()
                views[tag].update(inference(model,t))
        def predict(s,part,i,k,j):
            profiles,op=views[s+str(k)][i]
            return rt.decide64(profiles,op,MENU[j])
        report=metrics(D,MENU,g,splits,grids,predict)
    else:
        locked=read(D/'lock.json');report=read(D/'results.json')
        assert report['lock']==sha(D/'lock.json') and locked['start']==sha(D/'start.json')
    refs=[read(W/fam/'results.json')['metrics'] for fam,j in CONTROL]
    coords=read(D/'local/coords.json')
    assert sha(D/'local/coords.json')==report['local_coords']
    for label,variants in report['metrics'].items():
        for j,(fam,z) in enumerate(CONTROL):
            assert refs[j][label][str(z)]==variants[str(j)]
            assert digest(coords[label][str(j)])==variants[str(j)]['coords']
    print('XGQ 7 verified controls, all',len(CONTROL)*551*4,'decisions match',now(),flush=True)
    fc=write_counts(D/'counts.csv',vector_report('XGQ',report['metrics']))
    state,detail=twice('full',marks,list(range(len(g))),splits['v7'],g,*options)
    exports={}
    for j in locked['frozen']:
        name='XGQ-'+str(j)
        exports[name]=write_json(D/'models'/(name+'.json'),dict(state,recipe=MENU[j]))
    lock(D/'full.json',dict(utc=now(),models=exports,complete_train=detail,results=sha(D/'results.json'),
          counts=fc,controls=CONTROL,lock=sha(D/'lock.json'),training_only=True))
    print('XGQ full',sha(D/'full.json'),now(),flush=True)
    check(g,splits)
if __name__=='__main__':main()
