"""Precommitted confirmation on all six grids with unchanged matching and form factors."""
from common63 import *
from continuity63 import source
from grid_check63 import tupleify
import facts63 as facts, ground63 as base
import importlib, time
from probes63 import cases

PLAN='ea24fd1a2107df1c7e86bdc1463c937fcb81d6d549dc9ed1eb7f0ec61d3a62ad'
CONVEY='fca60ae1dc8ca706ecc925efd2f8d5e1e6514ba1d36caacfb42493b963fff62f'
RULE='4a04915f8dcdad750855054cf83e83960e283ed0b13b8054634cf52f56cf23a4'
def date_lock():
    assert plan('facts')==PLAN and plan('pipeline')==CONVEY
    files={n:sha(CODE/n) for n in ('facts63.py','ground63.py','monotone63.py','probes63.py',
                                  'common63.py','continuity63.py','grid_check63.py','combine63.py')}
    assert files['facts63.py']==RULE
    lock(RUN/'facts/start.json',dict(plan=PLAN,convey=CONVEY,utc=now(),global_sha=GLOBAL,selection=SELECTION,
          source=files,stem=sha(ROOT/'spanver/russian_stem.py'),foundation=sha(ROOT/'spanver/module.py'),
          diagnostics=digest(list(cases())),parents={s:sha(RUN/s/'lock.json') for s in 'ABCDEF'}))

def check_probes(predict):
    probes=list(cases())
    flat={}
    for cat in sorted({r['group'] for r in probes})+['all']:
        rows=[r for r in probes if r['group']==cat or cat=='all']
        casts=[predict(r['model_output'],r['document_text']) for r in rows]
        m=evaluate(rows,list(map(mockup,casts)))
        passed=0
        for r,p in zip(rows,casts):
            c=contribution(r,p)
            passed+=int(c[9]+c[10]==0)
        flat[cat]=dict(n=len(rows),passed=passed,total=total25(m),coordinates=digest(casts))
    return flat

def old_data(stage):
    mod=importlib.import_module('fit'+stage+'63')
    p=RUN/stage
    initial=read(p/'start.json')
    assert initial['plan']==plan(stage)
    assert initial['menu']==digest(mod.MENU)
    for file,hash_ in initial['files'].items():assert sha(CODE/file)==hash_
    frozen=read(p/'lock.json')
    training=read(p/'training.json')
    assert sha(p/'training.json')==frozen['training']
    assert sha(p/'start.json')==frozen['start']
    signals=unpack(p/'signals.z')
    assert digest(signals)==training['signals']
    if stage=='D':signals={s:{u:[tupleify(q) for q in r] for u,r in x.items()} for s,x in signals.items()}
    return mod,signals,frozen
def run(st,g,splits,receipt,blocks,features):
    name='P'+st
    p=RUN/name
    if st=='H':
        menu=[('operator',)]
        diag=[0]
        def raw(s,side,n,rec):return ()
        parent='A'
    else:
        mod,tables,prior=old_data(st)
        menu=mod.MENU
        diag=prior['frozen']
        parent=st
        def args(s,side,n):
            signal=tables[s][side][n]
            return (blocks[n],signal) if st in 'AB' else (signal,)
        def raw(s,side,n,rec):return mod.coords(*args(s,side,n),rec)
    lock(p/'start.json',dict(utc=now(),plan=PLAN,source=sha(RUN/'facts/start.json'),menu=digest(menu),
                             diagnostics=diag,combinations=len(menu),parent=sha(RUN/parent/'lock.json')))
    lock(p/'training.json',dict(utc=now(),parent=sha(RUN/parent/'training.json'),schemes=receipt['schemes'],
         signals=digest(features),operator=RULE))
    def predict(s,side,n,x):
        return facts.refine(raw(s,side,n,x),features[n])
    arrays={}
    visits=0
    for s,f in splits.items():
        grid=np.zeros((5,len(menu),25),dtype=np.int32)
        for n,r in enumerate(g):
            enc,mat=table(r)
            def encode(y):
                return enc(facts.refine(y,features[n]))
            if st=='H':
                values=np.asarray([contribution(r,predict(s,'C',n,menu[0]))],np.int32)
            else:
                values=mod.row_grid((encode,mat),*args(s,'C',n))
                if n in (23,140,350):
                    memo={}
                    for i,rec in enumerate(menu):
                        z=predict(s,'C',n,rec)
                        if z not in memo:memo[z]=contribution(r,z)
                        assert tuple(values[i])==memo[z]
                        visits+=1
            grid[(f[n]-1)%5]+=values
        arrays[s]=grid
    pick_=freeze_grid(name,arrays,menu,diag,True)
    result=evaluate_fold(name,g,splits,menu,arrays,predict,pick_)
    lock(p/'replay.json',dict(utc=now(),lock=sha(p/'lock.json'),result=sha(p/'results.json'),export=sha(p/'coords.z'),
          grid=sha(p/'grid.g63'),spot=visits,source=sha(RUN/'facts/start.json')))
def main():
    date_lock()
    g,v,t,splits,groups,receipt=source()
    tic=time.perf_counter()
    path=RUN/'facts'
    features=[facts.inspect(r['model_output'],r['document_text']) for r in g]
    for row,events in zip(g,features):
        assert all(0<=l<=r<len(row['model_output']) for (l,r),_ in events)
        assert all(e[0][1]<f[0][0] for e,f in zip(events,events[1:]))
    print('facts',len(g),digest(features),time.perf_counter()-tic,flush=True)
    pack(path/'events.z',features)
    lock(path/'events.json',dict(utc=now(),n=len(g),digest=digest(features),file=sha(path/'events.z')))
    marks=check_probes(lambda a,d:facts.refine((),facts.inspect(a,d)))
    lock(path/'diagnostic.json',marks)
    print('development probes',marks['all']['passed'],marks['all']['n'],flush=True)
    blocks=[list(base.prepare(r['model_output'],r['document_text'])) for r in g]
    for st in sys.argv[1:] or 'HABCDEF':
        run(st,g,splits,receipt,blocks,features)
        print('verified',st,now(),flush=True)
if __name__=='__main__':main()
