"""XW train-only nested fitting, calibration, fixed outer assessment and compact export."""
from pathlib import Path
import sys,os,itertools,hashlib,math,importlib.util
if not __debug__:raise RuntimeError('Run without -O')
D=Path(__file__).resolve().parent
W=D.parent
V=Path(os.environ['WORK63']).resolve()/'code'
assert W==Path(os.environ['WORK64']).resolve()==Path('F:/Smarty_Chumkov_work/work/w64')
assert D==W/'xw'
def offline(event,args):
    if event in ('socket.connect','socket.bind','socket.getaddrinfo','socket.sendto'):
        raise RuntimeError('No network')
sys.addaudithook(offline)
sys.path[:0]=[str(D),str(W)]
from flow64 import *
from common62 import data_keys
assert sha(D/'plan.md')=='919ad135419217bc67a5d2dcbbaf79fbd906cfca86dce442943668b4cafc47ae'
assert sha(D/'registration.json')=='e1a33d3e27e9bfba63a96d942f5d00f4fe28bd4b3f1e8877400011d928e9f8c9'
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
spec=importlib.util.spec_from_file_location('xw_portable',D/'transport/spanver/__init__.py')
pkg=importlib.util.module_from_spec(spec)
sys.modules['xw_portable']=pkg
spec.loader.exec_module(pkg)
from xw_portable import xw64 as rt
import xw_heads as heads
from xw_laws import fit_laws
import base_xw as fb
import xm_loss
assert Path(rt.__file__).resolve()==D/'transport/spanver/xw64.py'
assert Path(xm_loss.__file__).resolve()==D/'xm_loss.py'
fb.verify_original(W)
MENU=list(itertools.product(rt.BASES,range(len(rt.MODES)),rt.GATES,rt.BORDERS))
assert len(MENU)==8976 and len(rt.BOUNDARY)==12
CONTROL={'XM-3127':MENU.index((12,0,.70,1)),'XP-2982':MENU.index((12,0,.70,2)),
         'XM-3860':MENU.index((15,0,.69,0))}

