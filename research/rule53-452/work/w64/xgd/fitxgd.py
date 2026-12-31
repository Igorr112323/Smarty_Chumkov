"""XGD. Refit all XZ weights in the isolated partitions and evaluate asymmetric decisions."""
from pathlib import Path
import sys,os,hashlib,math,subprocess,itertools,importlib.util
D=Path(__file__).resolve().parent
W=D.parent;Z=W/'xz'
sys.path[:0]=[str(D),str(W),str(Z)]
from flow64 import *
from common62 import data_keys
assert D==Path('F:/Smarty_Chumkov_work/work/w64/xgd')
assert sha(D/'plan.md')=='085aaad9cef88d5a6fe00f02355862b197671ec779436e73984ee65722294957'
PIN={
    'fit_xz.py':'607d1baddb3b0fb7790985a0b149d9600b9033a0c36bbb33c14f46cb8c13faad',
    'start.json':'2598d50424e274d93612a2eea7a16313beffa124abb4ef4418eee3c384bc41c6',
    'full.json':'bebf8f4a74b3ffc1dc892a5a7f16b1880791f9c21b122f06b5f87604731fbb1b',
    'results.json':'52f3953087b1459e20165b5d4f9f23e5a3f36ca511cc9e4dfd6ed97271fe7c04',
    'models/full.json':'91244e1a7f46095717d741453da72a815ce22b860e69d63666ca1f0e86506191'}
for name,h in PIN.items():assert sha(Z/name)==h
assert sha(W/'xga/xga64.py')=='06c2746f52aeaf9f76f4377edef66f44bbb1e154d2f85917f50ca70db1d435b6'
src=read(Z/'start.json')['inputs']
for path,h in src.items():assert sha(W/path)==h
import fit_xz as train
assert Path(train.__file__).resolve()==Z/'fit_xz.py'
from fit_xz import disjoint,lossxx
for p in sorted((Z/'transport/spanver').glob('*.py')):
    assert sha(p)==src[p.relative_to(W).as_posix()]
    save_bytes(D/'core/spanver'/p.name,p.read_bytes())
for p in [W/'xga/xga64.py',D/'xgd64.py']:save_bytes(D/'core/spanver'/p.name,p.read_bytes())
spec=importlib.util.spec_from_file_location('xgdcore',D/'core/spanver/__init__.py')
pkg=importlib.util.module_from_spec(spec)
sys.modules['xgdcore']=pkg
spec.loader.exec_module(pkg)
from xgdcore import xgd64 as rt
assert Path(rt.__file__).resolve()==D/'core/spanver/xgd64.py'
MENU=rt.menu64()
assert len(MENU)==15368
CONTROL={'xz'+str(a):i for i,a in enumerate(rt.BASE)}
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
    print('XZ v26 isolation for XX',expected,'full',full,now(),flush=True)


def twice(tag,*args):
    model,report=train.fit(tag,*args)
    other,checks=train.fit(tag,*args)
    assert jbytes((model,report))==jbytes((other,checks))
    entry=train.expectation(tag,'xz')
    recorded=write_json(D/'models'/(tag+'.json'),model)
    assert recorded==sha(Z/'models'/(tag+'.json'))==entry['sha256']
    assert entry['twice'] and entry['fit_rows']==digest(args[0])
    assert jbytes(entry['details'])==jbytes(report)
    print('XGD',tag,'double fit agrees with XZ',recorded[:12],now(),flush=True)
    return model,dict(entry,match_xz=True)

def grid(seq,op,code,inspect=False):
    assert len(seq)==1
    ctrl,initial,possible,values,off,on=seq[0]
    def tag(p):return code(rt.xm.sem_apply(p,op))
    ref=np.array([tag(p) for p in ctrl],np.int32)
    neg=np.array([tag(p) for p in off],np.int32)
    pos=np.array([tag(p) for p in on],np.int32)
    costs=np.array(values)[:,:,None,None,:]
    active=costs>=np.array(rt.RETAIN)[None,None,None,:,None] if initial else costs>np.array(rt.RECOVER)[None,None,:,None,None]
    active=np.broadcast_to(active,(4,4,4,5,4)) if possible else np.full((4,4,4,5,4),initial,dtype=bool)
    full=np.where(active[...,None,None],pos,neg[:,None]).ravel()
    output=np.concatenate((ref,full))
    assert len(output)==len(MENU)
    sample=range(len(MENU)) if inspect else itertools.chain(range(len(rt.BASE)),range(8,len(MENU),229))
    for j in sample:assert output[j]==code(rt.decide64(seq,op,MENU[j]))
    return output

