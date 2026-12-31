"""XGL open training, calibration, outer replay, compact exports and ABI verification."""
from guard import *
import base_xgl as base
import train_xgl as trainer
import grid_xgl as grid
import control_xgl as control
import subprocess,time
rt=base.gl
MENU=grid.MENU
def begin_once():
    assert not (D/'start.json').exists() and not (D/'local/contrasts.json').exists()
    from extractxgl import license_check
    encoder=license_check()
    import selftest
    trial=selftest.fabricated()
    for q in (0,1,2,3,4,5,23,41,177,529,706):
        control.restore(trial,rt.active_model(trial,MENU[q]),MENU[q])
    assert bytesha(dict(rt.active_model(trial,MENU[5]),recipe=rt.BASE))==projections['v70']['active']
    print('XGL preflight restoration, 11 numerical projections verified',flush=True)
    meta=dict(encoder=encoder,source_XZ=base.train.checks(),observer=base.observer.equivalent(),
        tables=rt.REGIMES,lambdas=trainer.LAMBDA,ridge=rt.j.REG,scale=65536,projection=reg['projection'],
        powers=rt.POWER,biases=rt.BIAS,mix=rt.MIX,kappa=rt.KAPPA,control=grid.CONTROL,
        no_teacher=5,xgj_control=799,anchor=rt.BASE,support=5,cap=1.5,
        label_free_encoder=True,transfer_encoder=False,rule='before T',dob=sha(D/'audit/preflight.md'))
    begin(D,MENU,paths(),meta)
    verified()
def isolation(g,splits,groups,receipt):
    assert len(g)==551 and len(groups)==533 and sum(bool(q['spans']) for q in g)==195
    assert sum(len(q['spans']) for q in g)==213 and all(q['split']=='train' for q in g)
    assert all(len(q['document_text'])<=65536 and len(q['model_output'])<=4096 for q in g)
    assert receipt['schemes']==read(W/'registration.json')['schemes']
    if not (D/'isolation.json').exists():return base.isolation(g,splits,groups,receipt)
    sign=read(D/'isolation.json')
    assert sign['start']==sha(D/'start.json') and sign['schemes']==receipt['schemes']
    weights={i:1./len(group) for group in groups for i in group}
    ids={i:m for m,group in enumerate(groups) for i in group}
    keys=[data_keys(r) for r in g]
    for s,f in splits.items():
        for k in range(5):
            a,c,t=role(f,k)
            for x,y in ((a,c),(a,t),(c,t)):base.disjoint(x,y,ids,keys)
            assert [sign['folds'][s+str(k)][q]['indices'] for q in 'ACT']==[digest(x) for x in (a,c,t)]
    write_json(D/'local/fold-indices.json',dict(splits=splits,groups=[ids[i] for i in range(len(g))]))
    return weights,ids,keys
def training_inputs(g,allrows,splits,groups,receipt):
    weights,ids,keys=isolation(g,splits,groups,receipt)
    extended=[rt.z.prep64(q['document_text'],q['model_output']) for q in g]
    prep=[(blocks,op) for blocks,op,records in extended]
    assert all(len(blocks)==len(records)==1 for blocks,op,records in extended)
    permitted=[r for r in allrows if r['source_dataset']=='rushallu_style_v26_regenerated']
    assert len(permitted)==395
    aux=base.lossxx.Admission(rt.xx,g,permitted,groups,keys,extended,weights)
    base.check_eligibility(aux,splits)
    for f in ('isolation.json','auxiliary.json'):
        current=read(D/f);earlier=read(J/f)
        assert current.pop('start')==sha(D/'start.json') and earlier.pop('start')==sha(J/'start.json')
        assert current==earlier
    observations=[rt.z.describe64(row['document_text'],row['model_output'],storage) for row,storage in zip(g,extended,strict=True)]
    stories,codes=zip(*observations)
    extension=list(zip(extended,codes,strict=True))
    assert sum(len(v[0][0][0][1]) for v in prep)==20836
    assert all(len(story)==1 and len(story[0][0])==len(story[0][2]) for story in stories)
    assert sum(len(story[0][0]) for story in stories)==20836
    assert all((len(a),len(b))==(16,24) for a,b in codes)
    first,second=[read(D/(p+'.json'))['result'] for p in ('prepare','replay')]
    assert first==second and first['input_only'] and not first['transferred']
    assert first['start']==sha(D/'start.json') and first['scores']==sha(D/'local/contrasts.json')
    assert first['encoder']==digest(read(D/'start.json')['definition']['encoder'])
    inputs=trainer.Inputs(g,prep,read(D/'local/contrasts.json'))
    print('XGL isolated data + teacher',len(inputs.obs),first['scores'],now(),flush=True)
    return inputs,extension,(g,weights,ids,keys,prep,stories,codes,extended,aux)
