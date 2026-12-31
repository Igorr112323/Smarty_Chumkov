"""XZ train-only nested fitting, calibration, fixed outer assessment and compact export."""
from pathlib import Path
import sys,os,itertools,hashlib,math,importlib.util
if not __debug__:raise RuntimeError('Run without -O')
D=Path(__file__).resolve().parent
W=D.parent
V=Path(os.environ['WORK63']).resolve()/'code'
assert W==Path(os.environ['WORK64']).resolve()==Path('F:/Smarty_Chumkov_work/work/w64')
assert D==W/'xz'
def offline(event,args):
    if event in ('socket.connect','socket.bind','socket.getaddrinfo','socket.sendto'):
        raise RuntimeError('No network')
sys.addaudithook(offline)
sys.path[:0]=[str(D),str(W)]
from flow64 import *
from common62 import data_keys
assert sha(D/'plan.md')=='56a445cabc5405e2aca65360ae0de2b48ec2150ad7566190e1c93434d9107b67'
assert sha(D/'registration.json')=='a28389b4c15838139a9c5fa40bdfc60d4bc0b95d3d7b9cf004255168aa0fb150'
assert sha(W/'review/plan.md')=='93d1b7ba9969f3ba359c1af80ead79946160636abc146a0c9c328a54231d4ca0'
assert sha(W/'flow64.py')==read(D/'registration.json')['flow']
assert sha(W/'xm/start.json')=='d6c2a38d15782c9a22c7a101e1559ff8b42fc42dc531eb4d4f633e4d86e53aeb'
assert sha(W/'xp/start.json')=='aee435e7d8733200767dd0a9192d84c875b06ea038d621679378750db8c87045'
REFERENCE=dict(xm='c36faeaa89a15c5beef9303c18aca1c1c5c75fb2dd306fb30b318fa7b0f9dbe9',
               xp='23c883d9a6ba283ec0d7bacb34195c583d2ca132802ecf8088822be4ec5d7fe4',
               xx='a5927fc10fce7e14d0893827a642f49eb317eb918876e261e0574a58e8cde3d2',
               xw='589c019a361bd291083e5dde7a9ae1a4197ff2b99c1a97344f03991cb924710e')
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
assert sha(W/'xx/start.json')=='4595490f8363775e458041fefb16dab467f977306c13c07d751ea533e152a7c2'
assert sha(W/'xx/plan.md')==read(D/'registration.json')['xx_plan']
assert sha(W/'xx/lossxx.py')==sha(D/'lossxx.py')=='14351531d88a9dfde70724ffe759701d498d4941058ce69464fe18823225e446'
assert sha(W/'xx/core/spanver/xx64.py')==sha(D/'transport/spanver/xx64.py')=='dfe0071c8d33ba317acaa3131f626a0bbff817c605bf35a16e1d1f1965c28b90'
assert sha(W/'xw/transport/spanver/motifs64.py')==sha(D/'transport/spanver/motifs64.py')=='28a7aba1b97f32d150401ce85f65f6c397d7676a782d70c665c3257b1a5066d2'
assert sha(W/'xx/isolation.json')==read(W/'xx/complete.json')['isolation']
assert read(W/'xx/lock.json')['definitions']['1208']==[2,1,1,0,1,1,2]
src=(D/'xz_laws.py').read_text(encoding='utf8')
prior=(W/'xw/xw_laws.py').read_text(encoding='utf8')
assert prior[prior.index('def law('):prior.index('def fit_laws(')].strip() in src
spec=importlib.util.spec_from_file_location('xz_portable',D/'transport/spanver/__init__.py')
pkg=importlib.util.module_from_spec(spec)
sys.modules['xz_portable']=pkg
spec.loader.exec_module(pkg)
from xz_portable import xz64 as rt
import xz_loss as heads,lossxx
from xz_laws import fit_E
import base_xz as fb
import xm_loss
assert Path(rt.__file__).resolve()==D/'transport/spanver/xz64.py'
assert Path(xm_loss.__file__).resolve()==D/'xm_loss.py'
fb.verify_original(W)
MENU=rt.menu64()
assert len(MENU)==8106==read(D/'registration.json')['count']
CONTROL={'XM-3127':0,'XM-3860':1,'XP-2982':2,'XX-1208':3,'XW-3974':4}
SPEED=MENU.index(rt.SPEED)
assert SPEED>=6 and SPEED%2==1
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
                control=CONTROL,xx=rt.XX_RECIPE,scales=rt.ALPHA,bias=rt.BIAS,prices=rt.GUARD,
                directions=rt.DIRECTION,cost=rt.COST,location=rt.LOCATION,penalties=heads.PENALTIES,
                speed=SPEED,alphabet=59,contexts=[2,5,9],masses=[6,3,1.5],
                training='core only for switching, XX permitted v26 only for post-decision localization')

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

