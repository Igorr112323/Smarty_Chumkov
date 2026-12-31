"""XGG train-only experiment. Strictly additive receipts, immutable inputs and one calibration lock."""
from pathlib import Path
import sys,itertools,math,hashlib,os,subprocess,importlib.util
D=Path(__file__).resolve().parent
W=D.parent;Z=W/'xz'
assert D==Path('F:/Smarty_Chumkov_work/work/w64/xgg') and Path(os.environ['WORK64'])==W
assert __debug__ and sys.dont_write_bytecode
def offline(event,args):
    if event in ('socket.connect','socket.bind','socket.getaddrinfo','socket.sendto'):raise RuntimeError('Network forbidden')
sys.addaudithook(offline)
sys.path[:0]=[str(D),str(W),str(Z)]
from flow64 import *
from common62 import data_keys
assert sha(D/'plan.md')=='a6261f12a2000505e7b6b89f93852da83fd17fb6413ebade09cdbb5a82923c1a'
assert sha(D/'registration.json')=='e25619378408c1ab4c567a7f1dfde72303de807e95726c76a9911be81e1f00fe'
reg=read(D/'registration.json')
for key,name in {'base':'plan.md','registration':'registration.json','loader':'data64.py',
        'flow':'flow64.py','review':'review/plan.md','qualification':'qualification/plan.md'}.items():
    assert sha(W/name)==reg[key]
assert sha(Z/'fit_xz.py')=='607d1baddb3b0fb7790985a0b149d9600b9033a0c36bbb33c14f46cb8c13faad'
for family in ('xz','xga','xgd','xgb'):
    path=W/family
    assert sha(path/'complete.json')==reg[family]
    mark=read(path/'complete.json')
    assert mark['cross_version'] and mark['held_access'] is False and mark['val_access'] is False
    assert sha(path/'results.json')==mark['results'] and sha(path/'full.json')==mark['models']
    assert sha(path/'start.json')==mark['start']
    assert read(path/'lock.json')['start']==mark['start']
    assert read(path/'lock.json')['training']==sha(path/'training.json')
    assert read(path/'results.json')['lock']==sha(path/'lock.json')
    assert read(path/'start.json')['registration']==sha(path/'registration.json')
xgd=read(W/'xgd/start.json')
assert sha(W/'xgd/start.json')=='f569419766b3bb81f7b761207543400cadebb333ca54f225a70c492b949c65c6'
for f,h in xgd['inputs'].items():
    assert sha(W/f)==h
    if f.startswith('xgd/core/spanver/'):assert sha(D/f[4:])==h
import fit_xz as train
assert Path(train.__file__).resolve()==Z/'fit_xz.py'
from fit_xz import disjoint,lossxx
spec=importlib.util.spec_from_file_location('xggcore',D/'core/spanver/__init__.py')
pkg=importlib.util.module_from_spec(spec)
sys.modules['xggcore']=pkg
spec.loader.exec_module(pkg)
from xggcore import xgg64 as rt
assert Path(rt.__file__).resolve()==D/'core/spanver/xgg64.py'
import xgg_evidence as privileged
import xgg_solver as solver
import xgg_grid as grid
from backbone_xgg import fit_backbone
MENU=grid.MENU
assert len(MENU)==reg['count']
assert read(W/'xgd/lock.json')['definitions']['523']==list(rt.GD)
assert read(W/'xga/lock.json')['definitions']['159']==[0,12,0,.70,2,3]
assert read(W/'xga/lock.json')['definitions']['2281']==[0,15,0,.69,2,1]

CONTROL={**{'xgd'+str(i):('xgd',i,i) for i in range(8)},
         'xga159':('xga',159,8),'xgd523':('xgd',523,9),'xga2281':('xga',2281,10),'xgb2':('xgb',2,3)}
def inputs():
    dependencies={W/p for p in xgd['inputs']}
    for family in ('xga','xgd','xgb','xz'):
        dep=W/family
        for p in ('plan.md','start.json','registration.json','training.json','lock.json','results.json','complete.json','full.json'):
            dependencies.add(dep/p)
    for name in ('review/plan.md','qualification/plan.md','review/allnext64.py','review/standing64.py','review/working-0123.json',
                 'xgd/fitxgd.py','xgd/xgd64.py','xga/xga64.py','xz/fit_xz.py','xx/lossxx.py'):
        dependencies.add(W/name)
    for name in ('working-0123.json','allnext64.py','standing64.py'):assert (W/'review'/name).is_file()
    assert sha(W/'review/working-0123.json')=='8db656c5f750d50808e70bcbef218d2c4c225d46a213adf7baa827c48a726edd'
    for suffix in ('*.py','*.ps1','preflight.md','core/spanver/*.py','audit/preflight-*.py'):
        dependencies.update(D.glob(suffix))
    return sorted(dependencies)