def calc_grid(g,view,ids):
    matrix=np.zeros((len(MENU),25),np.int32)
    for i in ids:
        code,mat=table(g[i])
        idx=grid(*view[i],code)
        matrix+=mat()[idx]
    return matrix

def diagnostics():
    out={n:[k] for n,k in CONTROL.items()}
    for q,names in ((0,'pair'),(6,'geometry'),(5,'proof'),(4,'utility')):
        for stage in sorted(set(t[q] for t in MENU[8:])):
            out[names+str(stage)]=[i for i,t in enumerate(MENU) if t[0]>=0 and t[q]==stage]
    def symmetric(k,h,u,d,c,p,m):
        return (rt.VIEW[k][0]==rt.VIEW[k][1] and rt.PAIR[h][0]==rt.PAIR[h][1] and rt.RECOVER[u]==rt.RETAIN[d])
    for flag,name in ((True,'symmetric'),(False,'asymmetric')):
        out[name]=[i for i,t in enumerate(MENU) if t[0]>=0 and symmetric(*t)==flag]
    assert len(out['symmetric'])+len(out['asymmetric'])==len(MENU)-8
    return out

def synthetic():
    state=read(Z/'models/v70.json')
    n=0
    for d,a in [('Срок работы 18 дней.','Срок работы 21 день.'),
                ('Вышел сборник новых задач на графы.','Новый сборник посвящён графам. Это самое подробное издание за год.'),
                ('Северный берег реки затоплен. На юге идёт дождь.','На севере затоплен берег. Уровень воды снизится завтра.'),
                ('Заявку проверили.','Заявку проверили.'),
                ('Город выделил деньги на дорожное полотно.','В конце года город получил большой заём от международной компании для борьбы с засухой.')]:
        values=rt.generate64(a,rt.prep64(d,a),state)
        cache={}
        def index(x):return cache.setdefault(x,len(cache))
        grid(*values,index,inspect=True)
        for j in [*range(8),*range(8,len(MENU),193)]:
            assert rt.infer64(d,a,dict(state,recipe=MENU[j]))==rt.decide64(*values,MENU[j])
        n+=1
    for initial in (True,False):
        for possible in (True,False):
            values=tuple(tuple((0.,.04,-.08,.08) for _ in rt.PAIR) for _ in rt.VIEW)
            seq=[((((),)*8),initial,possible,values,((),((1,2),),((0,2),)),(((1,4),),((2,3),),((2,7),),((1,7),)))]
            grid(seq,('keep',),index,inspect=True)
            n+=1
    print('XGD synthetic',n*len(MENU),'grid comparisons',flush=True)
def check(g,splits):
    payload=jbytes(dict(data=[[row['document_text'],row['model_output']] for row in g],splits=splits))
    out={}
    for exe in (os.environ['PY10'],sys.executable):
        job=subprocess.run([str(exe),'-I','-B','-S','-X','utf8',str(D/'checkxgd.py')],cwd=D,input=payload,stdout=subprocess.PIPE,check=True)
        verified=json.loads(job.stdout)
        out[verified['python']]=verified
        write_json(D/('standalone-'+verified['python']+'.json'),verified)
        print('Direct XGD',verified['python'],verified['equal'],now(),flush=True)
    assert set(out)=={'3.10.11','3.12.14'} and len({z['coordinates'] for z in out.values()})==1
    lock(D/'complete.json',dict(utc=now(),models=sha(D/'full.json'),results=sha(D/'results.json'),start=sha(D/'start.json'),
           standard_library=out,cross_version=True,splits=['train'],held_access=False,val_access=False))
    print('XGD finished',sha(D/'complete.json'),now(),flush=True)

