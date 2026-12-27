"""Orchestrate the additional token-level control without data or network."""
from pathlib import Path
import sys,os,subprocess,json,re
C=Path(__file__).resolve().parent
sys.path.insert(0,str(C))
from jammy63 import WORK,BASE,read,sha,check,save,now,execute,check_env,addrun
def checkall():
    p=WORK/'publication/token-math'
    d=read(p/'registration.json')
    assert d['plan']==sha(p/'plan.md')=='f3e31ec13fc16f010bc79532dbf80de412a60db5af4efc01d51a7331c08fdca8'
    for name,h in d['scripts'].items():assert sha(C/name)==h
    env=check_env('lab01')
    assert d['env']==sha(env/'environment.json') and d['previous']==sha(env/'posix01/review.json')
    binary=WORK.parent/'minors63-01/3.11.9/tools/python.exe'
    assert sha(binary)==d['win311']
    arc=Path(os.environ['KIT63'])/'runtime/spanver-0.4.0.zip'
    assert sha(arc)==d['zip']=='6feed4cf7f5adcb7fa6acf872a08b3318408467948f488ca8f292e59e7da71aa'
    return p,env,binary,arc
def start():
    p,env,py,arc=checkall()
    out=env/'tokenwin01'
    out.mkdir()
    marker=dict(utc=now(),registration=sha(p/'registration.json'),program=sha(Path(__file__)))
    save(out/'begin.json',marker)
    proc=subprocess.run([str(py),'-I','-B','-S','-X','utf8',str(C/'vectortrial63.py'),'base',str(arc),
              str(out/'product'),str(out/'reference.json')],capture_output=True,timeout=360,cwd=out,
              creationflags=subprocess.CREATE_NO_WINDOW)
    if proc.returncode:
        print(proc.stderr.decode('utf8','replace')[-600:])
        raise SystemExit(proc.returncode)
    data=json.loads(proc.stdout)
    assert sha(out/'reference.json')==data['reference']
    save(out/'summary.json',dict(utc=now(),begin=sha(out/'begin.json'),observation=data))
    print('Windows',data['pairs'],data['tokens'],sha(out/'summary.json'),now(),flush=True)
def other():
    p,env,py,arc=checkall()
    out=env/'tokenlinux01'
    out.mkdir()
    prev=env/'tokenwin01'
    ref=read(prev/'summary.json')
    assert ref['begin']==sha(prev/'begin.json') and sha(prev/'reference.json')==ref['observation']['reference']
    files={'entry.py':(C/'vectorguest63.py').read_bytes(),'vectortrial63.py':(C/'vectortrial63.py').read_bytes(),
           'runtime.zip':arc.read_bytes(),'reference.json':(prev/'reference.json').read_bytes()}
    info=dict(utc=now(),registration=sha(p/'registration.json'),program=sha(Path(__file__)),base=sha(prev/'summary.json'),
         files={n:check(content) for n,content in files.items()})
    save(out/'manifest.json',info)
    files['manifest.json']=(out/'manifest.json').read_bytes()
    addrun(out,{'experiment/'+n:v for n,v in files.items()})
    result=execute(env,out,seconds=3600)
    assert result['rc']==0 and result['success'] and result['zero']
    row,=[q for q in (out/'console.txt').read_bytes().splitlines() if q.startswith(b'MATH ')]
    _,h,data=row.split(b' ',2)
    assert check(data)==h.decode()
    other=json.loads(data)
    save(out/'summary.json',dict(utc=now(),begin=sha(out/'begin.json'),exit=sha(out/'exit.json'),
         manifest=sha(out/'manifest.json'),observation=other))
    print('Linux',other['changes'],other['columns'],sha(out/'summary.json'),now(),flush=True)
if __name__=='__main__':
    assert __debug__
    for name in sys.argv[1:]:{'base':start,'compare':other}[name]()
