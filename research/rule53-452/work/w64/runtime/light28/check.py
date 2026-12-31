"""Local synthetic and Windows checks, no timing or real data."""
import json,sys,subprocess
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import pack,packm
from pack import b,l,HOME,audit,exe
VARIANTS=[('P6',pack.P6,pack.AREA,'technical-25-p6'),('M6',packm.SOURCE,packm.AREA,'technical-26-m6')]
def launch(py,app,argv,code=0,plain=False):
    cmd=[str(py),'-B','-I','-S','-X','utf8',*argv]
    result=subprocess.run(cmd,cwd=app,env=l.local_env(HERE/'scratch'),capture_output=True,timeout=360)
    if result.returncode!=code:raise ValueError((result.returncode,result.stderr.decode('utf8','replace')[:1000]))
    return result.stdout.decode('utf8').strip() if plain else json.loads(result.stdout)
def cli(py,app,expected):
    bootstrap="import sys,runpy,os;sys.path.insert(0,os.getcwd());runpy.run_module('spanver',run_name='__main__')"
    cmd=['-c',bootstrap]
    a,d='На складе 🚚 отгрузили 153 рулона.','На складе 🚚 отгрузили 135 рулонов.'
    result=launch(py,app,cmd+['verify','--answer-text',a,'--document-text',d,'--json'])
    result['meta'].pop('elapsed_ms')
    assert b.sha(json.dumps(result,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode('utf8'))==expected
    version=launch(py,app,cmd+['--version'],plain=True)
    assert version=='spanver 0.4.1'
    assert launch(py,app,cmd+['verify','--answer-text','  ','--document-text',d,'--json'],code=2)['error']
    assert launch(py,app,cmd+['verify','--backend','model','--answer-text',a,'--document-text',d,'--json'],code=2)['error']
    return dict(cases=4,version=version,answer=expected,empty_rejected=True,missing_model_rejected=True)
def check(mode,source,area,ref,out):
    previous=HOME/ref
    root=area.parents[2]
    build=json.loads(b.read(root/'build.json'))
    expected=build['sha256']
    assert b.shafile(area/b.PACKED)==expected and b.shafile(area/'receipt.json')==build['receipt']
    meta=exe.validate(area,expected)
    old,_=audit.files_from(b.read(source/b.PACKED))
    new,_=audit.files_from(b.read(area/b.PACKED))
    assert old==new and len(old)==86 and meta['identical_rebuild']
    shell=audit.windows(area,expected,out,mode)
    assert shell['files_ok']==86 and shell['success']
    reports={}
    for version,py in b.CPYTHONS.items():
        for kind in ('standard','portable'):
            app=area.parent/kind/'app'
            files={k:v for k,v in new.items() if kind=='standard' or (not k.endswith('.pyc') and k!='SHA256SUMS.txt')}
            assert {p.relative_to(app).as_posix() for p in app.rglob('*') if p.is_file()}==set(files)
            assert all(b.read(app/k)==v for k,v in files.items())
            tag='cp'+version.replace('.','')+'-'+mode+'-'+kind
            report={}
            for name,script,args in [('compare','probe64.py',['compare']),('added','proof64.py',[])]:
                refpath=previous/(tag+'-'+name+'.json')
                orig=json.loads(b.read(refpath))['report']
                now=launch(py,app,[str(HOME/(mode.lower()+script)),*args])
                if orig!=now:
                    print('differences',tag,name,[k for k in set(orig)|set(now) if orig.get(k)!=now.get(k)])
                    raise ValueError('Unexpected parity result')
                report[name]=now
                report[name+'_anchor']=b.shafile(refpath)
            assert report['compare']['compiled']==(kind=='standard') and report['added']['calls']==108
            report['cli']=cli(py,app,report['compare']['cli_hash'])
            reports[tag]=report
            b.write(out/(tag+'.json'),b.receipt(report))
            print(tag,report['compare']['aggregate'][:16],report['compare']['ground_signals'],report['added']['calls'],report['cli']['cases'],flush=True)
    assert b.shafile(area/b.PACKED)==expected
    return dict(build=build,shell=shell,comparison_reports=len(reports),cli=sum(x['cli']['cases'] for x in reports.values()),
                report={k:b.shafile(out/(k+'.json')) for k in reports},changed=[],smoke_only=True)
def main():
    usage=l.task_limits()
    b.check()
    assert len(sys.argv)==2 and sys.argv[1].isalnum()
    out=HERE/('review-'+sys.argv[1])
    assert not out.exists()
    q={variant[0]:check(*variant,out) for variant in VARIANTS}
    final=dict(variants=q,job=usage(),program=b.shafile(Path(__file__)),real_timing=False,exe_run=False,
          units_executed=False,inputs={p.name:b.shafile(p) for p in HERE.iterdir() if p.is_file()})
    b.write(out/'complete.json',b.receipt(final))
    print('summary',b.shafile(out/'complete.json'))
if __name__=='__main__':main()