def main():
    if sys.argv[1:]==['test']:return synthetic()
    assert sys.argv[1:]==['fit']
    inputs=[W/file for file in src]+[Z/name for name in PIN]+[W/'xga/xga64.py',W/'xga/plan.md',W/'review/working-0123.json']
    inputs+=[Z/name for name in ('registration.json','lock.json','training.json','menu.json','auxiliary.json','isolation.json')]
    inputs+=[Z/'models'/(s+str(k)+'.json') for s in ('gkf','v7') for k in range(5)]
    inputs+=sorted(D.glob('*.py'))+sorted((D/'core/spanver').glob('*.py'))
    checks=train.checks()
    assert sha(W/'review/working-0123.json')=='8db656c5f750d50808e70bcbef218d2c4c225d46a213adf7baa827c48a726edd'
    begin(D,MENU,inputs,dict(source_XZ=checks,views=rt.VIEW,coeff=rt.PAIR,add=rt.RECOVER,keep=rt.RETAIN,controls=CONTROL))
    g,none,allrows,splits,groups,receipt=source_train()
    assert none==[]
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
    extension=[(item,obs,rt.xm.clean_document(row['document_text'])) for item,obs,row in zip(extended,observations,g,strict=True)]
    ntok=sum(len(item[0][0][0][1]) for item in prep)
    assert ntok==20836
    assert all(len(story)==1 and len(story[0][0])==len(story[0][2]) for story in stories)
    assert sum(len(story[0][0]) for story in stories)==ntok
    assert all((len(a),len(b))==(16,24) for a,b in codes)
    print('XGD approved switch inputs',len(g),'tokens',ntok,'only XX sees v26',now(),flush=True)
    options=weights,ids,keys,prep,stories,codes,extended,aux
    logs={};views={};grids={}
    def inference(model,index):
        return {i:rt.generate64(g[i]['model_output'],extension[i],model) for i in index}
    for s,f in splits.items():
        matrix=[]
        for k in range(5):
            a,c,_=role(f,k)
            tag=s+str(k)
            model,logs[tag]=twice(tag,a,f,g,*options)
            views[tag]=inference(model,c)
            matrix.append(calc_grid(g,views[tag],c))
        grids[s]=np.asarray(matrix)
    lock(D/'training.json',dict(utc=now(),splits=receipt['schemes'],folds=logs,control=CONTROL,
         start=sha(D/'start.json'),isolation=sha(D/'isolation.json'),auxiliary=sha(D/'auxiliary.json'),tokens=ntok,core=len(g),groups=len(groups)))

    for a,b in [('isolation.json','isolation.json'),('auxiliary.json','auxiliary.json')]:
        no_anchor=lambda obj:{k:v for k,v in obj.items() if k!='start'}
        assert no_anchor(read(D/a))==no_anchor(read(Z/b))
    locked=freeze(D,MENU,grids,diagnostics=diagnostics())
    assert all(j in locked['frozen'] for j in CONTROL.values())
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
    refs=read(Z/'results.json')['metrics']
    coords=read(D/'local/coords.json')
    assert sha(D/'local/coords.json')==report['local_coords']
    for label,variants in report['metrics'].items():
        for j,z in enumerate(rt.BASE):
            assert refs[label][str(z)]==variants[str(j)]
            assert digest(coords[label][str(j)])==variants[str(j)]['coords']
    print('XGD 8 verified controls, all',len(rt.BASE)*551*4,'decisions match XZ',now(),flush=True)
    fc=write_counts(D/'counts.csv',vector_report('XGD',report['metrics']))
    state,detail=twice('full',list(range(len(g))),splits['v7'],g,*options)
    exports={}
    for j in locked['frozen']:
        name='XGD-'+str(j)
        exports[name]=write_json(D/'models'/(name+'.json'),dict(state,recipe=MENU[j]))
    lock(D/'full.json',dict(utc=now(),models=exports,complete_train=detail,results=sha(D/'results.json'),
          counts=fc,controls=CONTROL,lock=sha(D/'lock.json'),training_only=True))
    print('XGD full',sha(D/'full.json'),now(),flush=True)
    check(g,splits)
if __name__=='__main__':main()
