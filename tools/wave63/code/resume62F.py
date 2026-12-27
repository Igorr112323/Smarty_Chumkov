"""Resume 0.3.0 from fresh open controls. Only the open data source is injected."""
import os
from pathlib import Path
w=Path(os.environ['WORK63'])
os.environ.update(RUN62=str(w/'oldrun'),W60_TMP=str(w/'oldref'),W60_ROOT=os.environ['ROOT_PROJECT'])
from continuity63 import source,sha,read,lock,sys,now
import reference62,signals62,teacher_check62,gridC,fitD,gridD,gridB,common62

def resume(selected):
    g,v,t,f,groups,rec=source()
    prev=rec['receipt']
    def registry():return g,v,t,prev
    def partitions(rows,val,all_train,prov):
        assert (rows is g and val is v and all_train is t and prov is prev)
        return f,groups,rec
    # Reuse the approved inputs and the revalidated, byte-identical assignments.
    # The original metric functions, selection algorithm, and recipes are intact.
    modules=[reference62,signals62,teacher_check62,fitD,gridC]
    for mod in modules:
        assert mod.registry is common62.registry and mod.partitions is common62.partitions
        mod.registry=registry
        mod.partitions=partitions
        assert mod.evaluate is common62.evaluate
        assert mod.rule39.metrics is common62.rule39.metrics
    out=w/'oldrun'
    for d in 'ABD':(out/d).mkdir(exist_ok=True)
    lock(out/'continuation.json',dict(utc=now(),isolation=sha(w/'audit/isolation.json'),assignment=rec['schemes'],
        evaluator=sha(common62.ROOT/'spanver/evaluate.py'),orders=sha(common62.ROOT/'tools/rule39.py'),
        scripts={m.__name__:sha(Path(m.__file__)) for m in modules+[gridD,gridB,common62]},
        resumed=sha(Path(__file__)),steps=['control','signals','teacher','fit','grid','full']))
    steps=dict(control=reference62.controls,signals=lambda:signals62.extract('L','train'),teacher=teacher_check62.run,
               fit=lambda:fitD.fit_D(['P']),grid=lambda:gridD.results_D('P'),full=lambda:fitD.fit_D(['P'],True))
    for name in selected or steps:
        print('start',name,now(),flush=True)
        steps[name]()
        if name=='control':
            a=read(out/'reference.json')
            b=read(w/'audit/reference.json')
            assert {**a,'utc':b['utc']}==b
            for s in f:assert sha(out/(s+'_control.z'))==sha(w/'audit'/(s+'_control.z'))
        print('complete',name,now(),flush=True)
if __name__=='__main__':resume(sys.argv[1:])
