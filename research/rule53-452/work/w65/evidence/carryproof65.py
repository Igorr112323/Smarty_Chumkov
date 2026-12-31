"""Reconcile the already recorded local installation trial and verify retained copies."""
from evidence65 import *
R=U/'carry'
RUN=R/'finalb'
KIT=O/'local'
OUTPUT=O/'engineering'
RELEASE='95b6080961caad666d487240e011f6dfdc00403e4f90e986f130b6f9482f64bd'
SIG='d675f93961f98bb9a244ca4a581084f8ed1c6e158b8dc4dc0638c26cf61b1274'
LOCAL='f26856a8f8e87a1ba68fcb776f951b6cd610abca7525e05035a7d924ed868ab1'
OLD={"start.json":"250807bf147bccadc15c51444bb1a65476284bdb3134ac9e663214a7feca0bd4","до.json":"0baefcc329511bfda411c2cc4148ea7a95749041baa84b8882a320c0937b1937","обновление.json":"d8e94aef84d4d479605c155fa24420a9e8567a5417881ec5aa2a517944dc6552"}
def list_copy(d):
    return {p.name:[p.stat().st_size,sha(p)] for p in d.iterdir()if p.is_file()}
def main():
    validate()
    x=read(U/'qualification/release.json',RELEASE)
    report=read(RUN/'complete.json',SIG)
    assert report['release']==RELEASE and report['portable_ok'] and report['optional_checked'] and report['rollback']
    for n,h in OLD.items():check(R/'final'/n,h)
    for n,h in report['files'].items():check(RUN/n,h)
    for n,h in report['logs'].items():check(RUN/(n+'.json'),h)
    assert not(R/'final/complete.json').exists()
    cfg=read(R/'registration-b.json',report['registration'])['identity']
    check(R/'carry65b.py',cfg['script'])
    for p,h in cfg['inputs'].items():check(F/p,h)
    start=read(RUN/'start.json',report['start'])
    assert start['free']>=1500000000
    names=read(KIT/'members.json',x['members'])
    proof=read(O/'local-files.json',LOCAL)
    assert proof['verification']=='b996f6ee1dfe9462275c5a989d974cdb8a2f37b432f52f7dbbf16794333c2605' and proof['frozen']==RELEASE
    for n,h in proof['files'].items():check(KIT/n,h)
    for p in (RUN/'до',RUN/'возврат',RUN/'обновление'):
        assert list_copy(p)==read(RUN/(p.name+'.json'))['files']
    assert list_copy(RUN/'до')==list_copy(RUN/'резерв')==list_copy(RUN/'возврат')
    m=report['compact'];d=RUN/'Проверка Python'
    assert list_copy(RUN/'обновление')==m['sha_files']
    assert m==read(RUN/'compact.json') and m['members']==len(names)==136 and m['negative']==6 and m['rejected']
    assert {z.relative_to(d).as_posix()for z in d.rglob('*')if z.is_file()}==set(names)
    expanded=sum(check(d/n,h).stat().st_size for n,h in names.items())
    for n,(size,pin) in m['sha_files'].items():
        assert check(RUN/'Тест носителя'/n,pin).stat().st_size==check(KIT/n,pin).stat().st_size==size
    assert m['bytes']==dict(zip=x['zip_bytes'],exe=x['deployed']['bytes'],expanded=expanded)
    assert sum(m['bytes'].values())==m['total'] and m['compact_ok'] and m['zip_ok'] and m['exe_ok']
    c=read(RUN/'cli.json')
    assert c==report['phases']['cli'] and c['identical'] and set(c['calls'])=={'py310','py312','exe'}
    assert len({v['output']for v in c['calls'].values()})==1
    for k,v in c['calls'].items():
        assert read(RUN/(k+'-job.json'))==v['record']and v['record']['returncode']==v['record']['stderr_bytes']==0
    op=read(RUN/'optional.json')
    ext=read(RUN/'extension.json')
    assert op==report['phases']['optional'] and op['backend']=='ensemble' and op['inputs']==2
    assert ext['external']==op['inventory'] and ext['weights']==op['weights']
    assert op['worker']['returncode']==0 and op['pass_size']
    sizes=read(V/'optional/files.json')
    for key in ('model','runtime'):
        assert sum(r[0]for r in sizes[key].values())==op['inventory'][key]
    assert op['combined']==m['total']+sum(op['inventory'].values())==ext['combined']
    limits=[('ZIP',m['bytes']['zip'],600000),('EXE',m['bytes']['exe'],9000000),('portable plus expanded',m['total'],100000000),
            ('with optional encoder',op['combined'],1500000000)]
    rows=[dict(part=k,bytes=b,limit=bound,margin=bound-b,passed=b<=bound) for k,b,bound in limits]
    assert all(v['passed']for v in rows)
    t=save(OUTPUT/'storage.csv',table(rows))
    body=dict(program=sha(Path(__file__)),source=SIG,local=LOCAL,inputs=RELEASE,table=t,members=m['members'],
              controller=cfg['script'],extension=op,offline_inventory_at_measurement=True,external_files_reopened=False)
    print('Installation',save(OUTPUT/'storage.json',encoded(body)+b'\n'),m['total'],op['combined'])
if __name__=='__main__':main()