def begin_fit():
    assert not (D/'start.json').exists()
    assert all(os.environ.get(k)=='1' for k in ('OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS','NUMEXPR_NUM_THREADS'))
    assert sha(D/'core/spanver/xgg64.py')==sha(D/'audit/preflight-gate.py')=='0385942a21b211548a1e05284534db76c423102f4a64aa0df358320d74fc3960'
    assert sha(D/'audit/preflight-9e6b28ff.py')=='9e6b28ff98ce26d45164584c44c9493d8c4a69130c17c84eec6d1cd18009fdf9'
    external=privileged.verify(reg)
    checks=train.checks()
    defn=dict(source_XZ=checks,teacher=external,control=CONTROL,
              gamma=rt.GAMMA,beta=rt.BETA,bias=rt.BIAS,width=rt.KAPPA,ridge=rt.RIDGE,cols=rt.COL,
              xgd=rt.GD,freeze_location='before T',activation='support matching with no lexical model at inference',
              head='735172a0af234c1379d8635ccd96041cb58d3e12',status_count=608,branch='arena/a2172796-smarty-chumkov')
    return begin(D,MENU,inputs(),defn)
def verify_files():
    started=read(D/'start.json')
    assert started['plan']==sha(D/'plan.md') and started['registration']==sha(D/'registration.json')
    assert len(MENU)==started['count'] and started['menu']==sha(D/'menu.json')
    assert digest(read(D/'menu.json')['menu'])==digest(MENU)
    for p,h in started['inputs'].items():assert sha(W/p)==h
    return started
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
    print('XGG v26 isolation for XX',expected,'full',full,now(),flush=True)



def once(tag,idx,part,g,args,teacher):
    model,report,inner=fit_backbone(tag,idx,part,g,*args)
    prior=train.expectation(tag,'xz')
    assert prior['twice'] and prior['fit_rows']==digest(idx) and jbytes(prior['details'])==jbytes(report)
    backbone=hashlib.sha256(jbytes(model)+b'\n').hexdigest()
    assert prior['sha256']==backbone==sha(Z/'models'/(tag+'.json'))
    assert len(idx)==len(inner) and sorted(inner)==sorted(idx)
    weights,components,keys,prep,stories,codes,extended,aux=args
    learned,log=solver.learn(idx,g,weights,components,extended,inner,teacher)
    out=dict(model,gg=learned)
    proof=dict(backbone=backbone,xz_details=digest(report),xz_match=True,
               filters=report['localization']['ranks'],training=log,by_group=[
              dict(excluded=t['excluded'],inside=t['inside'],rows=t['held'],part=t['part'],overlap=t['overlap'],
              xp_inner=t['parent']['sha'],validated=t['parent']['unchanged_labels']) for t in report['first_level']])
    return out,proof

def twice(tag,idx,part,g,args,teacher):
    main,proof=once(tag,idx,part,g,args,teacher)
    other,check=once(tag,idx,part,g,args,teacher)
    assert jbytes((main,proof))==jbytes((other,check))
    h=write_json(D/'models'/(tag+'.json'),main)
    entry=dict(n=len(idx),fit_rows=digest(idx),sha256=h,twice=True,details=proof)
    write_json(D/'proof'/(tag+'.json'),entry)
    print('XGG repeated',tag,len(idx),'matched, classes',proof['training']['classes'],h[:14],now(),flush=True)
    return main,entry

def control_report(report):
    controls={}
    for name,(family,index,j) in CONTROL.items():
        before=read(W/family/'results.json')
        assert sha(W/family/'results.json')==read(W/family/'complete.json')['results']
        exact={}
        for panel,variants in report['metrics'].items():
            a=variants[str(j)];b=before['metrics'][panel][str(index)]
            assert a==b,(name,panel)
            exact[panel]=b['coords']
        controls[name]=dict(family=family,index=index,xgg=j,coords=exact,source=sha(W/family/'results.json'))
    return write_json(D/'controls.json',dict(checks=controls,total=len(controls)*4*551,
             state=sha(D/'lock.json'),results=sha(D/'results.json'),exact=True))

