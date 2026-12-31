"""Verify preserved original test verdicts and compare only matching node IDs."""
from evidence65 import *
R=U/'regression'
T=O/'engineering'
PINS={'windows':'6373d1fa2c6ad4e6fc965ee8fa75fb5329033e54e4a8427da0e07839da292f73','posix':'1a2242f0913eee8023b9f32b42f73c3c80b97faeba88ee60a6d4ae8263f31621','cli':'e656a75e0088158b5d319529b93512bf693637ec68341c3362299deddc5e4533'}
RELEASE='95b6080961caad666d487240e011f6dfdc00403e4f90e986f130b6f9482f64bd'
def main():
    validate()
    cfg=read(U/'qualification/release.json',RELEASE)
    logs={}
    for key,link in PINS.items():
        p=R/(key+'-release01')
        root=read(p/'complete.json',link)
        assert root['kind']==key and root['mode']=='frozen' and root['synthetic_only']
        ident=read(p/'identity.json',root['identity'])
        assert ident['method']==cfg['method']and ident['token']==RELEASE and ident['zip']==cfg['zip_sha256']
        check(R/'r65.py',ident['program'])
        assert ident['receipt']==cfg['receipt_sha256']and ident['member_sha']==cfg['members']
        logs[key]=root['checks']
    x=logs['windows'];y=logs['posix'];z=logs['cli']
    d=R/'windows-release01'
    a=read(d/'pytest.json',x['events'])
    check(d/'exit.json',x['exit']);check(d/'start.json',x['start'])
    g=read(d/'page.json',x['page'])
    assert x['static_total']==x['static_passed']==g['passed']==len(g['checks'])==10
    assert a['guard_active'] and not a['collection_errors']and not a['allowed_python_children']
    b=y['records']['RESULT']['payload']
    assert b['contents_unchanged'] and b['guard']and b['child_guard']and b['exit']==0
    assert set(a['collected'])==set(b['collected'])==set(a['reports'])==set(x['results'])==set(b['events'])
    assert a['pytest']==b['pytest']=='9.2.0' and len(a['collected'])==len(b['collected'])==70
    results=[]
    for case in a['collected']:
        parts=a['reports'][case]
        assert set(parts)=={'call','setup','teardown'}
        assert parts['setup']['outcome']==parts['teardown']['outcome']=='passed'
        assert [item[:2]for item in b['events'][case]]==[[key,'passed']for key in ('setup','call','teardown')]
        hit=parts['call']['outcome']=='passed'
        if not hit:
            msg=parts['call']['message']
            assert all(v in msg for v in ('unit_data_guard.py','fsdecode(executable)','NoneType'))
            assert case.startswith('tests/test_cli.py::')
        assert x['results'][case]==('passed'if hit else'guard_error')
        results.append(dict(node=case,Windows=x['results'][case],POSIX='passed',windows_cli_process_started=False if not hit else '',
            windows_observation=''if hit else 'TypeError in unit_data_guard.py, fsdecode(executable), NoneType'))
    counts=dict(collections.Counter(x['results'].values()))
    assert counts==x['counts'] and counts['passed']==x['successes']==66
    assert len(results)==y['tests']==x['tests']==b['passes']==y['successes']==70 and y['passed']and not x['passed']
    assert z['tests']==z['successes']==len(z['results'])==4
    assert [i['rc']for i in z['results']]==[0,0,2,2]
    assert all(i['pass_all']and all(i['criteria'].values())for i in z['results'])
    f=save(T/'pytest.csv',table(results))
    proof=dict(script=sha(Path(__file__)),inputs=PINS,windows=counts,posix=y['successes'],passed_both=False,
             additional_cli=z['successes'],static=g['passed'],nodes=f,zip=cfg['zip_sha256'])
    print('Regression',save(T/'regression.json',encoded(proof)+b'\n'),counts,y['successes'],z['successes'])
if __name__=='__main__':main()
