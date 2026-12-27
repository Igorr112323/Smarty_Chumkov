"""Retrospective nested diagnostic across entire families. This is not a new product."""
from review63 import *
import auditgrid63
def select_cross(splits,receipt):
    assert plan('completion')==PLAN_CLOSE
    stages=bytime()
    pins={};winners={};chosen={}
    candidates={scope:[[] for _ in range(5)] for scope in SCHEMES}
    for s in stages:
        decision=read(RUN/s/'lock.json')
        assert read(REVIEW/'counts'/(s+'.json'))['checksums']['lock.json']==sha(RUN/s/'lock.json')
        assert auditgrid63.validate(s)['decision']==sha(RUN/s/'lock.json')
        pins[s]=sha(REVIEW/'grids'/(s+'.json'))
        table=unpackgrid((RUN/s/'grid.g63').read_bytes())
        for scope in SCHEMES:
            for k,ix in enumerate(decision['nested'][scope]):
                r=table[scope][k,ix]
                candidates[scope][k].append(dict(stage=s,option=ix,C=r.tolist(),rank=list(map(str,order63.entries(r)[:8]))))
    for scheme,folds in candidates.items():
        winners[scheme]=[]
        for a in folds:
            best=max(a,key=lambda x:tuple(map(F,x['rank'])))
            winners[scheme].append(best)
    start=lock(REVIEW/'nested_lock.json',dict(utc=now(),plan=PLAN_CLOSE,script=sha(Path(__file__)),
         grid_receipts=pins,schemes=receipt['schemes'],order=stages,C=candidates,winners=winners))
    return start
def check(g,splits,chosen):
    refs=[recount63.evidence(r) for r in g]
    out={};cache={};sources={}
    for name,f in splits.items():
        winners=chosen['winners'][name]
        for role_name in ('C','T'):
            scope=name+'.'+role_name
            assignment=[(i-(role_name=='C'))%5 for i in f]
            paths=[z['stage'] for z in winners]
            for st in paths:
                p=RUN/st/'coords.z'
                if st not in cache:
                    sources[st]=sha(p)
                    cache[st]=unpack(p)
            coords=[cache[paths[k]][scope]['nested'][i] for i,k in enumerate(assignment)]
            ref=[read(RUN/st/'results.json')['metrics'][scope]['nested']['folds'][k] for k,st in enumerate(paths)]
            if role_name=='C':assert ref==[q['C'] for q in winners]
            aggregate=checkrows(refs,coords,assignment,ref)
            assert jbytes(aggregate)==jbytes(slim(test_set(g,coords,assignment)))
            out[scope]=aggregate
            print(scope,paths,aggregate['passed_folds'],brief(unvec(aggregate['total'])),flush=True)
    return lock(REVIEW/'nested.json',dict(utc=now(),script=sha(Path(__file__)),input=sources,
          lock=sha(REVIEW/'nested_lock.json'),metrics=out))
if __name__=='__main__':
    g,v,t,splits,groups,receipt=source()
    start=select_cross(splits,receipt)
    check(g,splits,start)

