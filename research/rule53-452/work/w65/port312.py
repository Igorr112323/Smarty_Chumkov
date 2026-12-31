"""Approved CP312 runtime, a byte-for-byte local standard-library copy on F."""
from pathlib import Path
import os,sys,hashlib,subprocess,json,stat,datetime
W=Path(__file__).resolve().parent
DST=W/'cp312'
SRC=Path(sys.executable).parent
assert W==Path('F:/Smarty_Chumkov_work/work/w65') and sys.version.split()[0]=='3.12.14'
assert SRC==Path(r'C:/UsersLocal/LOCAL_PROFILE/.cache\codex-runtimes\codex-primary-runtime\dependencies\python')
assert sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode and Path(os.environ['TEMP']).drive=='F:'
def sh(x):
    return hashlib.sha256(x.read_bytes()).hexdigest()
def stamp(filename,body):
    with filename.open('xb')as handle:
        handle.write((json.dumps(body,sort_keys=True,indent=2)+'\n').encode());handle.flush();os.fsync(handle.fileno())
    return sh(filename)
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()
exe=SRC/'python.exe'
assert sh(exe)=='c42d93504af87179011bdf7cbd81a1fd1e834ce8df36e49e34f12148e32c368d'
def run():
    dst=DST/'tools'
    DST.mkdir()
    before=stamp(DST/'start.json',dict(utc=now(),source=str(SRC),python=sh(exe),controller=sh(Path(__file__)),stdlib=True))
    names=['python.exe','python3.dll','python312.dll','vcruntime140.dll','vcruntime140_1.dll','LICENSE.txt']
    for sub in ('DLLs','Lib'):
        for path,dirs,files in os.walk(SRC/sub):
            base=Path(path)
            dirs[:]=sorted(x for x in dirs if x.casefold() not in ('site-packages','__pycache__'))
            for n in sorted(files):
                p=base/n
                if p.suffix.lower() in ('.pyo','.pyc','.chm'):continue
                names.append(p.relative_to(SRC).as_posix())
    assert len(names)==len(set(names))
    data={};total=0
    for n in names:
        p=SRC/n;q=dst/n
        assert p.resolve()==p and p.is_file() and SRC in p.parents
        assert not (p.lstat().st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT)
        assert q.resolve()==q and dst in q.parents
        b=p.read_bytes();q.parent.mkdir(exist_ok=True,parents=True)
        with q.open('xb')as handle:handle.write(b)
        data[n]=sh(q);total+=len(b)
        assert data[n]==hashlib.sha256(b).hexdigest()==sh(p)
    record=stamp(DST/'members.json',data)
    test="import sys,platform,struct,zlib,pathlib,json,hashlib,zipfile,datetime,subprocess,math,ast,os;print(json.dumps([sys.executable,sys.prefix,sys.path,platform.python_version(),struct.calcsize('P')]))"
    r=subprocess.run([str(dst/'python.exe'),'-I','-B','-S','-X','utf8','-c',test],capture_output=True,check=True,cwd=dst)
    executable,base,paths,ver,bits=json.loads(r.stdout)
    assert not r.stderr and Path(executable)==dst/'python.exe' and Path(base)==dst and ver=='3.12.14' and bits==8
    assert all(Path(x).drive=='F:' for x in paths)
    assert set(data)=={p.relative_to(dst).as_posix()for p in dst.rglob('*')if p.is_file()}
    sig=stamp(DST/'complete.json',dict(utc=now(),start=before,manifest=record,files=len(data),bytes=total,version=ver,
        current=executable,executable=sh(dst/'python.exe'),platform='CPython isolated no site',paths=paths))
    print(len(data),total,sig,paths,flush=True)
if __name__=='__main__':run()