def expectation(tag,fam):
    if tag=='full':return read(W/fam/'full.json')['complete_train']
    return read(W/fam/'training.json')['folds'][tag]

def fit(tag,idx,part,g,weights,ids,keys,prep,stories,codes,extended,aux):
    aux.cached.clear()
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
    # XX is trained for localization only. Its model is never given to the switch trainer.
    locator,loc_proof=aux.train(idx,part)
    xx_state=dict(model,locator=locator)
    xx_prior=expectation(tag,'xx')
    assert bytedigest(xx_state)==xx_prior['sha256'] and digest(idx)==xx_prior['fit_rows']
    assert digest(loc_proof)==digest(xx_prior['details']['fit'])
    xw_prior=expectation(tag,'xw')['details']
    assert xw_prior['xp']==bytedigest(model) and xw_prior['xm']==bytedigest(xm_model)
    e,proof_e=fit_E(g,idx,stories,weights,ids)
    assert proof_e==xw_prior['laws']['tasks']['E'] and digest(e)==proof_e['hash']
    # Separate inner fits for each omitted document partition.
    independent=[];log=[];order=[]
    for k in sorted({part[i] for i in idx}):
        inside=[i for i in idx if part[i]!=k]
        excluded=[i for i in idx if part[i]==k]
        disjoint(inside,excluded,ids,keys)
        fresh,earlier,identifiers,sub=parent(inside)
        width,tproof=fb.gradient(earlier,identifiers,'W')
        e_inner,evidence_inner=fit_E(g,inside,stories,weights,ids)
        ref=next(t for t in xw_prior['first_level'] if t['part']==k)
        assert ref['inside']==digest(inside) and ref['excluded']==digest(excluded)
        assert evidence_inner==ref['parent']['laws']['tasks']['E'] and digest(width)==ref['parent']['width']
        assert sub['sha']==ref['parent']['sha'] and sub['features']==ref['parent']['features']
        assert len(sub['inner'])==len(main['inner'])-1
        xp_only=dict(fresh,forest={'W':width},law=e_inner)
        # Freeze switch labels before XX is run on this set.
        rows=[heads.row_for(i,g,prep[i],stories[i],codes[i],xp_only,weights[i]) for i in excluded]
        core_hash=digest(rows)
        sub_locator,sub_proof=aux.train(inside,part)
        assert sub_proof['ranks']['ids']==digest(inside)
        assert sub_proof['ranks']['intersection']==sub_proof['ranks']['v19_used']==0
        for group in sub_proof['inner']:
            assert group['rank']['intersection']==group['rank']['v19_used']==0
        for i in excluded:
            pair,events=prep[i][0][0]
            sample=rt.xm.sample64(g[i]['model_output'],pair,events,xp_only)
            _,_,off,on,_,_=rt.observed(sample,pair[0]['coords'],prep[i][1],xp_only)
            shifted=rt.localize(sample,extended[i][2][0],dict(locator=sub_locator),on)
            assert bool(shifted)==bool(on)
            assert bool(rt.xm.sem_apply(on,prep[i][1]))==bool(rt.xm.sem_apply(shifted,prep[i][1]))
        assert digest(rows)==core_hash
        sub.update(width=digest(width),width_fit=digest(tproof),law=evidence_inner,auxiliary=sub_proof,
                   unchanged_labels=True,compared=len(excluded))
        independent.extend(rows);order.extend(excluded)
        log.append(dict(part=k,n=len(inside),held=len(excluded),inside=digest(inside),
                        excluded=digest(excluded),overlap=0,features=digest(rows),parent=sub))
    assert len(log)==(5 if tag=='full' else 3) and sorted(order)==sorted(idx)
    assert abs(math.fsum(v['weight'] for v in independent)-len({ids[i] for i in idx}))<1.e-8
    trained,details=heads.train(independent)
    output=dict(xx_state,xz=trained,law=e,schema='xz64.1')
    evidence=dict(parent=main,first_level=log,language_sets=len(cache),xz=details,forests=info,
                  xx=bytedigest(xx_state),localization=loc_proof,law=proof_e,
                  xm=bytedigest(xm_model),xp=bytedigest(model),full_digest=digest(output))
    return output,evidence