def assess_changes(lockfile,report,g,splits):
    coords=read(D/'local/coords.json')
    assert report['local_coords']==sha(D/'local/coords.json')
    details={}
    for panel,choices in coords.items():
        scheme,part=panel.split('.')
        assigned=[(k-int(part=='C'))%5 for k in splits[scheme]]
        details[panel]={}
        for key,pred in choices.items():
            ix=lockfile['nested'][key[-1]][scheme] if key.startswith('nested') else [int(key)]*5
            refs=[j if j<11 else 8+MENU[j][2] for j in ix]
            rows=[]
            for k,old in enumerate(refs):
                counts=dict(fixed_fn=0,new_fp=0,fixed_fp=0,new_fn=0,same=0,only_region=0)
                before=choices[str(old)]
                for i,j in enumerate(assigned):
                    if j!=k:continue
                    oldp=bool(before[i]);newp=bool(pred[i]);label=bool(g[i]['spans'])
                    if oldp==newp:
                        counts['same']+=1
                        counts['only_region']+=int(before[i]!=pred[i])
                    elif newp:counts['fixed_fn' if label else 'new_fp']+=1
                    else:counts['new_fn' if label else 'fixed_fp']+=1
                rows.append(counts)
                t,p,l,n=report['metrics'][panel][str(old)]['folds'][k][16:20]
                a=counts['fixed_fn']-counts['new_fn'];b=counts['new_fp']-counts['fixed_fp']
                assert [t+a,p+b,l-a,n-b]==report['metrics'][panel][key]['folds'][k][16:20]
            micro={n:sum(r[n] for r in rows) for n in rows[0]}
            assert sum(micro.values())-micro['only_region']==551
            details[panel][key]=dict(anchors=refs,folds=rows,micro=micro)
    return write_json(D/'changes.json',dict(lock=sha(D/'lock.json'),results=sha(D/'results.json'),summaries=details))

def exports(full,lockfile):
    import zlib
    models={};meta={}
    for i in lockfile['frozen']:
        state=rt.active_model(full,MENU[i])
        name='XGG-'+str(i)
        data=jbytes(state)+b'\n'
        projected=state.get('projection')
        assert 'gg' not in state and 'teacher' not in state
        h=save_bytes(D/'models'/(name+'.json'),data)
        models[name]=h
        meta[name]=dict(index=i,eligible=i in lockfile['eligible'],recipe=MENU[i],sha256=h,
             bytes=len(data),zlib9=len(zlib.compress(data,9)),theta=digest(state['theta']),
             projection=digest(projected) if projected else None,student_bytes=len(jbytes(projected)) if projected else 0,
             active=digest({k:v for k,v in state.items() if k not in ('schema','recipe')}))
    return models,write_json(D/'exports.json',meta)

def parity(g,splits):
    assert read(D/'full.json')['results']==sha(D/'results.json')
    contents=jbytes(dict(data=[[r['document_text'],r['model_output']] for r in g],splits=splits))
    proof={}
    for exe in (sys.executable,os.environ['PY10']):
        job=subprocess.run([str(exe),'-I','-B','-S','-X','utf8','-u',str(D/'check_xgg.py')],
                            input=contents,cwd=D,stdout=subprocess.PIPE,check=True)
        record=json.loads(job.stdout)
        version=record['python']
        assert record['equal']==record['tested']==record['active_models']
        assert record['full_active_models']==len(g)*len(read(D/'full.json')['models'])
        assert version in ('3.10.11','3.12.14') and version not in proof
        proof[version]=record
        write_json(D/('standalone-'+version+'.json'),record)
        print('XGG isolated confirmation',version,record['equal'],record['direct'],now(),flush=True)
    assert set(proof)=={'3.10.11','3.12.14'}
    for key in ('coordinates','numerical_features','numeric_channels'):
        assert len({p[key] for p in proof.values()})==1,key
    when=read(D/'complete.json')['utc'] if (D/'complete.json').exists() else now()
    result=dict(utc=when,models=sha(D/'full.json'),results=sha(D/'results.json'),start=sha(D/'start.json'),
           standard_library=proof,cross_version=True,splits=['train'],held_access=False,val_access=False,
           active=sha(D/'active/folds.json'),exports=sha(D/'exports.json'),controls=sha(D/'controls.json'),
           changes=sha(D/'changes.json'),auxiliary=sha(D/'auxiliary.json'),isolation=sha(D/'isolation.json'),
           privileged=sha(D/'privileged.json'))
    write_json(D/'complete.json',result)
    print('XGG complete',sha(D/'complete.json'),now(),flush=True)
