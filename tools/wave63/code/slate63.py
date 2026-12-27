"""The immutable public release list, locked only after all transfer checks."""
from review63 import *
import seal63,delivery63,compat63
import singlefixed63 as single63
import collections
SLATE=RUN/'slate.json'
START=RUN/'validation'/'start.json'
NAMES=('common63','continuity63','technical63','review63','seal63','order63','auditgrid63','recount63',
       'historical63','nested63','compat63','uniprobe63','singlefixed63','single63','valworker63','slate63','validation63','freeze63','ablate63')
def sources():
    return {k:sha(CODE/(k+'.py')) for k in NAMES}
def parents():
    assert plan('completion')==PLAN_CLOSE and plan('measurement')==single63.MEASUREMENT
    from continuity63 import isolation
    info=isolation()
    assert sha(single63.REFERENCE)==single63.BACKUP
    assert compat63.prove()['plan']==plan('unicode')
    assert single63.exercise()['calls']==[2,10,0]
    inputs=['nested_lock.json','nested.json','controls.json','open150_previous.json']
    assert read(REVIEW/'nested.json')['lock']==sha(REVIEW/'nested_lock.json')
    assert read(REVIEW/'open150_previous.json')['coordinates']==single63.BACKUP
    assert read(REVIEW/'open150_previous.json')['components']==info['val_components']
    assert read(REVIEW/'nested_lock.json')['order']==bytime()
    enrolled={p.parent.relative_to(PLANS).as_posix():sha(p) for p in sorted(PLANS.glob('*/registration.json'))}
    for k in enrolled:plan(k)
    return dict(global_plan=plan(''),selection=plan('selection'),registrations=enrolled,
        plan_stage_order=bytime(),archive=delivery63.BASE,schemes=info['schemes'],
        registry=digest(info['receipt']),verification={k:sha(REVIEW/k) for k in inputs},
        procedures=sources(),technical=sha(single63.TEST/'exercise.json'))
def ensure():
    assert not START.is_file() or SLATE.is_file()
    if SLATE.is_file():
        obj=read(SLATE)
        assert obj['procedures']==sources()
        assert obj['plan_stage_order']==bytime()
        assert obj['global_plan']==plan('') and obj['selection']==plan('selection')
        assert obj['registrations']['measurement']==sha(PLANS/'measurement/registration.json')
        for s,h in obj['receipts'].items():assert sha(REVIEW/'packages'/(s+'.json'))==h
        for s,v in obj['errata'].items():
            assert sha(compat63.PLAN_FOLDER/'proofs'/(s+'.json'))==v['pin']
            assert sha(compat63.index(s))==v['archive']
        assert digest(obj['candidates'])==obj['roster']
        return obj
    raise FileNotFoundError('full slate is not locked')
def build():
    if SLATE.exists():return ensure()
    from continuity63 import isolation
    receipt=isolation()
    parts=parents()
    assert not START.exists() and not (RUN/'validation/complete.json').exists()
    items=[];stages={};errata={};total=collections.Counter()
    assert not (RUN/'S/ablation/validation.json').is_file()
    for stage in parts['plan_stage_order']:
        former,proof=seal63.certify(stage,receipt)
        accepted,erratum=compat63.closure(stage,former)
        if erratum:
            errata[stage]=erratum
            for k in ('repeated_calls','repeated_comparisons'):total[k]+=erratum[k]
            total['unicode_packages']+=len(accepted)
            total['unicode_tech_extra']+=len(accepted)*2
            total['unicode_tech_repeat']+=len(accepted)*24
        stages[stage]=sha(REVIEW/'packages'/(stage+'.json'))
        total.update({k:proof[k] for k in ('differences','rows','actual_calls')})
        total['packages']+=len(accepted)
        total['options']+=read(RUN/stage/'lock.json')['size']
        for it in accepted:
            test=proof['checks'][it['name']]
            assert test['tokens5'] and test['equal']['coord']
            total['tests']+=test['tests']
            total['tokens']+=test['tokens']
            total['under_limit']+=it['zip_ok']
            items.append(it)
    assert len(set(i['name'] for i in items))==len(items)
    assert all(i['version']==delivery63.VERSION and i['baseline']==delivery63.BASE for i in items)
    assert len({i['web'] for i in items})==len({i['share_calibration'] for i in items})==1
    assert len(stages)==39 and total['differences']==0
    assert total['options']==555153
    data=lock(SLATE,dict(parts,protocol_version='1.0.0',utc=now(),receipts=stages,roster=digest(items),
                  errata=errata,initial=sha(compat63.PLAN_FOLDER/'initial.json'),candidates=items,totals=dict(total),worker_version='3.10.11',public_count=150))
    return data
if __name__=='__main__':
    info=build()
    print(sha(SLATE),info['totals'],info['utc'])