def twice(tag,idx,part,g,weights,ids,keys,prep,stories,codes,extended,aux):
    print('XZ learning',tag,len(idx),now(),flush=True)
    args=tag,idx,part,g,weights,ids,keys,prep,stories,codes,extended,aux
    model,evidence=fit(*args)
    again,verification=fit(*args)
    assert jbytes([model,evidence])==jbytes([again,verification])
    checksum=write_json(D/'models'/(tag+'.json'),model)
    report=dict(sha256=checksum,fit_rows=digest(idx),n=len(idx),twice=True,details=evidence)
    write_json(D/'proof'/(tag+'.json'),report)
    err=max(info['replay'] for info in evidence['xz']['heads'])
    print('XZ twice',tag,'XM/XP/XX/E exact, residual',f'{err:.2e}','switchable',evidence['xz']['switchable'],
          checksum[:14],now(),flush=True)
    return model,report

def calc_grid(g,view,ids):
    out=np.zeros((len(MENU),25),np.int32)
    for i in ids:
        code,materialize=table(g[i])
        profiles,op=view[i]
        assert len(profiles)==1
        controls,off,on,items=profiles[0]
        select=lambda p:code(rt.xm.sem_apply(p,op))
        idle=select(off)
        positive=np.asarray([select(x) for x in on],np.int32)
        baseline=np.asarray([select(t) for t in controls],np.int32)
        assert bool(rt.xm.sem_apply(on[0],op))==bool(rt.xm.sem_apply(on[1],op))
        gains=np.fromiter((rt.gain(item,a,b,h) for item in items
                for a in range(3) for b in range(6) for h in range(5)),float).reshape(5,3,6,5)
        active=np.asarray([row[0] for row in items])[:,None,None,None,None,None]
        permit=np.asarray([[row[1] and way in (0,row[2]) for way in rt.DIRECTION]
                           for row in items])[:,None,None,None,:,None]
        change=permit&(gains[:,:,:,:,None,None]>np.asarray(rt.COST))
        chosen=np.where(np.logical_xor(active,change)[...,None],positive,idle)
        indices=np.concatenate((baseline,chosen.ravel()))
        assert len(indices)==len(MENU)
        for j in list(range(0,len(MENU),91))+list(range(6))+[SPEED]:
            assert indices[j]==code(rt.decide64(profiles,op,MENU[j]))
        costs=materialize()
        assert np.array_equal(costs[indices[2::2],16:20],costs[indices[3::2],16:20])
        out+=costs[indices]
    return out