def checks():
    assert all(Path(os.environ[k]).drive=='F:' for k in ('TEMP','TMP','TMPDIR','XDG_CACHE_HOME'))
    assert all(os.environ[k]=='1' for k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS'))
    parent=read(W/'xm/start.json')['definition']
    # Use the linked XM audit receipt. This program never invokes Git.
    git=parent['git']
    assert git['n']==608 and git['tree']=='3d8bc45f712bf4621c6c3d36d3bef37f875decce3dada741354d79db86ba75e2'
    assert git['branch']=='arena/a2172796-smarty-chumkov'
    reg=read(W/'registration.json')
    assert git['head']==reg['base'] and reg['read_splits']==['train']
    for f,h in parent['dependencies'].items():assert sha((ROOT if f.startswith('tools/') else V)/f)==h
    assert all(sha(ROOT/f)==h for f,h in reg['evaluators'].items())
    return dict(prior_git_receipt=git,new_git_scan=False,dependencies=parent['dependencies'],train=reg['registry'],versions=reg['trainer'],
                evaluator=reg['evaluators'],assignments=reg['schemes'],review=sha(W/'review/plan.md'),
                control=CONTROL,bases=rt.BASES,thresholds=rt.GATES,borders=rt.BOUNDARY,
                correction=rt.MODES,penalties=heads.REG,layer='nested XM, nested XP width and nested XW laws',
                tasks=rt.mf.TASKS,layout=rt.mf.LAYOUT,retention_min=4,smoothed_mass=[96,24,24])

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
        fresh,earlier,identifiers,sub=parent(inside)
        width,tproof=fb.gradient(earlier,identifiers,'W')
        laws,lawproof=fit_laws(g,inside,stories,weights,ids,('E','T','W'))
        fresh=dict(fresh,forest={'W':width},laws=laws)
        sub.update(width=digest(width),width_fit=digest(tproof),laws=lawproof)
        assert len(sub['inner'])==len(main['inner'])-1
        rows=[heads.row_for(i,g,prep[i],stories[i],fresh,weights[i],ids[i]) for i in excluded]
        independent.extend(rows);order.extend(excluded)
        log.append(dict(part=k,n=len(inside),held=len(excluded),inside=digest(inside),
                        excluded=digest(excluded),overlap=0,features=digest(rows),parent=sub))
    assert len(log)==(5 if tag=='full' else 3) and sorted(order)==sorted(idx)
    assert abs(math.fsum(v['weight'] for v in independent)-len({ids[i] for i in idx}))<1.e-8
    trained,details=heads.train(independent)
    tables,laws_proof=fit_laws(g,idx,stories,weights,ids,rt.mf.TASKS)
    output=dict(model,xw=trained,laws=tables,schema='xw64.1')
    evidence=dict(parent=main,first_level=log,language_sets=len(cache),xw=details,forests=info,laws=laws_proof,
                  xm=bytedigest(xm_model),xp=bytedigest(model),full_digest=digest(output))
    return output,evidence

def twice(tag,idx,part,g,weights,ids,keys,prep,stories):
    print('XW learning',tag,len(idx),now(),flush=True)
    args=tag,idx,part,g,weights,ids,keys,prep,stories
    model,evidence=fit(*args)
    again,verification=fit(*args)
    assert jbytes([model,evidence])==jbytes([again,verification])
    checksum=write_json(D/'models'/(tag+'.json'),model)
    report=dict(sha256=checksum,fit_rows=digest(idx),n=len(idx),twice=True,details=evidence)
    write_json(D/'proof'/(tag+'.json'),report)
    deriv=max(max(t['finite_difference']) for t in evidence['xw']['models'].values())
    print('XW twice',tag,'XM and XP exact, gradient',f'{deriv:.2e}',checksum[:14],now(),flush=True)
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

def diagnostics(grids):
    def select(fn):
        return [i for i,(gate,mode,cut,border) in enumerate(MENU) if fn(rt.MODES[mode][0],border)]
    rows={name:[i] for name,i in CONTROL.items()}
    for ix,key in enumerate(('A','B','J','H','pooled','consensus','direct'),1):
        rows[key]=select(lambda j,b:j==ix)
    rows['gate_only']=select(lambda j,b:j>0 and b<4)
    rows['width_only']=select(lambda j,b:j==0 and b in (4,5))
    rows['tilt_only']=select(lambda j,b:j==0 and b in (6,7))
    rows['width_and_tilt']=select(lambda j,b:j==0 and b>=8)
    rows['new_gate_and_boundary']=select(lambda j,b:j>0 and b>=4)
    assert all(rows.values())
    possible=np.ones(len(MENU),bool)
    for a in grids.values():
        v=a.sum(0,dtype=np.int64)
        t,p,m,n=v[:,16:20].T
        possible&=(40*t>=13*(2*t+p+m))&(10*p<=3*(p+n))
    rows['M3_M5']=np.flatnonzero(possible).tolist()
    return rows

def capability(g,splits,views,locked):
    # Aggregate on C only, after lock. Not a score for a deployable policy.
    out={}
    for scheme,f in splits.items():
        sums=[]
        for k in range(5):
            _,c,_=role(f,k)
            record=dict(rows=len(c),gold=0,strict_tp_cap=0,strict_tp_M=0,strict_tp_XP=0,
                        responses_with_any_strict_match=0)
            for i in c:
                profiles,op=views[scheme+str(k)][i]
                scores,idle,on=profiles[0]
                code,materialize=table(g[i])
                actions=[code(rt.xm.sem_apply(p,op)) for p in (idle,*on)]
                pick=code(rt.decide64(profiles,op,MENU[locked['chosen']['M']]))
                xp=code(rt.decide64(profiles,op,MENU[CONTROL['XP-2982']]))
                assert pick in actions and xp in actions
                metrics=materialize()
                cap=int(metrics[actions,8].max())
                record['gold']+=len(g[i]['spans'])
                record['strict_tp_cap']+=cap
                record['strict_tp_M']+=int(metrics[pick,8])
                record['strict_tp_XP']+=int(metrics[xp,8])
                record['responses_with_any_strict_match']+=int(cap>0)
            sums.append(record)
        total={key:sum(s[key] for s in sums) for key in sums[0]}
        assert total['gold']==213 and total['rows']==551
        assert total['strict_tp_M']==locked['C'][scheme][str(locked['chosen']['M'])][8]
        assert total['strict_tp_XP']==locked['C'][scheme][str(CONTROL['XP-2982'])][8]
        out[scheme]=dict(folds=sums,micro=total)
    write_json(D/'capacity.json',dict(scope='C only',lock=sha(D/'lock.json'),summaries=out,
        note='Per-row ideal choice over twelve actions and off, no threshold. Not an estimate of model quality.'))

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
    print('XW controls verified',n,now(),flush=True)

def compact(model,index):
    out=rt.active_model(model,MENU[index])
    assert out['theta']==model['theta'] and out['recipe']==MENU[index]
    names,laws,_=rt._plans(MENU[index])
    assert sorted(out.get('xw',{}))==sorted(names) and sorted(out.get('laws',{}))==sorted(laws)
    assert ('laws' in out)==bool(MENU[index][1] or MENU[index][-1]>=4)
    return out

def export_full(g,splits,locked,options):
    state,detail=twice('full',list(range(len(g))),splits['v7'],g,*options)
    exports={};metadata={}
    for j in locked['frozen']:
        item=compact(state,j)
        name='XW-'+str(j)
        dest=D/'models'/(name+'.json')
        exports[name]=write_json(dest,item)
        metadata[name]=dict(index=j,recipe=MENU[j],sha256=exports[name],bytes=dest.stat().st_size,
                 theta=digest(item['theta']),active=digest({k:v for k,v in item.items() if k not in ('recipe','schema')}),
                 xw=digest(item.get('xw',{})),xw_heads=sorted(item.get('xw',{})),
                 laws=digest(item.get('laws',{})),tasks=sorted(item.get('laws',{})),eligible=j in locked['eligible'])
    write_json(D/'exports.json',metadata)
    lock(D/'full.json',dict(utc=now(),models=exports,complete_train=detail,results=sha(D/'results.json'),
          counts=sha(D/'counts.csv'),controls=CONTROL,export_manifest=sha(D/'exports.json'),
          lock=sha(D/'lock.json'),training_only=True))
    print('XW full',sha(D/'full.json'),now(),flush=True)

def main():
    inputs=sorted(D.glob('*.py'))+sorted((D/'transport/spanver').glob('*.py'))
    inputs+=[D/'run_xw.ps1',W/'review'/'plan.md',W/'xm/fit_xm.py',W/'xp/fitxp.py',W/'xm/xm_loss.py']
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
    assert all(len(story)==1 and len(story[0][0])==len(story[0][2]) for story in stories)
    assert sum(len(story[0][0]) for story in stories)==ntok
    print('XW approved open inputs',len(g),'tokens',ntok,'alphabet',len(rt.mf.COARSE),now(),flush=True)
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
    locked=freeze(D,MENU,grids,diagnostics=diagnostics(grids))
    assert all(j in locked['frozen'] for j in CONTROL.values())
    assert read(D/'lock.json')==locked
    capability(g,splits,views,locked)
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
    write_counts(D/'counts.csv',vector_report('XW',report['metrics']))
    print('XW all open folds',sha(D/'results.json'),sha(D/'counts.csv'),now(),flush=True)
    export_full(g,splits,locked,options)

if __name__=='__main__':main()