def frozen_views(tag,part,indices,extension,g,model):
    """Compact numeric fold cache, no text. No T views permitted before lock."""
    assert part in ('C','T')
    if part=='T':assert (D/'lock.json').exists() and (D/'benefit.json').exists()
    p=D/'local'/('views-'+part+'-'+tag+'.json')
    bind=dict(part=part,fit=bytesha(model),indices=digest(indices),start=sha(D/'start.json'),
              freeze=sha(D/'lock.json') if part=='T' else None)
    def nested(x):
        if isinstance(x,list):return tuple(map(nested,x))
        assert type(x) in (int,float,bool) or x is None
        return x
    if not p.exists():
        values=[]
        for i in indices:
            profiles,op=rt.generate64(g[i]['model_output'],extension[i],model)
            assert len(profiles)==1
            controls,raw,code,head,shifts,regions=profiles[0]
            assert digest(head)==digest(model['xz'][1])
            assert op==extension[i][0][1]
            values.append([controls,raw,shifts,regions])
        write_json(p,dict(binding=bind,values=values,sha256=digest(values)))
    stored=read(p)
    assert stored['binding']==bind and digest(stored['values'])==stored['sha256']
    view={}
    for i,values in zip(indices,stored['values'],strict=True):
        controls,raw,shifts,regions=nested(values)
        op=extension[i][0][1]
        view[i]=([(controls,raw,extension[i][1],model['xz'][1],shifts,regions)],op)
    return view
def folded(g,splits,inputs,extension,options,receipt):
    logs={};views={};grids={};cache={}
    for s,f in splits.items():
        panels=[]
        for k in range(5):
            a,c,_=role(f,k)
            tag=s+str(k)
            model,logs[tag]=trainer.twice(tag,inputs,a,f,*options)
            views[tag]=frozen_views(tag,'C',c,extension,g,model)
            record=D/'proof'/('panel-'+tag+'.json')
            data=D/'local'/('panel-'+tag+'.i4')
            view_hash=sha(D/'local'/('views-C-'+tag+'.json'))
            if not record.exists():
                m=grid.panel(g,views[tag],c)
                sig=save_bytes(data,m.astype('<i4',copy=False).tobytes('C'))
                write_json(record,dict(view=view_hash,grid=sig,fold=tag,scope='C',fit=bytesha(model),rows=digest(c)))
            manifest=read(record)
            assert manifest==dict(view=view_hash,grid=sha(data),fold=tag,scope='C',fit=bytesha(model),rows=digest(c))
            m=np.fromfile(data,dtype='<i4').reshape(grid.N,25)
            assert m.min()>=0
            cache[tag]=sha(record)
            panels.append(m)
            print('XGL saved calibration',tag,sha(record)[:16],now(),flush=True)
        grids[s]=np.asarray(panels)
    when=read(D/'training.json')['utc'] if (D/'training.json').exists() else now()
    write_json(D/'training.json',dict(utc=when,splits=receipt['schemes'],folds=logs,control=grid.CONTROL,
            start=sha(D/'start.json'),isolation=sha(D/'isolation.json'),auxiliary=sha(D/'auxiliary.json'),
            encoder=[sha(D/(q+'.json')) for q in ('prepare','replay')],tokens=20836,core=len(g),groups=533,cache=cache))
    locked=grid.block(grids)
    assert sha(D/'training.json')==locked['training']
    if not (D/'results.json').exists():
        for s,f in splits.items():
            for k in range(5):
                _,_,t=role(f,k);tag=s+str(k)
                path=D/'models'/(tag+'.json')
                assert sha(path)==logs[tag]['sha256'] and not set(t)&set(views[tag])
                views[tag].update(frozen_views(tag,'T',t,extension,g,read(path)))
        def predict(s,part,i,k,j):
            profiles,op=views[s+str(k)][i]
            return rt.decide64(profiles,op,MENU[j])
        grid.paired_nested(g,splits,grids,predict)
        metrics(D,MENU,g,splits,grids,predict)
    report=read(D/'results.json')
    assert report['lock']==sha(D/'lock.json') and report['local_coords']==sha(D/'local/coords.json')
    assert read(D/'paired-nested.json')['lock']==report['lock']
    ref=control.compare_controls(report)
    changes=control.changes(g,splits,report)
    fc=write_counts(D/'counts.csv',vector_report('XGL',report['metrics']))
    print('XGL measured with six verified controls',sha(D/'results.json'),fc,now(),flush=True)
    state,detail=trainer.twice('full',inputs,list(range(len(g))),splits['v7'],*options)
    models,active,exports=control.exports(state,locked)
    when=read(D/'full.json')['utc'] if (D/'full.json').exists() else now()
    write_json(D/'full.json',dict(utc=when,models=models,complete_train=detail,results=sha(D/'results.json'),
        counts=fc,controls=ref,lock=sha(D/'lock.json'),training_only=True,active=active,export_manifest=exports,
        changes=changes,paired=sha(D/'paired-nested.json'),benefit=sha(D/'benefit.json')))
    print('XGL full export',sha(D/'full.json'),now(),flush=True)
