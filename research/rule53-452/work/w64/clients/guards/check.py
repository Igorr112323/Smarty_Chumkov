"""Checks only the release admission function. Does not run any application process."""
from pathlib import Path
import sys,traceback
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from static64 import *
def guard(event,args):
    if event.startswith('socket.') or event in ('os.system','os.spawn','subprocess.Popen'):
        raise PermissionError('only static inspection')
def main():
    sys.addaudithook(guard)
    folder=HERE/'guards'
    assert re.fullmatch('[0-9]{2}',sys.argv[1])
    out=ensure_dir(folder/('run'+sys.argv[1]))
    assert re.fullmatch('run[0-9]{2}',out.name)
    z=WORK/'runtime/xi-artifacts/XI-130/T3/standard/spanver-0.4.1.zip'
    e=WORK/'runtime/technical-13-exe/build/dist/spanver.exe'
    source=HERE/'rehearsal-lock.json'
    src=read(source)
    before=[sha(p) for p in (z,e,source,HERE/'manifest.json',HERE/'static64.py')]
    assert before[0]==src['zip'] and before[1]==src['exe'] and before[3]==src['client_manifest']
    assert read(HERE/'manifest.json')['scripts']['static64.py']==before[4]
    tests=[('file','sha(lock)==lock_sha'),('zip','assert required<=values'),('exe','assert required<=values'),
        ('client_manifest','assert required<=values'),('model',"assert info['model'] in values"),('mode',"assert read(lock).get('mode')!='rehearsal'")]
    log=dict(utc=now(),protocol_version=PROTOCOL,plan=sha(folder/'plan.md'),script=sha(Path(__file__)),inputs=before,expected=tests)
    emit(out/'start.json',log)
    records={}
    for kind,where in tests:
        item=dict(src)
        if kind in ('zip','exe','client_manifest'):del item[kind]
        if kind=='model':item[kind]='other-synthetic-method'
        lock=out/(kind+'.json')
        actual=emit(lock,item)
        claimed='0'*64 if kind=='file' else actual
        try:inspect(z,e,lock,claimed,kind!='mode')
        except AssertionError as exc:
            top=traceback.extract_tb(exc.__traceback__)[-1]
            line=top.line
            accepted=Path(top.filename).name=='static64.py' and where in line
            row=dict(expected=where,sha=actual,claimed=claimed,rejected=True,correct=accepted,
                at=top.lineno,check_sha=HASH(line.encode()))
        else:row=dict(expected=where,sha=actual,claimed=claimed,rejected=False,correct=False)
        print(kind,row['correct'],flush=True)
        records[kind]=row
    assert before==[sha(p) for p in (z,e,source,HERE/'manifest.json',HERE/'static64.py')]
    all_ok=all(r['correct'] for r in records.values())
    receipt=emit(out/'complete.json',dict(utc=now(),protocol_version=PROTOCOL,start=sha(out/'start.json'),cases=records,unchanged=True,passed=all_ok,product_launches=0))
    print(receipt,flush=True)
    assert all_ok
if __name__=='__main__':main()
