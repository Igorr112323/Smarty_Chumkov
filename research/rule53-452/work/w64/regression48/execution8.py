"""Source-only future execution, locked to the original worker and guard. No action on import."""
from pathlib import Path
import collections,sys,os,subprocess
from run7 import safe,put,tree,child_env,h,encode,now,read,HERE
REVIEW=Path(__file__).resolve().parent
def execute(area,manifest,identity,launch):
    root=area/'tree'
    safe(area).mkdir()
    put(area/'identity.json',encode(identity))
    for name,b in launch.items():put(root/name,b)
    for name,sha in manifest['inputs'].items():
        if name!='tests/test_api.py':
            assert put(root/name,(HERE/'pinned'/name).read_bytes())==sha
    put(area/'nodes.json',encode(manifest['nodes']))
    assert put(area/'worker.py',(HERE/'worker2.py').read_bytes())==manifest['controls']['worker2.py']
    before=tree(root)
    assert not any(k.endswith('.pyc') for k in before)
    env=child_env(area)
    args=[sys.executable,'-s','-B','-X','utf8',str(area/'worker.py')]
    put(area/'start.json',encode(dict(utc=now(),nodes=h(area/'nodes.json'),identity=h(area/'identity.json'),tree=before,
                                    python=h(Path(sys.executable)),args=args,env=env)))
    result=subprocess.run(args,cwd=root,env=env,capture_output=True,timeout=200,creationflags=subprocess.CREATE_NO_WINDOW)
    put(area/'stdout.txt',result.stdout)
    put(area/'stderr.txt',result.stderr)
    put(area/'exit.json',encode({'utc':now(),'returncode':result.returncode}))
    if not (area/'pytest.json').exists():
        print('Worker produced no completion record',result.returncode)
        print(result.stderr.decode('utf-8','replace')[-1800:])
        print(result.stdout.decode('utf-8','replace')[-850:])
        return 3
    return verify(area,manifest,True)
def verify(area,manifest,new=False):
    assert safe(area).is_dir()
    run=read(area/'start.json')
    identity=read(area/'identity.json')
    raw=read(area/'pytest.json')
    assert run['identity']==h(area/'identity.json') and run['nodes']==h(area/'nodes.json')
    assert identity['manifest']==h(REVIEW/'manifest8.json') and raw['guard_active']
    assert raw['collected']==manifest['nodes']==read(area/'nodes.json')
    assert set(raw['reports'])==set(manifest['nodes'])
    assert not raw['collection_errors'] and not raw['additional_audit_signals'],raw['additional_audit_signals']
    assert raw['exitcode']==read(area/'exit.json')['returncode']
    assert not any((area/'tree/spanver').rglob('*.pyc'))
    for n,h0 in run['tree'].items():assert h(area/'tree'/n)==h0
    assert tree(area/'tree/spanver')=={n[len('spanver/'):]:d for n,d in run['tree'].items() if n.startswith('spanver/')}
    for d in raw['origins'].values():assert d['sha256']==identity['members'][d['path']]
    assert 'spanver.product' in raw['origins'] and 'spanver.evaluate' in raw['origins']
    statuses={}
    for n,r in raw['reports'].items():
        if all(r.get(k,{}).get('outcome')=='passed' for k in ('setup','call','teardown')):
            status='passed'
        elif any(x['outcome']=='skipped' for x in r.values()):status='skipped'
        elif any('unit_data_guard.py' in x.get('message','') for x in r.values()):status='guard_error'
        elif r.get('call',{}).get('outcome')=='failed':status='failed'
        else:status='error'
        statuses[n]=status
    sums=dict(collections.Counter(statuses.values()))
    groups={k:dict(collections.Counter(v for n,v in statuses.items() if n.split('::')[0]==k)) for k in sorted(set(n.split('::')[0] for n in statuses))}
    hashes={name:h(area/name) for name in ['start.json','identity.json','nodes.json','worker.py','exit.json','stdout.txt','stderr.txt','pytest.json']}
    summary=dict(technical=identity['technical'],model=identity['model'],manifest=identity['manifest'],zip=identity['zip'],nodes=len(statuses),
                 files=hashes,groups=groups,node_status=statuses,totals=sums,pytest_exit=raw['exitcode'],static_page_passed_of_10=identity['static_assertions']['passed'],
                 imports=len(raw['origins']),readme='Static page checks and pytest results are separate. No contract metrics evaluated.')
    if new:put(area/'summary.json',encode(summary))
    assert read(area/'summary.json')==summary
    print(area.name,h(area/'summary.json'),sums,summary['static_page_passed_of_10'],'of 10 static',summary['imports'],'modules')
    print({n:x for n,x in statuses.items() if x!='passed'})
    if new and (sums.get('passed')!=len(statuses) or raw['exitcode'] or summary['static_page_passed_of_10']!=10):return 2
    return 0
