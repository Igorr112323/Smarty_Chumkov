"""Coordinator for isolated engineering probes. Does not measure elapsed times."""
from pathlib import Path
import sys,subprocess,json,hashlib
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import build38 as g
from build38 import b,exe,audit,task_limits,local_env
BUNDLES={'L38':('first','d27fe4c092db51601f48ddc1f2de644d196ebb043ffaf40d0740721f796bde6c')}
def run(py,app,cmd,code=0,plain=False):
    args=[str(py),'-I','-B','-S','-X','utf8',*cmd]
    p=subprocess.run(args,cwd=app,capture_output=True,env=local_env(HERE/'scratch'),timeout=540)
    if p.returncode!=code:
        raise RuntimeError((p.returncode,p.stderr.decode('utf8','replace')[-1700:]))
    return p.stdout.decode('utf8').strip() if plain else json.loads(p.stdout)
def cli(py,app):
    start=['-c',"import sys,runpy,os;sys.path.insert(0,os.getcwd());runpy.run_module('spanver',run_name='__main__')"]
    version=run(py,app,start+['--version'],plain=True)
    assert version=='spanver 0.4.1'
    base=['verify','--json','--answer-text']
    good=0
    for answer,document,labels in [
        ('🚊 Отправление в 18 часов.\r\nЦена билета 240 рублей.','🚊 Отправление в 16 часов.\r\nЦена билета 200 рублей.',['number','number']),
        ('Завод не работает.','Завод работает.',['contradiction'])]:
        args=base+[answer,'--document-text',document]
        result=run(py,app,start+args)
        good+=int([x['type'] for x in result['spans']]==labels)
    assert run(py,app,start+base+['  ','--document-text',document],code=2)['error']
    assert run(py,app,start+args+['--backend','model'],code=2)['error']
    return dict(version=version,missing_model_rejected=True,empty_rejected=True,public_examples=good,public_failed=2-good,public_pass=good==2,commands=5)
def main():
    usage=task_limits()
    g.check()
    tag,program,*modes=sys.argv[1:]
    assert tag.isalnum() and program.isalnum() and modes
    probe=HERE/(program+'.py')
    out=HERE/('audit-'+tag)
    assert not out.exists()
    b.write(out/'start.json',b.receipt(dict(program=b.shafile(Path(__file__)),probe=b.shafile(probe),
               plans=[b.shafile(HERE/p) for p in ('plan.md','resume.md','diagnostic.md')],variants=modes)))
    reports={}
    qualified=True
    for mode in modes:
        folder,pin=BUNDLES[mode]
        info=json.loads(b.read(HERE/folder/mode/'selected.json'))
        area=HERE/info['path']
        assert info['sha256']==pin and info['shell']['files_ok']==86
        assert info['receipt']==b.shafile(area/'receipt.json')
        meta=exe.validate(area,pin)
        data,index=audit.files_from(b.read(area/b.PACKED))
        assert len(data)==86 and meta['zip_pass'] and meta['identical_rebuild']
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
                value['cli']=cli(py,app)
                qualified=qualified and value['public_pass'] and value['cli']['public_pass']
                group[label]=value
                b.write(out/mode/(label+'.json'),b.receipt(value))
                print(mode,label,value['sha'][:18],value['checks'],flush=True)
        assert len({v['sha'] for v in group.values()})==1
        assert len({v['cases'] for v in group.values()})==1
        assert all(v['checks']==next(iter(group.values()))['checks'] for v in group.values())
        reports[mode]=dict(archive=pin,receipt=info['receipt'],reports=group,fingerprints=True)
    b.write(out/'summary.json',b.receipt(dict(start=b.shafile(out/'start.json'),report=reports,job=usage(),
            public_pass=qualified,diagnostic=True,full_training=False,release=False,official=False,speed=False,exe_launch=False)))
    print('Evidence',b.shafile(out/'summary.json'),'functional pass',qualified,flush=True)
    if not qualified:raise SystemExit(3)
if __name__=='__main__':
    try:main()
    except Exception:
        import traceback
        b.write(HERE/('audit-'+sys.argv[1]+'-failure.txt'),traceback.format_exc().encode('utf8'))
        raise