def diagnostics(grids):
    def select(fn):
        return [i for i,r in enumerate(MENU) if r[0]>=0 and fn(r)]
    rows={name:[i] for name,i in CONTROL.items()}
    rows.update(XW_XX=[5],speed=[SPEED])
    for k in rt.KIND:rows['model_'+str(k)]=select(lambda r:r[0]==k)
    for j,name in enumerate(('both','only_on','only_off')):rows[name]=select(lambda r:r[4]==j)
    rows['answer_gain']=select(lambda r:r[3]==0)
    rows['guarded']=select(lambda r:r[3]!=0)
    rows['xp_new']=select(lambda r:r[-1]==0)
    rows['xx_new']=select(lambda r:r[-1]==1)
    arrays=[a.sum(0,dtype=np.int64) for a in grids.values()]
    allowed=np.ones(len(MENU),bool)
    reached=allowed.copy()
    for a in arrays:
        t,p,m,n=a[:,16:20].T
        allowed&=10*p<=3*(p+n)
        reached&=40*t>=13*(2*t+p+m)
        assert np.array_equal(a[2::2,16:20],a[3::2,16:20])
    rows['M3_M5']=np.flatnonzero(allowed&reached).tolist()
    best=choose(arrays,range(len(MENU)))
    if best>=2:rows['partner_M']=[best^1]
    feasible=np.flatnonzero(allowed).tolist()
    if feasible:
        def f(i):
            return min(F(2*int(a[i,16]),int(2*a[i,16]+a[i,17]+a[i,18])) for a in arrays)
        maximum=max(map(f,feasible))
        found=choose(arrays,[i for i in feasible if f(i)==maximum])
        rows['answer_max']=[found]
        if found>=2:rows['partner_answer_max']=[found^1]
    return rows

def answer_changes(report,locked,g,splits):
    archive=read(D/'local/coords.json')
    assert report['local_coords']==sha(D/'local/coords.json')
    result={}
    for scope,sets in archive.items():
        result[scope]={}
        scheme,part=scope.split('.')
        for name,seq in sets.items():
            indices=locked['nested'][name[-1]][scheme] if name.startswith('nested') else [int(name)]*5
            aggregate=[]
            for k,j in enumerate(indices):
                recipe=MENU[j]
                initial=sets[str(rt.anchor(recipe))]
                sample=role(splits[scheme],k)[1 if part=='C' else 2]
                counts=dict(corrected_fn=0,corrected_fp=0,new_fn=0,new_fp=0,same=0)
                original=[0,0,0,0]
                for i in sample:
                    gold=bool(g[i]['spans'])
                    before=bool(initial[i]);after=bool(seq[i])
                    original[(0 if gold else 1)+(0 if before else 2)]+=1
                    if before==after:status='same'
                    elif gold:status='corrected_fn' if after else 'new_fn'
                    else:status='new_fp' if after else 'corrected_fp'
                    counts[status]+=1
                p=counts['corrected_fn']-counts['new_fn']
                q=counts['new_fp']-counts['corrected_fp']
                check=[u+v for u,v in zip(original,(p,q,-p,-q))]
                assert check==report['metrics'][scope][name]['folds'][k][16:20]
                assert sum(counts.values())==len(sample)
                aggregate.append(counts)
            result[scope][name]=dict(folds=aggregate,micro={key:sum(r[key] for r in aggregate)
                 for key in aggregate[0]},anchors=[rt.anchor(MENU[j]) for j in indices])
    write_json(D/'changes.json',dict(summaries=result,results=sha(D/'results.json'),lock=sha(D/'lock.json'),
                                   note='Each trial compared with its own prespecified anchor.'))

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
    print('XZ controls verified',n,now(),flush=True)

def compact(model,index):
    out=rt.active_model(model,MENU[index])
    assert out['theta']==model['theta'] and out['recipe']==MENU[index]
    assert ('switch' in out)==(MENU[index][0]>=0)
    assert ('xx' in out)==bool(MENU[index][-1])
    assert ('law' in out)==rt.need_e(MENU[index])
    return out