def verify(g,splits,force=False):
    verified()
    full=read(D/'full.json')
    assert full['lock']==sha(D/'lock.json') and full['results']==sha(D/'results.json')
    assert full['export_manifest']==sha(D/'exports.json') and full['active']==sha(D/'active/folds.json')
    payload=jbytes(dict(data=[[r['document_text'],r['model_output']] for r in g],splits=splits))
    proof={}
    for exe,abi in ((sys.executable,'3.12.14'),(os.environ['PY10'],'3.10.11')):
        path=D/('standalone-'+abi+'.json')
        if not path.exists() or force:
            run=subprocess.run([str(exe),'-I','-S','-B','-u','-X','utf8',str(D/'checkxgl.py')]+(['--fresh'] if force else []),
                  cwd=D,input=payload,stdout=subprocess.PIPE,check=True)
            record=json.loads(run.stdout)
            assert record['python']==abi
            write_json(path,record)
        record=read(path)
        assert record['full']==sha(D/'full.json') and record['python']==abi
        assert record['equal']==record['tested'] and record['direct']==2204
        proof[abi]=record
        print('XGL independent ABI',abi,record['tested'],now(),flush=True)
    for key in ('coordinates','numerical_channels','compact','full_parity','nohint','direct','features'):
        assert proof['3.10.11'][key]==proof['3.12.14'][key],key
    when=read(D/'complete.json')['utc'] if (D/'complete.json').exists() else now()
    h=write_json(D/'complete.json',dict(utc=when,models=sha(D/'full.json'),results=sha(D/'results.json'),
      start=sha(D/'start.json'),standard_library=proof,cross_version=True,splits=['train'],val_access=False,
      held_access=False,controls=full['controls'],changes=full['changes'],benefit=full['benefit'],
      exports=full['export_manifest'],active=full['active'],auxiliary=sha(D/'auxiliary.json'),
      isolation=sha(D/'isolation.json'),paired=full['paired'],encoder=read(D/'training.json')['encoder']))
    print('XGL complete',h,now(),flush=True)
def main():
    assert sys.argv[1:] in (['begin'],['continue'],['verify'])
    if sys.argv[1]=='begin':return begin_once()
    started=verified()
    assert jbytes(read(D/'menu.json')['menu'])==jbytes(MENU)
    g,empty,allrows,splits,groups,receipt=source_train()
    assert empty==[] and receipt['schemes']==read(W/'registration.json')['schemes']
    if sys.argv[1]=='verify':
        assert read(D/'training.json')['splits']==receipt['schemes']
        return verify(g,splits,True)
    assert not (D/'complete.json').exists()
    if not (D/'full.json').exists():
        inputs,extension,options=training_inputs(g,allrows,splits,groups,receipt)
        del allrows
        folded(g,splits,inputs,extension,options,receipt)
    verify(g,splits)
if __name__=='__main__':main()
