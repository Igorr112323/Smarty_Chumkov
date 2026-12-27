"""Replay the two blocked POSIX tests and the portable synthetic suite offline in a fresh RAM-only guest."""
from pathlib import Path
import sys,os,zipfile,stat,hashlib,re,json
C=Path(__file__).resolve().parent
sys.path.insert(0,str(C))
from jammy63 import BASE,WORK,sha,check,now,read,save,execute,check_env,addrun,blob
REG='4a54c62a2366c78960d5e7fc0d22247fe377c89a3ba471515bba7caae37901a4'
def parse(data):
    records={}
    for line in data.splitlines():
        if not line.startswith(b'OUT_'):continue
        tag,s,p=line.split(b' ',2)
        assert check(p)==s.decode()
        key=tag.decode()[4:]
        assert key not in records
        records[key]=json.loads(p)
    return records
def launch(tag,roles):
    assert __debug__ and re.fullmatch('posix[0-9]{2}',tag)
    assert roles and len(set(roles))==len(roles) and set(roles)<={'runtime','validation','links'}
    if tag=='posix01':assert roles==['links','validation','runtime']
    env=check_env('lab01')
    path=env/tag
    path.mkdir()
    p=WORK/'publication/posix'
    kit=Path(os.environ['KIT63']).resolve()
    root=Path(os.environ['ROOT_PROJECT']).resolve()
    assert root.drive==kit.drive=='F:' and sha(p/'registration.json')==REG
    d=read(p/'registration.json')
    assert d['plan']==sha(p/'plan.md') and d['env']==sha(env/'environment.json')
    assert d['smoke']==sha(env/'smoke01/exit.json')
    assert d['failed_group']==sha(kit/'evidence/unit/runtime.json')
    for f,h in d['scripts'].items():assert sha(C/f)==h
    files={'registration.json':(p/'registration.json').read_bytes(),'entry.py':(C/'posixguest63.py').read_bytes()}
    if 'links' in roles:
        files['testprocess.py']=(C/'posixtests63.py').read_bytes()
        for section,base in [('files',root),('extra',WORK/'audit/synthetic')]:
            for f,h in d[section].items():
                assert f.endswith('.py') and sha(base/f)==h
                files['repo/'+f]=(base/f).read_bytes()
        assert len(d['wheels'])==5
        for filename,h in d['wheels'].items():
            archive=WORK.parents[1]/'resources/wheels'/filename
            assert filename.endswith('-py3-none-any.whl') and sha(archive)==h
            with zipfile.ZipFile(archive) as z:
                assert not z.testzip()
                for it in z.infolist():
                    if it.is_dir():continue
                    assert not stat.S_ISLNK(it.external_attr>>16)
                    item='packages/'+it.filename
                    assert item not in files
                    files[item]=z.read(it)
    if 'runtime' in roles or 'validation' in roles:
        files['portable63.py']=(C/'portable63.py').read_bytes()
        for name,h in d['archives'].items():
            assert sha(kit/name)==h
            files[name]=(kit/name).read_bytes()
    contents={name:check(v) for name,v in files.items()}
    assert not any(any(term in n for term in ('.jsonl','/data/','/artifacts/','/Dataset/','/acceptance/')) for n in contents)
    manifest=dict(roles=roles,contents=contents,driver=sha(Path(__file__)))
    save(path/'manifest.json',manifest)
    files['manifest.json']=(path/'manifest.json').read_bytes()
    addrun(path,{'experiment/'+n:v for n,v in files.items()})
    info=execute(env,path,seconds=5400)
    records=parse((path/'console.txt').read_bytes())
    assert tuple(records)==('START',*roles) and info['rc']==0 and info['zero'] and info['success']
    for name,q in records.items():save(path/(name+'.json'),q)
    checks={}
    for role in roles:
        case=records[role]
        if 'test' not in case:checks[role]=dict(rc=case['rc'],result=False)
        elif role=='links':checks[role]=dict(rc=case['rc'],result=case['test']['summary'])
        else:
            src=kit/'evidence/function/operations/portability'/role/'done.json'
            assert sha(src)==d['verification'][role]
            prior=read(src)['versions'][0]
            assert prior.keys()==case['test'].keys()
            flags={k:v==prior[k] for k,v in case['test'].items() if k!='python'}
            checks[role]=dict(rc=case['rc'],result=flags)
    save(path/'review.json',dict(utc=now(),begin=sha(path/'begin.json'),exit=sha(path/'exit.json'),reg=REG,
        inputs=sha(path/'manifest.json'),outputs={n:sha(path/(n+'.json')) for n in records},results=checks))
    print('Test outcome',checks,sha(path/'review.json'),flush=True)
if __name__=='__main__':launch(sys.argv[1],sys.argv[2:])
