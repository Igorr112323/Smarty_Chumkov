"""XT train-only nested fitting, calibration, fixed outer assessment and compact export."""
from pathlib import Path
import sys,os,itertools,collections,subprocess,hashlib,math,importlib.util
if not __debug__:raise RuntimeError('Run without -O')
D=Path(__file__).resolve().parent
W=D.parent
V=Path(os.environ['WORK63']).resolve()/'code'
assert W==Path(os.environ['WORK64']).resolve()==Path('F:/Smarty_Chumkov_work/work/w64')
assert D==W/'xtb'
def offline(event,args):
    if event in ('socket.connect','socket.bind','socket.getaddrinfo','socket.sendto'):
        raise RuntimeError('No network')
sys.addaudithook(offline)
sys.path[:0]=[str(D),str(W)]
from flow64 import *
from common62 import data_keys
assert sha(D/'plan.md')=='bad524826125d1364ebb55a21157f32068aef027875a7ce719e4eb9cad70ae28'
assert sha(D/'registration.json')=='84da2422da89b1349e451892c33c4b05699bb21ded090f6e8f4bcdf4a45202a6'
assert sha(W/'review/plan.md')=='93d1b7ba9969f3ba359c1af80ead79946160636abc146a0c9c328a54231d4ca0'
assert sha(W/'flow64.py')==read(D/'registration.json')['flow']
assert sha(W/'xm/start.json')=='d6c2a38d15782c9a22c7a101e1559ff8b42fc42dc531eb4d4f633e4d86e53aeb'
assert sha(W/'xp/start.json')=='aee435e7d8733200767dd0a9192d84c875b06ea038d621679378750db8c87045'
REFERENCE=dict(xm='c36faeaa89a15c5beef9303c18aca1c1c5c75fb2dd306fb30b318fa7b0f9dbe9',
               xp='23c883d9a6ba283ec0d7bacb34195c583d2ca132802ecf8088822be4ec5d7fe4')
SOURCES=('start.json','registration.json','training.json','results.json','lock.json','complete.json','full.json')
for tag,h in REFERENCE.items():
    lab=W/tag
    assert sha(lab/'complete.json')==h
    proof=read(lab/'complete.json')
    assert proof['cross_version'] and proof['splits']==['train']
    assert not proof['val_access'] and not proof['held_access']
    assert proof['results']==sha(lab/'results.json') and proof['models']==sha(lab/'full.json')
    assert read(lab/'lock.json')['training']==sha(lab/'training.json')
    assert read(lab/'lock.json')['start']==sha(lab/'start.json')==proof['start']
    assert read(lab/'start.json')['registration']==sha(lab/'registration.json')
old=read(W/'xp/start.json')
for f,h in old['inputs'].items():
    if f.startswith('xp/transport/spanver/'):
        assert sha(W/f)==h==sha(D/'transport/spanver'/Path(f).name)
    if f in ('xm/xm_loss.py','xm/fit_xm.py','xp/fitxp.py'):assert sha(W/f)==h
spec=importlib.util.spec_from_file_location('xt_portable',D/'transport/spanver/__init__.py')
pkg=importlib.util.module_from_spec(spec)
sys.modules['xt_portable']=pkg
spec.loader.exec_module(pkg)
from xt_portable import xt64 as rt
import xt_heads as heads
import base_xt as fb
import xm_loss
assert Path(rt.__file__).resolve()==D/'transport/spanver/xt64.py'
assert Path(xm_loss.__file__).resolve()==D/'xm_loss.py'
fb.verify_original(W)
MENU=list(itertools.product(rt.BASES,range(len(rt.MODES)),rt.GATES,rt.BORDERS))
assert len(MENU)==6460 and len(rt.BOUNDARY)==6
CONTROL={'XM-3127':MENU.index((12,0,.70,1)),'XP-2982':MENU.index((12,0,.70,2)),
         'XM-3860':MENU.index((15,0,.69,0))}

