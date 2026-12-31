"""Coordinator for isolated engineering probes. Does not measure elapsed times."""
from pathlib import Path
import sys,subprocess,json,hashlib
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import build46 as g
from build46 import b,exe,audit,task_limits,local_env
BUNDLES={'L46':('first','116c6540c3dfb1a55f9543920d2394a59612cb7fb366af43390216a38e76a5f3')}
def run(py,app,cmd,code=0,plain=False):
    args=[str(py),'-I','-B','-S','-X','utf8',*cmd]
    p=subprocess.run(args,cwd=app,capture_output=True,env=local_env(HERE/'scratch'),timeout=1800)
    if p.returncode!=code:
        raise RuntimeError((p.returncode,p.stderr.decode('utf8','replace')[-1700:]))
    return p.stdout.decode('utf8').strip() if plain else json.loads(p.stdout)
def cli(py,app):
    start=['-c',"import sys,runpy,os;sys.path.insert(0,os.getcwd());runpy.run_module('spanver',run_name='__main__')"]
    version=run(py,app,start+['--version'],plain=True)
    assert version=='spanver 0.4.1'
    base=['verify','--json','--answer-text']
    for answer,document,labels in [
        ('🚊 Отправление в 18 часов.\r\nЦена билета 240 рублей.','🚊 Отправление в 16 часов.\r\nЦена билета 200 рублей.',['number','number']),
        ('Завод не работает.','Завод работает.',['contradiction'])]:
        args=base+[answer,'--document-text',document]
        result=run(py,app,start+args)
        assert [x['type'] for x in result['spans']]==labels
    assert run(py,app,start+base+['  ','--document-text',document],code=2)['error']
    assert run(py,app,start+args+['--backend','model'],code=2)['error']
    return dict(version=version,missing_model_rejected=True,empty_rejected=True,public_examples=2,commands=5)
def main():
    usage=task_limits()
    g.check()
    tag,program,*modes=sys.argv[1:]
    assert tag.isalnum() and program.isalnum() and modes
    probe=HERE/(program+'.py')
    assert modes==['L46'] and program=='probe46b'
    parent=g.a.OLD
    oracle=json.loads(b.read(parent/'audit-main/summary.json'))['report']['L43']
    assert b.shafile(probe)=='a6626d787a9a14058b64503b57e401b057cf5fbb0b3c0a455778c9f24cf613d9'
    out=HERE/('audit-'+tag)
    assert not out.exists()
    b.write(out/'start.json',b.receipt(dict(program=b.shafile(Path(__file__)),probe=b.shafile(probe),
               plans=[b.shafile(HERE/'plan.md'),b.shafile(g.a.OLD/'plan.md')],variants=modes)))
    reports={}
    for mode in modes:
        folder,pin=BUNDLES[mode]
        info=json.loads(b.read(HERE/folder/mode/'selected.json'))
        area=HERE/info['path']
        assert info['sha256']==pin and info['shell']['files_ok']==86
        assert info['receipt']==b.shafile(area/'receipt.json')
        meta=exe.validate(area,pin)
        data,index=audit.files_from(b.read(area/b.PACKED))
        assert len(data)==86 and meta['zip_pass'] and meta['identical_rebuild']
        previous_path,meta0=g.a.origin(mode)
        old=g.audit.files_from(b.read(previous_path/b.PACKED))[0]
        plain=g.a.sources(old[g.CODE],old[g.BRIDGE],meta0,meta,info['placement'])
        assert all(data[k]==raw for k,raw in plain.items())
        g.a.restore(old[g.MODEL],data[g.MODEL])
        expected_change={g.MODEL,g.CODE,g.BRIDGE,g.SUMS,'README.txt',*audit.CACHES}
        assert {k for k in old if old[k]!=data[k]}==expected_change==set(meta['l46']['changed'])
        assert g.caches(data[g.CODE])=={k:data[k] for k in audit.CACHES}
        group={}
        for version,py in b.CPYTHONS.items():
            for kind in ('standard','portable'):
                label='cp'+version.replace('.','')+'-'+kind
                app=area.parent/kind/'app'
                files={k:v for k,v in data.items() if kind=='standard' or k not in audit.CACHES|{g.SUMS}}
                assert {p.relative_to(app).as_posix() for p in app.rglob('*') if p.is_file()}==set(files)
                assert all(b.read(app/k)==v for k,v in files.items())
                value=run(py,app,[str(probe)])
                assert value['mode']==mode and value['python']==version and value['kind']==kind
                assert value['extended']['total']==345 and value['extended']['added']==198
                value['cli']=cli(py,app)
                previous=oracle['reports'][label]
                assert b.receipt(value)==b.receipt(dict(previous,mode=mode,reference=mode)),(mode,label,'changed synthetic output')
                group[label]=value
                b.write(out/mode/(label+'.json'),b.receipt(value))
                print(mode,label,value['sha'][:18],value['checks'],flush=True)
        assert len({v['common_sha'] for v in group.values()})==1
        assert len({v['sha'] for v in group.values()})==1
        levels={}
        for version in b.CPYTHONS:
            rows=[v for v in group.values() if v['python']==version]
            assert len(rows)==2 and len({v['full_sha'] for v in rows})==1
            assert rows[0]['internal']==rows[1]['internal']
            levels[version]=rows[0]['internal']
        first,second=levels.values()
        diffs=[]
        for j,(l,r) in enumerate(zip(first,second,strict=True)):
            assert l[0]==r[0]
            for k,(a0,b0) in enumerate(zip(l[1:],r[1:],strict=True)):
                if repr(a0)!=repr(b0):
                    diffs.append(dict(j=j,key=l[0],index=k,cp310=a0,cp312=b0,bin310=a0.hex(),bin312=b0.hex()))
        assert bool(diffs)==(len({v['full_sha'] for v in group.values()})!=1)
        delta=dict(intermediate_equal=not diffs,public_equal=True,common_equal=True,cache_equal=True,exact_by_abi=True,differences=diffs)
        print('Numerical diagnostics',mode,delta,flush=True)
        assert len({v['cases'] for v in group.values()})==1
        assert all(v['checks']==next(iter(group.values()))['checks'] for v in group.values())
        assert b.receipt(delta)==b.receipt(oracle['numerical'])
        reports[mode]=dict(archive=pin,receipt=info['receipt'],reports=group,fingerprints=True,numerical=delta)
    b.write(out/'summary.json',b.receipt(dict(start=b.shafile(out/'start.json'),report=reports,job=usage(),
            full_training=False,release=False,official=False,speed=False,exe_launch=False)))
    print('Evidence',b.shafile(out/'summary.json'))
if __name__=='__main__':
    try:main()
    except Exception:
        import traceback
        b.write(HERE/('audit-'+sys.argv[1]+'-failure.txt'),traceback.format_exc().encode('utf8'))
        raise