def export_full(g,splits,locked,options):
    state,detail=twice('full',list(range(len(g))),splits['v7'],g,*options)
    exports={};metadata={}
    for j in locked['frozen']:
        item=compact(state,j)
        name='XZ-'+str(j)
        dest=D/'models'/(name+'.json')
        exports[name]=write_json(dest,item)
        metadata[name]=dict(index=j,recipe=MENU[j],sha256=exports[name],bytes=dest.stat().st_size,
                 theta=digest(item['theta']),active=digest({k:v for k,v in item.items() if k not in ('recipe','schema')}),
                 switch=digest(item.get('switch',{})),xx=digest(item.get('xx',{})),
                 law=digest(item.get('law',{})),eligible=j in locked['eligible'])
    write_json(D/'exports.json',metadata)
    lock(D/'full.json',dict(utc=now(),models=exports,complete_train=detail,results=sha(D/'results.json'),
          counts=sha(D/'counts.csv'),controls=CONTROL,changes=sha(D/'changes.json'),export_manifest=sha(D/'exports.json'),
          lock=sha(D/'lock.json'),training_only=True))
    print('XZ full',sha(D/'full.json'),now(),flush=True)

def main():
    inputs=sorted(D.glob('*.py'))+sorted((D/'transport/spanver').glob('*.py'))
    inputs+=[D/'run_xz.ps1',W/'review'/'plan.md',W/'xm/fit_xm.py',W/'xp/fitxp.py',W/'xm/xm_loss.py']
    inputs+=[W/family/name for family in REFERENCE for name in SOURCES]
    inputs+=[W/'xw/xw_laws.py',W/'xw/transport/spanver/motifs64.py',W/'xx/plan.md',W/'xx/isolation.json',
             W/'xx/core/spanver/xx64.py',W/'xx/lossxx.py']
    begin(D,MENU,inputs,checks())
    g,none,allrows,splits,groups,receipt=source_train()
    assert none==[]
    weights,ids,keys=isolation(g,splits,groups,receipt)
    extended=[rt.prep64(row['document_text'],row['model_output']) for row in g]
    prep=[(blocks,op) for blocks,op,records in extended]
    assert all(len(blocks)==len(records)==1 for blocks,op,records in extended)
    permitted=[r for r in allrows if r['source_dataset']=='rushallu_style_v26_regenerated']
    del allrows
    assert len(permitted)==395
    aux=lossxx.Admission(rt.xx,g,permitted,groups,keys,extended,weights)
    check_eligibility(aux,splits)
    observations=[rt.describe64(row['document_text'],row['model_output'],storage) for row,storage in zip(g,extended)]
    stories,codes=zip(*observations)
    ntok=sum(len(item[0][0][0][1]) for item in prep)
    assert ntok==20836
    assert all(len(story)==1 and len(story[0][0])==len(story[0][2]) for story in stories)
    assert sum(len(story[0][0]) for story in stories)==ntok
    assert all((len(a),len(b))==(16,24) for a,b in codes)
    print('XZ approved switch inputs',len(g),'tokens',ntok,'only XX sees v26',now(),flush=True)
    options=weights,ids,keys,prep,stories,codes,extended,aux
    logs={};views={};grids={}
    def inference(model,index):
        return {i:rt.generate64(g[i]['model_output'],extended[i],observations[i],model) for i in index}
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
    locked=freeze(D,MENU,grids,diagnostics=diagnostics(grids))
    assert all(j in locked['frozen'] for j in CONTROL.values())
    assert read(D/'lock.json')==locked
    assert all(j in locked['frozen'] for j in [*range(6),SPEED])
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
    answer_changes(report,locked,g,splits)
    write_counts(D/'counts.csv',vector_report('XZ',report['metrics']))
    print('XZ all open folds',sha(D/'results.json'),sha(D/'counts.csv'),now(),flush=True)
    export_full(g,splits,locked,options)

if __name__=='__main__':main()
