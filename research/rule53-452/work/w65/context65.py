"""Read-only use of the prior numerical procedures. Fresh nested train-only fits, without evaluation."""
from start65 import *
import train65 as base, replay65 as rp
import ast,types,gc,time
GP=W/'xgp'
DIR=U/'gfit'
SCRIPT=Path(__file__).resolve()
SIGN='f315d4524ba32b695d0a2eac3f3d313b03b3f69c5880f7d0bcacd5ba7b182d8c'
def guard(event,args):
    if event=='open' and isinstance(args[0],(str,bytes)):
        path=Path(os.fsdecode(args[0]))
        if args[2]&(os.O_CREAT|os.O_TRUNC|os.O_APPEND|os.O_WRONLY|os.O_RDWR):
            if any(d in path.resolve().parents for d in (W,P,V)):raise RuntimeError('read-only parents')
    if event in ('os.remove','os.rmdir','os.rename','subprocess.Popen'):raise RuntimeError('no subprocess or change')
def control():
    assert sha(DIR/'registration.json')==SIGN
    r=read(DIR/'registration.json')
    assert sha(DIR/'plan.md')==r['plan'] and r['picks']==196
    for n,h in r['xgp'].items():assert sha(GP/n)==h,n
    start=read(GP/'start.json')
    old=read(GP/'complete.json')
    assert old['start']==sha(GP/'start.json') and old['splits']==['train']
    assert old['cross_version'] and not old['val_access'] and not old['held_access']
    assert sha(GP/'training.json')==read(GP/'lock.json')['training']
    assert sha(GP/'full.json')==old['models']
    for name,h in start['inputs'].items():
        path=W/name
        assert path.resolve()==path and W in path.parents and sha(path)==h,name
    assert sha(rp.LANE/'complete.json')=='d3474aef8d435c93a0b0e723c27b2a38b0c5073808bbe970d478ddd9fd892ad7'
    env=base.current()
    return dict(script=sha(SCRIPT),reg=SIGN,inputs=digest(start['inputs']),source=old['start'],
                parent_count=len(start['inputs']),versions=env['versions'])
def previous(path,obj):
    assert path in [GP/'isolation.json',GP/'local/fold-indices.json',GP/'auxiliary.json']
    assert jbytes(read(path))==jbytes(obj),path.name
    return sha(path)
def toolkit():
    src=GP/'fitxgp.py'
    assert sha(src)=='f2f4075e0abd9ac0a9c7eee6c39da00bd4dc74bba5a2056260b0bb8b13411899'
    tree=ast.parse(src.read_text('utf8'))
    kept=[node for node in tree.body if node.lineno<270 and node.lineno not in (44,47)]
    assert kept[-1].name=='onefit'
    assert not any(isinstance(t,ast.Call) and isinstance(t.func,ast.Name) and t.func.id in ('save_bytes','freeze','main','metrics') for node in kept for t in ast.walk(node))
    ns={'__file__':str(src),'__name__':'gfit_numerics'}
    exec(compile(ast.Module(body=kept,type_ignores=[]),str(src),'exec'),ns)
    ns['write_json']=previous;ns['lock']=previous
    assert ns['D']==GP and ns['W']==W and ns['Z']==W/'xz'
    rt=ns['rt']
    assert jbytes(ns['MENU'][196])==jbytes(read(GP/'models/XGP-196.json')['recipe'])
    return ns
def preparation(mod):
    rt=mod['rt']
    rows,t,splits,groups,receipt=train_only()
    weights,ids,keys=mod['isolation'](rows,splits,groups,receipt)
    extended=[rt.z.prep64(r['document_text'],r['model_output']) for r in rows]
    prep=[(blocks,op) for blocks,op,records in extended]
    assert all(len(blocks)==len(records)==1 for blocks,op,records in extended)
    perm=[r for r in t if r['source_dataset']=='rushallu_style_v26_regenerated']
    assert len(perm)==395
    aux=mod['lossxx'].Admission(rt.xx,rows,perm,groups,keys,extended,weights)
    mod['check_eligibility'](aux,splits)
    observed=[rt.z.describe64(row['document_text'],row['model_output'],storage) for row,storage in zip(rows,extended,strict=True)]
    stories,codes=zip(*observed)
    mod['RIGHT']=[rt.reverse(row['document_text'],item[0]) for row,item in zip(rows,extended,strict=True)]
    assert all(len(t)==1 and len(t[0])==len(p[0][0][0][1]) for t,p in zip(mod['RIGHT'],prep,strict=True))
    mod['OBS']=mod['precalc'](rows,prep)
    assert sum(len(item[0][0][0][1]) for item in prep)==20836
    assert all(len(story)==1 and len(story[0][0])==len(story[0][2]) for story in stories)
    assert sum(len(story[0][0]) for story in stories)==20836
    assert all((len(a),len(b))==(16,24) for a,b in codes)
    return splits,(rows,weights,ids,keys,prep,stories,codes,extended,aux)
def study(tag):
    assert re.fullmatch('[a-z][a-z0-9]+',tag)
    sys.addaudithook(guard)
    ctl=control()
    out=DIR/tag
    begin=once(out/'start.json',dict(utc=now(),source=ctl,labels=base.ALL,full_separate=True))
    print('Verify',begin,now(),flush=True)
    mod=toolkit()
    splits,training=preparation(mod)
    print('Inputs',len(training[0]),'groups',len(set(training[2].values())),now(),flush=True)
    reports={}
    for label in base.ALL:
        scheme,k=base.parts(label)
        ref=read(GP/'training.json')['folds'][label] if label!='full' else read(GP/'full.json')['complete_train']
        if label!='full':
            assigned=splits[scheme]
            a,c,t=role(assigned,k)
        else:a,c,t,assigned=list(range(551)),[],[],splits['v7']
        _,origin,proof=rp.fitting(label,(a,c,t))
        assert proof==read(rp.LANE/'complete.json')['fits'][label]
        assert ref['twice'] and ref['n']==len(a) and ref['fit_rows']==digest(a)==origin['fit_rows']
        path=out/label
        s=once(path/'start.json',dict(utc=now(),launch=begin,prior=proof,fit_rows=digest(a),counts=[len(a),len(c),len(t)]))
        elapsed=time.perf_counter()
        model,notes=mod['onefit'](label,a,assigned,*training)
        assert jbytes(notes)==jbytes(ref['details']) and jbytes(model)==jbytes(read(GP/'models'/(label+'.json')))
        saved=once(path/'weights.json',model)
        assert saved==ref['sha256']==sha(GP/'models'/(label+'.json'))
        active=once(path/'active.json',dict(model,recipe=mod['MENU'][196]))
        if label=='full':assert active==sha(GP/'models/XGP-196.json')
        reports[label]=once(path/'complete.json',dict(utc=now(),start=s,fit_rows=digest(a),model=saved,active=active,
                nested=digest(notes),support=notes['sha_xgj'],n=len(a),seconds=time.perf_counter()-elapsed,prior_equal=True))
        print('Train',label,len(a),saved[:16],active[:12],now(),flush=True)
        del model,notes
        gc.collect()
    assert ctl==control() and len(set(reports.values()))==11
    print('Complete',once(out/'complete.json',dict(utc=now(),source=begin,recipe=196,proof=reports,metrics=False)),now(),flush=True)
if __name__=='__main__':study(*sys.argv[1:])
