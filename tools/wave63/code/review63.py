"""Open data audit. No new inference. Compare all trajectories with an independent integer implementation."""
from common63 import *
from continuity63 import source
from delivery63 import STARTERS
from storage62 import unpackgrid
from datetime import datetime
import recount63,order63
PLAN_CLOSE='b9b97307b5e6e7c803c90ca1d3c2fb54bcbd22c996d4d6275fbf49f92f750e5e'
EXPECTED=STARTERS+('Y','Z','AA','AC','AD','AE','AF','AG','AH','AI')
REVIEW=RUN/'certificates'
def phase(stage):return 'facts' if stage.startswith('P') else stage
def stamp(stage):
    p=PLANS/phase(stage)/'registration.json'
    return datetime.fromisoformat(read(p)['utc'])
def bytime():
    assert len(EXPECTED)==39==len(set(EXPECTED))
    return sorted(EXPECTED,key=stamp)
def checksources(stage,receipt):
    d=RUN/stage
    root=read(d/'start.json')
    reg=phase(stage)
    assert root['plan']==plan(reg)
    if reg=='facts':
        parent=stage[1:] if stage!='PH' else 'A'
        assert root['parent']==sha(RUN/parent/'lock.json')
        assert root['source']==sha(RUN/'facts/start.json')
        tree=read(RUN/'facts/start.json')
        sources=tree['source']
    else:
        tree=root
        sources=root['files']
    assert tree['global_sha']==GLOBAL and tree['selection']==SELECTION
    assert all(sha(CODE/k)==h for k,h in sources.items())
    training=read(d/'training.json')
    assert receipt['schemes']==training['schemes']
    if reg=='facts':
        assert training['parent']==sha(RUN/parent/'training.json')
        assert training['operator']==sha(CODE/'facts63.py')
    else:
        assert set(training['training'])=={s+str(k) for s in SCHEMES for k in range(5)}
    l=read(d/'lock.json')
    assert l['start']==sha(d/'start.json') and l['training']==sha(d/'training.json')
    assert l['size']==root['combinations'] and l['menu']==root['menu']
    report=read(d/'results.json')
    assert report['lock']==sha(d/'lock.json') and report['protocol_version']=='1.0.0'
    times=[stamp(stage),*[datetime.fromisoformat(u['utc']) for u in (root,training,l,report)]]
    assert times==sorted(times)
    fixes={}
    if stage=='AG':
        a=read(d/'axis.json')
        assert a['plan']==plan('axis') and a['code']==sha(CODE/'fitAGrepair63.py')
        assert a['parent']==sha(CODE/'fitAG63.py')
        assert datetime.fromisoformat(read(PLANS/'axis/registration.json')['utc'])<=datetime.fromisoformat(a['utc'])<=times[3]
        fixes['axis.json']=sha(d/'axis.json')
    pins={k:sha(d/k) for k in ('start.json','training.json','lock.json','grid.g63','results.json','coords.z')}
    return dict(stage=stage,plan=reg,receipt=sha(PLANS/reg/'registration.json'),when=[v.isoformat() for v in times],
        checksums={**pins,**fixes},code=sha(Path(__file__)),independent=sha(CODE/'recount63.py'))
def checkrows(refs,coords,assignment,expect=None):
    assert len(coords)==len(assignment)==len(refs)==551
    rows=[fn(item) for fn,item in zip(refs,coords,strict=True)]
    totals=tuple(recount63.total([v for v,k in zip(rows,assignment,strict=True) if k==f]) for f in range(5))
    combined=recount63.total(rows)
    assert recount63.total(totals)==combined
    assert combined[0]+combined[2]==combined[4]+combined[6]==combined[8]+combined[10]==213
    assert combined[4]+combined[5]==combined[8]+combined[9]==sum(map(len,coords))
    assert combined[24]+combined[20]+combined[21]<=combined[4]+combined[5]
    assert combined[12]+combined[14]==7498 and combined[13]+combined[15]==13338
    assert combined[16]+combined[18]==195 and combined[17]+combined[19]==356
    assert combined[20]+combined[22]==412 and combined[21]+combined[23]==5342
    if expect is not None:assert jbytes(totals)==jbytes(expect)
    return dict(total=combined,folds=totals,coords=digest(coords),passed_folds=sum(map(recount63.passes,totals)))
def audit(stage,receipt,splits,refs):
    d=RUN/stage
    info=checksources(stage,receipt)
    stable=read(d/'lock.json')
    grids=unpackgrid((d/'grid.g63').read_bytes())
    assert grid_sha(grids)==stable['grid_sha']
    coords=unpack(d/'coords.z')
    out=read(d/'results.json')['metrics']
    pin={};counts=0
    for s,f in splits.items():
        for t in ('C','T'):
            scope=s+'.'+t
            assignment=[(i-(t=='C'))%5 for i in f]
            assert set(coords[scope])==set(out[scope])==set(map(str,stable['frozen']+['nested']))
            for name in coords[scope]:
                a=stable['nested'][s] if name=='nested' else [int(name)]*5
                matrix=[grids[s][k,v].tolist() for k,v in enumerate(a)] if t=='C' else None
                summary=checkrows(refs,coords[scope][name],assignment,matrix)
                assert jbytes(summary)==jbytes(out[scope][name]),(scope,name)
                if t=='C' and name!='nested':assert list(summary['total'])==stable['C'][s][name]
                pin[scope+'.'+name]=dict(rows=551,sha=digest(summary))
                counts+=551
    marker=REVIEW/'counts'/(stage+'.json')
    lock(marker,dict(info,utc=now(),independently_verified=counts,checks=pin))
    print('recounted',stage,len(pin),counts,sha(marker)[:12],now(),flush=True)
def controls(splits,refs):
    out={}
    prev=read(RUN/'audit/reference.json')['metrics']
    frozen=read(RUN/'oldrun/D/P_results.json')['metrics']
    packed=unpack(RUN/'oldrun/D/P_coords.z')
    for s,f in splits.items():
        old=unpack(RUN/'audit'/(s+'_control.z'))
        for t in ('C','T'):
            scope=s+'.'+t
            assignment=[(i-(t=='C'))%5 for i in f]
            out[scope]={}
            for name,pts in {**old[scope],'D-P-25858':packed[scope]['25858']}.items():
                expected=(frozen[scope]['25858'] if name=='D-P-25858' else prev[scope][name])
                res=checkrows(refs,pts,assignment)
                assert jbytes(res)==jbytes(slim(expected)),(scope,name)
                out[scope][name]=res
    return lock(REVIEW/'controls.json',dict(utc=now(),independent=sha(CODE/'recount63.py'),source=sha(Path(__file__)),
          reference=sha(RUN/'audit/reference.json'),replica=sha(RUN/'oldrun/D/P_results.json'),metrics=out))
def run(stages):
    assert plan('completion')==PLAN_CLOSE
    g,v,t,splits,groups,receipt=source()
    refs=[recount63.evidence(r) for r in g]
    controls(splits,refs)
    for s in stages:audit(s,receipt,splits,refs)
if __name__=='__main__':run(sys.argv[1].split(',') if len(sys.argv)>1 else [s for s in bytime() if s!='AC'])
