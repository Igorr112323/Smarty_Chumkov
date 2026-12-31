"""Verify all prior registrations and inventories without importing any candidate."""
import sys,pathlib,collections
P0=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(P0))
from prepare import P,h,read,new,now
assert P0==P and sys.argv[1:] in (['record'],['verify'])
paths={'R1':'.','R1C':'challenge','R2':'r2','R3':'r3','R4':'r4','R5':'r5'}
def sums():
    out={}
    for key,rel in paths.items():
        q=P/rel
        p=read(q/'pin.json')
        s=read(q/'summary.json')
        reg=read(q/'registration.json')
        m=read(q/'cases.json')
        assert h(q/'plan.md')==reg['plan']==m['plan']
        assert h(q/'registration.json')==m['registration']
        assert h(q/'examples.py')==m['generator']
        assert h(q/'synthetic.json')==m['synthetic_sha']
        assert h(q/'pin.json')==s['pin']
        assert reg['control']==h(P.parent/'semantics'/'sem64.py')
        if key in ('R1','R1C'):
            assert h(q/'relation64.py')==p['files']['code']['relation64.py']
        else:assert h(q/'relation64.py')==p['code']
        for name,digest in s['source'].items():
            assert name in ('measurement-3.10.11.json','measurement-3.12.14.json') and h(q/name)==digest
        results={}
        for v in ('3.10.11','3.12.14'):
            log=read(q/('measurement-'+v+'.json'))
            assert log['pin']==s['pin']
            groups=log.get('series')
            results[v]={}
            if key in ('R1','R1C'):groups={key:log}
            for name,record in groups.items():
                results[v][name]={}
                for policy,z in record['scores'].items():
                    y=z['overall']
                    assert sum(y[k] for k in ('TP','FP','FN','TN'))==y['N']
                    assert y['n_add']==y['TP']+y['FN']
                    assert len(record['predictions'][policy])==y['N']
                    results[v][name][policy]={k:y[k] for k in ('N','TP','FP','FN','TN','n_clear','exact_clear',
                        'false_clear','exact_add','iou_half','coverage_half','exact_all','F1','FPR')}
        assert results['3.10.11']==results['3.12.14']
        out[key]=dict(path=rel,plan=m['plan'],registration=m['registration'],code=h(q/'relation64.py'),
                        summary=h(q/'summary.json'),measurements=s['source'],pin=s['pin'],
                        own_new_cases=m['total'],criteria=s['passed'],recommended=s.get('recommended'),
                        measurements_by_series=results['3.10.11'])
    return out
def inventory():
    idx={}
    folders=set(paths.values())
    allowed={'plan.md','pin.json','registration.json','synthetic.json','cases.json','measurement-3.10.11.json',
             'measurement-3.12.14.json','examples.py','relation64.py','run.py','runner.py','prepare.py','seal.py',
             'summary.json','HANDOFF.md','verify.py','index.py'}
    for folder in sorted(folders):
        d=P/folder
        for q in sorted(d.iterdir()):
            if q.is_dir() or q.name not in allowed:continue
            assert q.resolve().parent==d
            idx[q.relative_to(P).as_posix()]={'sha256':h(q),'bytes':q.stat().st_size}
    return idx
def check():
    s=sums()
    i=inventory()
    dst=P/'INDEX.json'
    if sys.argv[1]=='record':
        new(dst,dict(utc=now(),scope='authored synthetic only; no contractual evaluation',
            warning='Root relation64.py is archived R1. Use the explicit paths and HANDOFF.md.',
            r4_earlier_engineering_candidate='r4/relation64.py',r5_research_only='r5/relation64.py',
            cases=sum(v['own_new_cases'] for v in s.values()),studies=s,files=i))
    saved=read(dst)
    assert saved['studies']==s and saved['files']==i
    print('index',h(dst),'files',len(i),'bytes',sum(z['bytes'] for z in i.values()),'unique_pairs',saved['cases'])
    for k,z in s.items():print(k,z['own_new_cases'],z['code'],z['recommended'])
if __name__=='__main__':check()