def checks():
    assert all(Path(os.environ[k]).drive=='F:' for k in ('TEMP','TMP','TMPDIR','XDG_CACHE_HOME'))
    assert all(os.environ[k]=='1' for k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS'))
    assert os.environ['GIT_ALLOW_PROTOCOL']=='file' and os.environ['GIT_NO_LAZY_FETCH']=='1'
    def cmd(*args):
        return subprocess.check_output(['git','--no-lazy-fetch','--no-optional-locks','-c','safe.directory='+ROOT.as_posix(),
            '-c','core.fsmonitor=false','-C',str(ROOT),*args])
    tree=cmd('status','--porcelain=v1','-uall')
    git=dict(head=cmd('rev-parse','HEAD').strip().decode(),branch=cmd('branch','--show-current').strip().decode(),
             tree=hashlib.sha256(tree).hexdigest(),n=len(tree.splitlines()))
    parent=read(W/'xm/start.json')['definition']
    assert git==parent['git'],git
    reg=read(W/'registration.json')
    assert git['head']==reg['base'] and reg['read_splits']==['train']
    for f,h in parent['dependencies'].items():assert sha((ROOT if f.startswith('tools/') else V)/f)==h
    assert all(sha(ROOT/f)==h for f,h in reg['evaluators'].items())
    return dict(git=git,dependencies=parent['dependencies'],train=reg['registry'],versions=reg['trainer'],
                evaluator=reg['evaluators'],assignments=reg['schemes'],review=sha(W/'review/plan.md'),
                control=CONTROL,bases=rt.BASES,thresholds=rt.GATES,borders=rt.BOUNDARY,
                correction=rt.MODES,penalties=heads.REG,layer='fully nested XM, separate full XP reference')

def disjoint(first,second,ids,keys):
    assert first and second
    assert not set(first)&set(second)
    assert not set(ids[i] for i in first)&set(ids[i] for i in second)
    assert not set().union(*(keys[i] for i in first))&set().union(*(keys[i] for i in second))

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

def expectation(tag,fam):
    if tag=='full':return read(W/fam/'full.json')['complete_train']
    return read(W/fam/'training.json')['folds'][tag]

def fit(tag,idx,part,g,weights,ids,keys,prep,stories):
    # A memo is local to exactly one training set and one pass.
    cache={}
    def language(rows):
        key=tuple(rows)
        if key not in cache:
            cache[key]=fb.baseline(rows,g,prep)
        return cache[key]
    def parent(rows):
        history=[];records=[];order=[]
        for k in sorted({part[i] for i in rows}):
            inside=[i for i in rows if part[i]!=k]
            omitted=[i for i in rows if part[i]==k]
            disjoint(inside,omitted,ids,keys)
            base,proof=language(inside)
            out=fb.row_targets(g,omitted,weights,part,prep,base)
            assert len(out)==len(omitted)
            history.append(dict(part=k,n=len(inside),held=len(omitted),inside=digest(inside),
                         excluded=digest(omitted),overlap=0,independent=digest(out),base=proof))
            records.extend(out)
            order.extend(omitted)
        assert sorted(order)==sorted(rows)
        extra,training=xm_loss.corrections(records,rt.xm._logit)
        base,proof=language(rows)
        model=dict(base,**extra)
        report=dict(n=len(rows),indices=digest(rows),inner=history,details=training,sha=digest(model),
                    features=digest(records),base=proof)
        return model,records,[ids[i] for i in order],report
    def bytedigest(model):
        return hashlib.sha256(jbytes(model)+b'\n').hexdigest()
    xm_model,records,order,main=parent(idx)
    xm_prior=expectation(tag,'xm')
    assert main['features']==xm_prior['details']['independent_features']
    assert main['indices']==xm_prior['fit_rows'] and bytedigest(xm_model)==xm_prior['sha256']
    forest={};info={}
    for key in ('E','T','W'):
        forest[key],evidence=fb.gradient(records,order,key)
        info[key]=dict(digest=digest(evidence),trees=evidence['trees'])
    model=dict(xm_model,forest=forest)
    xp_prior=expectation(tag,'xp')
    assert xp_prior['fit_rows']==digest(idx) and xp_prior['details']['training_data']==main['features']
    assert bytedigest(model)==xp_prior['sha256']
    # Exclude each part before learning the complete source-risk predictor.
    independent=[];log=[];order=[]
    for k in sorted({part[i] for i in idx}):
        inside=[i for i in idx if part[i]!=k]
        excluded=[i for i in idx if part[i]==k]
        disjoint(inside,excluded,ids,keys)
        fresh,_,_,sub=parent(inside)
        assert len(sub['inner'])==len(main['inner'])-1
        rows=[heads.row_for(i,g,part,prep[i],stories[i],fresh,weights[i],ids[i]) for i in excluded]
        independent.extend(rows);order.extend(excluded)
        log.append(dict(part=k,n=len(inside),held=len(excluded),inside=digest(inside),
                        excluded=digest(excluded),overlap=0,features=digest(rows),parent=sub))
    assert len(log)==(5 if tag=='full' else 3) and sorted(order)==sorted(idx)
    assert abs(math.fsum(v['weight'] for v in independent)-len({ids[i] for i in idx}))<1.e-8
    trained,details=heads.train(independent)
    output=dict(model,xt=trained,schema='xt64.1')
    evidence=dict(parent=main,first_level=log,language_sets=len(cache),xt=details,forests=info,
                  xm=bytedigest(xm_model),xp=bytedigest(model),full_digest=digest(output))
    return output,evidence

def twice(tag,idx,part,g,weights,ids,keys,prep,stories):
    print('XT learning',tag,len(idx),now(),flush=True)
    args=tag,idx,part,g,weights,ids,keys,prep,stories
    model,evidence=fit(*args)
    again,verification=fit(*args)
    assert jbytes([model,evidence])==jbytes([again,verification])
    checksum=write_json(D/'models'/(tag+'.json'),model)
    report=dict(sha256=checksum,fit_rows=digest(idx),n=len(idx),twice=True,details=evidence)
    write_json(D/'proof'/(tag+'.json'),report)
    deriv=max(max(t['finite_difference']) for t in evidence['xt']['models'].values())
    print('XT twice',tag,'XM and XP exact, gradient',f'{deriv:.2e}',checksum[:14],now(),flush=True)
    return model,report

def calc_grid(g,view,ids):
    out=np.zeros((len(MENU),25),np.int32)
    for i in ids:
        code,materialize=table(g[i])
        profiles,op=view[i]
        assert len(profiles)==1
        scores,off,on=profiles[0]
        idle=code(rt.xm.sem_apply(off,op))
        active=np.asarray(scores)[:,:,None]>=np.asarray(rt.GATES)
        fired=np.asarray([code(rt.xm.sem_apply(x,op)) for x in on])
        indices=np.where(active[:,:,:,None],fired,idle).ravel()
        assert len(indices)==len(MENU)
        for j in list(range(0,len(MENU),101))+list(CONTROL.values()):
            assert indices[j]==code(rt.decide64(profiles,op,MENU[j]))
        out+=materialize()[indices]
    return out

def diagnostics():
    def select(fn):
        return [i for i,(gate,mode,cut,border) in enumerate(MENU) if fn(rt.MODES[mode][0],border)]
    rows={name:[i] for name,i in CONTROL.items()}
    for ix,key in enumerate(('H','A','J','R','pooled','consensus'),1):
        rows[key]=select(lambda j,b:j==ix)
    rows['new_boundary']=select(lambda j,b:b>=4)
    rows['new_gate_old_boundary']=select(lambda j,b:j>0 and b<4)
    rows['old_gate_new_boundary']=select(lambda j,b:j==0 and b>=4)
    assert all(rows.values())
    return rows

def check_controls(report):
    archive=read(D/'local/coords.json')
    assert report['local_coords']==sha(D/'local/coords.json')
    n=0
    for name,j in CONTROL.items():
        family,prior=name.lower().split('-')
        original=read(W/family/'results.json')
        for panel,records in report['metrics'].items():
            hit=records[str(j)]
            assert hit==original['metrics'][panel][prior],(panel,j)
            assert digest(archive[panel][str(j)])==hit['coords']
            n+=len(archive[panel][str(j)])
    assert n==551*4*len(CONTROL)
    write_json(D/'controls.json',dict(count=n,models=CONTROL,complete=REFERENCE,all_coordinates=True,
                   fold_counts=True,levels=report['levels'],results=sha(D/'results.json')))
    print('XT controls verified',n,now(),flush=True)

def compact(model,index):
    out=rt.active_model(model,MENU[index])
    assert out['theta']==model['theta'] and out['recipe']==MENU[index]
    assert ('xt' in out)==bool(MENU[index][1] or MENU[index][-1]>=4)
    return out

def export_full(g,splits,locked,options):
    state,detail=twice('full',list(range(len(g))),splits['v7'],g,*options)
    exports={};metadata={}
    for j in locked['frozen']:
        item=compact(state,j)
        name='XTB-'+str(j)
        dest=D/'models'/(name+'.json')
        exports[name]=write_json(dest,item)
        metadata[name]=dict(index=j,recipe=MENU[j],sha256=exports[name],bytes=dest.stat().st_size,
                 theta=digest(item['theta']),active=digest({k:v for k,v in item.items() if k not in ('recipe','schema')}),
                 xt=digest(item.get('xt',{})),xt_heads=sorted(item.get('xt',{})),eligible=j in locked['eligible'])
    write_json(D/'exports.json',metadata)
    lock(D/'full.json',dict(utc=now(),models=exports,complete_train=detail,results=sha(D/'results.json'),
          counts=sha(D/'counts.csv'),controls=CONTROL,export_manifest=sha(D/'exports.json'),
          lock=sha(D/'lock.json'),training_only=True))
    print('XT full',sha(D/'full.json'),now(),flush=True)

def main():
    inputs=sorted(D.glob('*.py'))+sorted((D/'transport/spanver').glob('*.py'))
    inputs+=[D/'run_xt.ps1',W/'review'/'plan.md',W/'xm/fit_xm.py',W/'xp/fitxp.py',W/'xm/xm_loss.py']
    inputs+=[W/family/name for family in REFERENCE for name in SOURCES]
    begin(D,MENU,inputs,checks())
    g,none,_,splits,groups,receipt=source_train()
    assert none==[]
    weights,ids,keys=isolation(g,splits,groups,receipt)
    prep=[rt.prep64(row['document_text'],row['model_output']) for row in g]
    assert all(len(blocks)==1 for blocks,op in prep)
    stories=[rt.describe64(row['document_text'],row['model_output'],storage) for row,storage in zip(g,prep)]
    ntok=sum(len(item[0][0][0][1]) for item in prep)
    assert ntok==20836
    assert all(len(story)==1 and 1<=len(story[0][0])<=12 for story in stories)
    print('XT aligned open inputs',len(g),'tokens',ntok,'roles',len(rt.acts.ROLES),now(),flush=True)
    options=weights,ids,keys,prep,stories
    logs={};views={};grids={}
    def inference(model,index):
        return {i:rt.generate64(g[i]['model_output'],prep[i],stories[i],model) for i in index}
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
         start=sha(D/'start.json'),isolation=sha(D/'isolation.json'),tokens=ntok,core=len(g),groups=len(groups)))
    locked=freeze(D,MENU,grids,diagnostics=diagnostics())
    assert all(j in locked['frozen'] for j in CONTROL.values())
    assert read(D/'lock.json')==locked
    short={}
    for s,f in splits.items():
        for k in range(5):
            _,_,t=role(f,k)
            tag=s+str(k)
            path=D/'models'/(tag+'.json')
            assert sha(path)==logs[tag]['sha256']
            model=read(path)
            j=locked['chosen']['M']
            short[tag]=write_json(D/'active'/(tag+'.json'),compact(model,j))
            assert not set(t)&views[tag].keys()
            views[tag].update(inference(model,t))
    write_json(D/'active/folds.json',dict(variant=locked['chosen']['M'],files=short,lock=sha(D/'lock.json')))
    def predict(s,part,i,k,j):
        profiles,op=views[s+str(k)][i]
        return rt.decide64(profiles,op,MENU[j])
    report=metrics(D,MENU,g,splits,grids,predict)
    check_controls(report)
    write_counts(D/'counts.csv',vector_report('XTB',report['metrics']))
    print('XT all open folds',sha(D/'results.json'),sha(D/'counts.csv'),now(),flush=True)
    export_full(g,splits,locked,options)

if __name__=='__main__':main()