def main():
    assert sys.argv[1:] in (['fit'],['verify'])
    if sys.argv[1]=='fit':begin_fit()
    verify_files()
    g,none,allrows,splits,groups,receipt=source_train()
    assert none==[]
    if sys.argv[1]=='verify':
        assert read(D/'training.json')['splits']==receipt['schemes']
        return parity(g,splits)
    weights,ids,keys=isolation(g,splits,groups,receipt)
    extended=[rt.xx.prep64(row['document_text'],row['model_output']) for row in g]
    prep=[(blocks,op) for blocks,op,records in extended]
    assert all(len(blocks)==len(records)==1 for blocks,op,records in extended)
    permitted=[r for r in allrows if r['source_dataset']=='rushallu_style_v26_regenerated']
    del allrows
    assert len(permitted)==395
    aux=lossxx.Admission(rt.xx,g,permitted,groups,keys,extended,weights)
    check_eligibility(aux,splits)
    for name in ('auxiliary.json','isolation.json'):
        def body(d):return {k:v for k,v in d.items() if k!='start'}
        assert body(read(D/name))==body(read(Z/name))
    print('XGG open pairs',len(g),len(groups),now(),flush=True)
    from xggcore import xz64 as z
    observations=[z.describe64(row['document_text'],row['model_output'],storage) for row,storage in zip(g,extended)]
    stories,codes=zip(*observations)
    extension=[(item,obs,rt.xm.clean_document(row['document_text'])) for item,obs,row in zip(extended,observations,g,strict=True)]
    ntok=sum(len(item[0][0][0][1]) for item in prep)
    assert ntok==20836
    assert all(len(story)==1 and len(story[0][0])==len(story[0][2]) for story in stories)
    assert sum(len(story[0][0]) for story in stories)==ntok
    assert all((len(a),len(b))==(16,24) for a,b in codes)
    teacher,evidence=privileged.summaries(rt,g,extended,digest)
    h=write_json(D/'privileged.json',dict(start=sha(D/'start.json'),input_only=True,full_digest=digest(teacher),
                                          summaries=evidence,used_at_inference=False))
    print('XGG frozen evidence twice',h,now(),flush=True)
    options=weights,ids,keys,prep,stories,codes,extended,aux
    logs={};views={};grids={}
    def inference(model,index):
        return {i:rt.generate64(g[i]['model_output'],extension[i],model) for i in index}
    for s,f in splits.items():
        matrix=[]
        for k in range(5):
            a,c,_=role(f,k)
            tag=s+str(k)
            model,logs[tag]=twice(tag,a,f,g,options,teacher)
            views[tag]=inference(model,c)
            panel=grid.calc_grid(g,views[tag],c)
            save_bytes(D/'local'/('panel-'+tag+'.i4'),panel.astype('<i4',copy=False).tobytes('C'))
            matrix.append(panel)
            print('XGG recorded calibration',tag,now(),flush=True)
        grids[s]=np.asarray(matrix)
    lock(D/'training.json',dict(utc=now(),splits=receipt['schemes'],folds=logs,control=CONTROL,
         start=sha(D/'start.json'),isolation=sha(D/'isolation.json'),auxiliary=sha(D/'auxiliary.json'),
         privileged=sha(D/'privileged.json'),tokens=ntok,core=len(g),groups=len(groups)))
    diag,summary=grid.diagnostics(grids)
    write_json(D/'calibration.json',dict(utc=now(),training=sha(D/'training.json'),diagnostics=summary))
    locked=freeze(D,MENU,grids,diagnostics=diag)
    assert all(j in locked['frozen'] for j in range(rt.NCTRL))
    active={}
    for s,f in splits.items():
        for k in range(5):
            _,_,t=role(f,k)
            tag=s+str(k)
            path=D/'models'/(tag+'.json')
            assert sha(path)==logs[tag]['sha256']
            model=read(path)
            active[tag]=write_json(D/'active'/(tag+'.json'),rt.active_model(model,MENU[locked['chosen']['M']]))
            assert not set(t)&views[tag].keys()
            views[tag].update(inference(model,t))
    write_json(D/'active/folds.json',dict(files=active,variant=locked['chosen']['M'],lock=sha(D/'lock.json')))
    def predict(s,part,i,k,j):
        return rt.decide64(*views[s+str(k)][i],MENU[j])
    report=metrics(D,MENU,g,splits,grids,predict)
    hctrl=control_report(report)
    hchange=assess_changes(locked,report,g,splits)
    fc=write_counts(D/'counts.csv',vector_report('XGG',report['metrics']))
    print('XGG fixed and nested, 12 references all verified',sha(D/'results.json'),fc,now(),flush=True)
    state,detail=twice('full',list(range(len(g))),splits['v7'],g,options,teacher)
    model_log,export_log=exports(state,locked)
    lock(D/'full.json',dict(utc=now(),models=model_log,complete_train=detail,results=sha(D/'results.json'),
          counts=fc,controls=hctrl,changes=hchange,export_manifest=export_log,lock=sha(D/'lock.json'),training_only=True))
    print('XGG exported',sha(D/'full.json'),now(),flush=True)
    verify_files()
    parity(g,splits)
if __name__=='__main__':main()
