"""Record the two rebuilds and bind every functional check to the same files."""
from ops63 import *
import nativebuild63 as builder
def get_build(area,source,expected):
    rec=area/'receipt.json'
    if rec.is_file():
        meta=read(rec)
        exe=area/'dist/spanver.exe'
        assert meta['builder']==sha(CODE/'nativebuild63.py') and sha(area/'pyinstaller.log')==meta['log']
        assert meta['entry']==ENTRY_SHA and meta['zip']==expected
        assert sha(exe)==meta['sha256'] and meta['bytes']==exe.stat().st_size
    else:
        print('Build',area.name,now(),flush=True)
        exe,meta=builder.one(os.environ['PY10'],source,expected,ENTRY,area)
    print('Native',area.name,meta['sha256'],meta['bytes'],now(),flush=True)
    return exe,meta
def follow():
    pre,info,z,folder=start_ops('native63')
    it,original,_=selected()
    start=NATIVE/'start.json'
    registered(start,dict(pre,builder=sha(CODE/'nativebuild63.py'),entry=ENTRY_SHA,zip=sha(z),version=it['version']))
    p,a=get_build(NATIVE/'first',z,info['sha256'])
    q,b=get_build(NATIVE/'second',z,info['sha256'])
    if not EXE.exists():
        with EXE.open('xb') as fh:fh.write(p.read_bytes())
    assert sha(EXE)==a['sha256']
    available=sum(f.stat().st_size for f in folder.rglob('*') if f.is_file())
    size=available+z.stat().st_size+a['bytes']
    runtime=read(RUN/'optional/runtime.json')
    full=size+runtime['deployed_bytes']+runtime['model_bytes']
    meta=dict(utc=now(),source=sha(start),runtime=sha(RELEASE),frozen=sha(LOCKED),operations=OPS,
        version=info['version'],method=info['name'],engine=info['engine'],selection=it['selection'],
        config=it['config'],all_numeric=it['numerical_config'],weights=it['raw_weights'],theta=it['theta'],
        zip=sha(z),zip_bytes=info['bytes'],model=info['model'],model_bytes=it['model_bytes'],
        web=info['web'],calibration=info['calibration'],original=sha(original),original_bytes=it['bytes'],
        exe=sha(EXE),exe_bytes=a['bytes'],first=sha(NATIVE/'first/receipt.json'),second=sha(NATIVE/'second/receipt.json'),
        second_sha=b['sha256'],identical=(p.read_bytes()==q.read_bytes()),includes_user_text=False,
        exe_pass=a['bytes']<=9000000,zip_pass=info['bytes']<=600000,
        expanded=available,base_all_bytes=size,base_pass=size<=100000000,
        plus_optional=full,full_pass=full<=1500000000,optional=sha(RUN/'optional/runtime.json'),
        auth_for_protected_evaluation=False,ci_run=False)
    saved=lock(PUBLISH,meta)
    assert identity('native63')[0]['binary']==saved['exe']
    print('Binaries frozen',sha(PUBLISH),saved['identical'],saved['zip_pass'],saved['exe_pass'],now(),flush=True)
def prior():
    assert plan('operations')==OPS and sha(ENTRY)==ENTRY_SHA
    path,_=previous('030')
    p,trial=get_build(OP/'build030-c',path,FORMER)
    prior=read(BASELINE/'freeze.json')
    assert prior['exe_sha256']==OLD_EXE
    proof=lock(OP/'rebuild030.json',dict(utc=now(),operations=OPS,prior=OLD_EXE,prior_bytes=prior['exe_bytes'],
        fresh_sha=trial['sha256'],fresh_size=trial['bytes'],equal=OLD_EXE==sha(p),receipt=sha(p.parents[1]/'receipt.json')))
    print('0.3.0 old binary rebuild equal',proof['equal'],now(),flush=True)
if __name__=='__main__':
    if sys.argv[1:]==['prior']:prior()
    elif sys.argv[1:]==['release']:follow()
    else:raise SystemExit('Choose prior or release')
