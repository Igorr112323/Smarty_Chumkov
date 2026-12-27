"""Update/rollback in disposable, newly created staging trees only. Originals read-only."""
from service63 import *
from pathlib import Path
UPDATES=OP/'updates'
def files(root):
    assert UPDATES in root.resolve().parents
    result={}
    for f in root.rglob('*'):
        assert not f.is_symlink() and root in f.resolve().parents
        if f.is_file():result[f.relative_to(root).as_posix()]=sha(f)
    assert result
    return result
def copy_files(target,inputs):
    target.mkdir(exist_ok=False)
    assert UPDATES in target.resolve().parents
    for src,name,h in inputs:
        dst=target/name
        assert target in dst.resolve().parents and not src.is_symlink() and not dst.exists()
        dst.parent.mkdir(parents=True,exist_ok=True)
        with src.open('rb') as r,dst.open('xb') as w:shutil.copyfileobj(r,w)
        assert sha(dst)==h==sha(src)
    wanted={name:h for _,name,h in inputs}
    assert files(target)==wanted
    return wanted
def all_files(folder):
    return [(p,p.relative_to(folder).as_posix(),sha(p)) for p in sorted(folder.rglob('*')) if p.is_file()]
def prepare(which,folder,weights=None):
    _,prior=previous('030')
    if which=='native':
        p=SERVICE/'smoke/original-0.3.0.exe'
        if not p.is_file():
            primary=Path(os.environ['COPYFROM63'])/'outputs/spanver-0.3.0.exe'
            assert sha(primary)==OLD_EXE
            p=on_disk(UPDATES,'prior-0.3.0.exe',primary.read_bytes())
        assert sha(p)==OLD_EXE and sha(EXE)==read(PUBLISH)['exe']
        return command(EXE,'exe'),[(p,'spanver.exe',OLD_EXE)],[(EXE,'spanver.exe',sha(EXE))]
    old,new=all_files(prior),all_files(folder)
    if which=='with_weights':
        assert weights
        inputs=read(RUN/'optional/files.json')['model']
        for rel,(n,h) in inputs.items():
            item=(weights/rel,'weights/'+rel,h)
            assert item[0].stat().st_size==n and sha(item[0])==h
            old.append(item)
            new.append(item)
    return command(folder,'zip310'),old,new
def demonstration(which,root,folder,wrong,weights=None):
    cmd,initial,target=prepare(which,folder,weights)
    root.mkdir(parents=True,exist_ok=False)
    current,candidate=root/'active',root/'candidate'
    a=copy_files(current,initial)
    b=copy_files(candidate,target)
    assert a!=b
    got,_=invoke(cmd,['update-manifest','--directory',candidate],root)
    assert got==b
    if wrong:
        got=dict(got)
        got[next(iter(got))]='0'*64
        assert got!=b
    checksums=on_disk(root,'expected.json',jbytes(got))
    payload,stats=invoke(cmd,['update','--current',current,'--candidate',candidate,'--sha256-manifest',checksums],
        root,want=2 if wrong else 0,text=wrong)
    backup=root/'active.previous'
    before=root/'active.previous.sha256.json'
    assert files(candidate)==b and files(backup)==a and read(before)==a
    code=dict(mode=which,invalid=wrong,initial=digest(a),new=digest(b),prior_count=len(a),new_count=len(b),
         distinct=a!=b,before_verified=True,manifest_by_application=True,update_exit=stats['exit_code'])
    if wrong:
        assert 'SHA-256' in payload and files(current)==a and not (root/'active.replaced').exists()
        code.update(refused=True,active_untouched=True)
    else:
        assert payload['updated'] and payload['version']=='spanver 0.4.0'
        assert files(current)==b and files(root/'active.replaced')==a
        relaunch=command(current/'spanver.exe','exe') if which=='native' else command(current,'zip310')
        info,_=invoke(relaunch,args(A,D),root)
        assert schema(info,A,D,read(PUBLISH)['method'])
        reply,detail=invoke(cmd,['rollback','--current',current],root)
        assert reply['rolled_back'] and files(current)==a and files(root/'active.rollback-replaced')==b
        oldver,_=invoke(relaunch,['--version'],root,text=True)
        assert oldver=='spanver 0.3.0'
        code.update(version=payload['version'],previous=oldver,rollback_exit=detail['exit_code'],rollback=True,
             restored_all_hashes=True,kept_new=True,verified_active=True)
    assert all(sha(p)==h for p,name,h in initial+target)
    return code
def complete():
    source,info,z,folder=identity('restore63')
    pin=UPDATES/'start.json'
    registered(pin,dict(source,old=OLD_EXE,interface=sha(CODE/'service63.py'),modules=stamp(folder)))
    receipts=[]
    for mode in ('python','native','with_weights'):
        for wrong in ([False,True] if mode!='with_weights' else [False]):
            key=mode+('-bad' if wrong else '-ok')
            rec=UPDATES/(key+'.json')
            if rec.exists():
                data=registered(rec,dict(begin=sha(pin)))
            else:
                directory=UPDATES/key
                if directory.exists():
                    directory=UPDATES/(key+'-continuation-'+str(time.time_ns()))
                weights=Path(os.environ['BERT63']) if mode=='with_weights' else None
                data=demonstration(mode,directory,folder,wrong,weights)
                data=lock(rec,dict(data,begin=sha(pin),utc=now(),files=directory.name))
            print(key,'OK',data['prior_count'],data['new_count'],now(),flush=True)
            receipts.append(sha(rec))
    lock(UPDATES/'completed.json',dict(utc=now(),proof=sha(pin),results=receipts,all_verified=True))
if __name__=='__main__':complete()
