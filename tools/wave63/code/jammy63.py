"""Create a minimal, diskless, offline Linux laboratory under F. No external calls or mounts."""
from pathlib import Path,PurePosixPath
import io,tarfile,os,sys,hashlib,re,json,collections,datetime,zipfile,time,struct,subprocess,stat
BASE=Path(os.environ['LINUX63']).resolve()
TOOLS=Path(__file__).resolve().parent
WORK=Path(os.environ['WORK63']).resolve()
V=BASE/'qemu-bin/qemu-system-x86_64.exe'
INDEX='cb731b892613c1b560c578aa68f18185c316b2290a463c13880136674467500c'
QEMU='c685be563d0e139596a8aa9ddb6be7236e205ab104b89a69a7798d1b319d11bc'
PINS={'joblib-1.4.2-py3-none-any.whl':'06d478d5674cbc267e7496a410ee875abd68e4340feff4490bcb7afb88060ae6',
      'threadpoolctl-3.5.0-py3-none-any.whl':'56c1e26c150397e58c4926da8eeee87533b1e32bef131bd4bf6a2f45f3185467'}
def sha(p):
    with p.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()
def read(p):return json.loads(p.read_bytes())
def check(data):return hashlib.sha256(data).hexdigest()
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def blob(v):return json.dumps(v,sort_keys=True,ensure_ascii=False,indent=2,allow_nan=False).encode()+b'\n'
def save(p,d):
    with p.open('xb') as f:f.write(blob(d))
def checkhost():
    assert __debug__ and sys.version_info[:3]==(3,14,11)
    assert sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode
    assert BASE.drive==WORK.drive==Path(os.environ['TEMP']).drive=='F:' and BASE.parent.parent==WORK.parent.parent
    assert sha(V)==QEMU and sha(BASE/'files.json')==INDEX
    assert BASE==WORK.parents[1]/'resources/linux-matrix'
def testing(name):
    checkhost()
    assert re.fullmatch(r'(lab|audit)[0-9]{2}',name)
    dest=BASE/name
    assert dest.resolve().parent==BASE and not dest.is_symlink()
    return dest
class Cpio:
    def __init__(self,f):
        self.out=f
        self.seen=set()
        self.number=0
    def pad(self,size):
        self.out.write(b'\0'*(-self.out.tell()%size))
    def add(self,p,content=b'',mode=stat.S_IFREG|0o644,dev=(0,0)):
        assert p and all(k not in p for k in ('\\',':','\0')) and not p.startswith('/')
        assert all(k not in ('..','.','') for k in p.split('/'))
        for directory in reversed(PurePosixPath(p).parents):
            if str(directory)!='.' and str(directory) not in self.seen:self.add(str(directory),mode=stat.S_IFDIR|0o755)
        assert p not in self.seen,p
        self.seen.add(p)
        self.number+=1
        filename=p.encode()+b'\0'
        count=2 if stat.S_ISDIR(mode) else 1
        fields=[self.number,mode,0,0,count,1735689600,len(content),0,0,*dev,len(filename),0]
        header=b'070701'+b''.join(f'{i:08x}'.encode('ascii') for i in fields)
        assert len(header)==110
        self.out.write(header+filename)
        self.pad(4)
        self.out.write(content)
        self.pad(4)
    def finish(self):
        self.add('TRAILER!!!',mode=0)
        self.pad(512)
def tarread(data):
    return tarfile.open(fileobj=io.BytesIO(data),mode='r:*')
def debread(data):
    assert data[0:8]==b'!<arch>\n'
    pos=8
    while pos+60<=len(data):
        hdr=data[pos:pos+60]
        assert hdr[-2:]==b'\x60\n'
        n=int(hdr[48:58])
        nm=hdr[:16].decode().strip().rstrip('/')
        pos+=60
        if nm.startswith('data.tar.'):return tarread(data[pos:pos+n])
        pos+=n+n%2
    raise ValueError('Missing data')
def from_tar(c,archive,is_py):
    with archive:
        for ent in archive:
            filename=ent.name.removeprefix('./')
            if is_py:
                if not (filename=='bin/python3.11' or filename.startswith(('lib/libpython3.11.so','lib/python3.11/'))):continue
                if any(k in filename.split('/') for k in ('__pycache__','config-3.11-x86_64-linux-gnu','test','tests','site-packages','ensurepip','tkinter','idlelib','turtledemo')):continue
                filename='opt/cp/'+filename
            elif not (filename=='bin/busybox' or filename.startswith(('lib/','lib64/','usr/lib/'))):continue
            if ent.issym():
                assert ent.linkname and '\0' not in ent.linkname
                c.add(filename,ent.linkname.encode(),mode=stat.S_IFLNK|0o777)
            elif ent.isfile():
                mode=0o755 if ent.mode&0o111 else 0o644
                c.add(filename,archive.extractfile(ent).read(),mode=stat.S_IFREG|mode)
def from_wheel(c,p):
    with zipfile.ZipFile(p) as z:
        assert z.testzip() is None
        for ent in z.infolist():
            if ent.is_dir() or 'tests' in ent.filename.split('/') or '__pycache__' in ent.filename.split('/'):continue
            assert not stat.S_ISLNK(ent.external_attr>>16)
            c.add('opt/packages/'+ent.filename,z.read(ent))
def virtual_files():
    return {p.relative_to(V.parent).as_posix():sha(p) for p in V.parent.rglob('*') if p.is_file()}
def build(name):
    dest=testing(name)
    dest.mkdir()
    all_data=read(BASE/'files.json')
    assert len(all_data)==24
    inputs={}
    for a in all_data:
        filename=a['filename']
        assert re.fullmatch(r'[a-zA-Z0-9+_.~-]+',filename)
        file=BASE/'public'/filename
        assert file.stat().st_size==a['size'] and sha(file)==a['sha256']
        inputs[filename]=a['sha256']
    cpio=dest/'root.cpio'
    kernel=dest/'kernel'
    with cpio.open('xb') as f:
        c=Cpio(f)
        for path in ('proc','sys','dev','dev/shm','opt','bin','etc','root','run','home','tmp','experiment','var','var/tmp'):
            c.add(path,mode=stat.S_IFDIR|(0o1777 if path in ('tmp','var/tmp','dev/shm') else 0o755))
        c.add('dev/console',mode=stat.S_IFCHR|0o600,dev=(5,1))
        c.add('dev/null',mode=stat.S_IFCHR|0o666,dev=(1,3))
        c.add('bin/sh',b'busybox',mode=stat.S_IFLNK|0o777)
        c.add('etc/passwd',b'root:x:0:0:root:/root:/bin/sh\n')
        c.add('etc/group',b'root:x:0:\n')
        c.add('etc/os-release',b'NAME="Minimal initramfs with Ubuntu Jammy libraries"\nVERSION_ID="22.04"\n')
        for a in all_data:
            p=BASE/'public'/a['filename']
            if a['kind']=='wheel':
                from_wheel(c,p)
            elif a['kind']=='tar':
                assert a['name']=='cpython'
                from_tar(c,tarfile.open(p),True)
            elif a['name'].startswith('linux-image-'):
                with debread(p.read_bytes()) as archive:
                    img,=[k for k in archive if k.name.startswith('./boot/vmlinuz-')]
                    with kernel.open('xb') as f2:f2.write(archive.extractfile(img).read())
            else:
                assert a['kind']=='deb'
                from_tar(c,debread(p.read_bytes()),False)
        for key,h in PINS.items():
            src=WORK/'pins/wheels'/key
            assert sha(src)==h
            inputs[key]=h
            from_wheel(c,src)
        for filename in ('bin/busybox','lib64/ld-linux-x86-64.so.2','opt/cp/bin/python3.11','opt/cp/lib/libpython3.11.so.1.0',
                         'opt/packages/numpy/__init__.py','opt/packages/sklearn/__init__.py'):
            assert filename in c.seen,filename
        c.finish()
    record=dict(utc=now(),index=INDEX,script=sha(Path(__file__)),versions=inputs,
            python=sys.version.split()[0],root=sha(cpio),bytes=cpio.stat().st_size,num=c.number,kernel=sha(kernel),
            qemu=virtual_files())
    save(dest/'environment.json',record)
    print('Built root',record['bytes'],record['num'],sha(dest/'environment.json'),now(),flush=True)
def check_env(name):
    dest=testing(name)
    e=read(dest/'environment.json')
    assert e['index']==INDEX and e['script']==sha(Path(__file__)) and e['qemu']==virtual_files()
    assert e['kernel']==sha(dest/'kernel') and e['root']==sha(dest/'root.cpio')
    return dest
BOOT="""#!/bin/busybox sh
export PATH=/bin
/bin/busybox mount -t proc proc /proc || exit 11
/bin/busybox mount -t sysfs sysfs /sys || exit 12
/bin/busybox mount -t devtmpfs devtmpfs /dev || exit 13
/bin/busybox mkdir -p /dev/shm
/bin/busybox mount -t tmpfs -o size=64M tmpfs /dev/shm || exit 14
export HOME=/root TMPDIR=/tmp TMP=/tmp TEMP=/tmp
export LANG=C.UTF-8 LC_ALL=C.UTF-8 TZ=UTC
export PYTHONHASHSEED=0 PYTHONUTF8=1 PYTHONDONTWRITEBYTECODE=1 PYTHONNOUSERSITE=1
export PYTHONHOME=/opt/cp PYTHONPATH=/opt/packages
export OPENBLAS_CORETYPE=Haswell OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1
export LD_LIBRARY_PATH=/opt/cp/lib:/lib/x86_64-linux-gnu:/usr/lib/x86_64-linux-gnu
cd /experiment || exit 15
echo LAB_LAUNCH
/opt/cp/bin/python3.11 -B -s -S -u -X utf8 /experiment/entry.py
rc=$?
echo LAB_DONE $rc
/bin/busybox poweroff -f
exit $rc
"""
SMOKE="""import os,sys,math,hashlib,json,struct,platform,pathlib
def block(tag,args):
    if tag.startswith('socket.'):raise PermissionError(tag)
sys.addaudithook(block)
print('VERSIONS',sys.version.split()[0],platform.release(),platform.libc_ver(),sys.flags.hash_randomization)
import numpy as np,scipy,sklearn,joblib,threadpoolctl
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
print('PACKAGES',np.__version__,scipy.__version__,sklearn.__version__,joblib.__version__,threadpoolctl.__version__)
x=np.arange(40,dtype=np.float64).reshape((20,2))
print('DOT',float((x.T@x)[0,1]))
libs=[{k:t.get(k) for k in ('architecture','num_threads','version','internal_api')} for t in threadpoolctl.threadpool_info()]
print('BLAS',json.dumps(libs,sort_keys=True))
assert sys.version_info[:3]==(3,11,18) and sys.flags.hash_randomization==0
assert [x.__version__ for x in [np,scipy,sklearn,joblib,threadpoolctl]]==['1.26.4','1.14.1','1.5.2','1.4.2','3.5.0']
assert all(t['num_threads']==1 for t in libs)
assert [t['architecture'] for t in libs if t['internal_api']=='openblas']==['Haswell','Haswell']
assert os.listdir('/sys/class/net')==['lo']
p=pathlib.Path('/tmp/demo.txt')
p.write_text('demo')
q=pathlib.Path('/tmp/link.txt')
q.symlink_to(p)
assert q.is_symlink() and q.read_text()=='demo'
print('LAB_OK')
"""
def addrun(dest,contents):
    image=dest/'session.cpio'
    with image.open('xb') as f:
        import shutil
        with (dest.parent/'root.cpio').open('rb') as org:shutil.copyfileobj(org,f,1<<20)
        c=Cpio(f)
        c.add('init',BOOT.encode(),stat.S_IFREG|0o755)
        for filename,data in contents.items():
            assert filename.startswith('experiment/')
            c.add(filename,data)
        c.finish()
    return image
def args():
    return ['-L','../../qemu-bin/share','-machine','pc','-accel','tcg,thread=single','-cpu','max',
        '-smp','1','-m','3072M','-nodefaults','-no-user-config','-display','none','-monitor','none','-nic','none',
        '-serial','stdio','-no-reboot','-kernel','../kernel','-initrd','session.cpio',
        '-append','console=ttyS0,115200n8 quiet loglevel=3 panic=1 rdinit=/init nowatchdog']
def execute(env,dest,seconds=1200):
    assert dest.resolve().parent==env and env.resolve().parent==BASE
    assert sha(V)==QEMU
    subset={k:os.environ[k] for k in ['TEMP','TMP','TMPDIR','SystemRoot','LOCALAPPDATA','APPDATA','USERPROFILE','HOME']}
    subset['PATH']=str(V.parent)+';'+str(Path(subset['SystemRoot'])/'System32')
    subset['XDG_CACHE_HOME']=str(BASE.parent.parent/'scratch/cache')
    assert all(Path(s).drive=='F:' for k,s in subset.items() if k not in ('SystemRoot','PATH'))
    argv=args()
    config=dict(utc=now(),args=argv,timeout=seconds,system=sha(env/'environment.json'),
            guest=sha(dest/'session.cpio'),program=sha(Path(__file__)),qemu=QEMU)
    save(dest/'begin.json',config)
    t=time.monotonic()
    print('Local launch',dest.name,config['guest'],now(),flush=True)
    log=dest/'console.txt'
    with log.open('xb') as f:
        p=subprocess.run([str(V),*argv],cwd=dest,env=subset,stdin=subprocess.DEVNULL,stdout=f,stderr=subprocess.STDOUT,
                      timeout=seconds,creationflags=subprocess.CREATE_NO_WINDOW)
    output=log.read_bytes()
    finish=dict(utc=now(),begin=sha(dest/'begin.json'),rc=p.returncode,seconds=time.monotonic()-t,
            log=sha(log),zero=b'LAB_DONE 0' in output,success=b'LAB_OK' in output)
    save(dest/'exit.json',finish)
    print('Finished',dest.name,finish['rc'],finish['zero'],finish['success'],now(),flush=True)
    if dest.name.startswith('smoke'):print(output.decode('utf8','replace')[-1500:],flush=True)
    return finish
def probe(name,stage):
    assert re.fullmatch(r'smoke[0-9]{2}',stage)
    env=check_env(name)
    dest=env/stage
    dest.mkdir()
    addrun(dest,{'experiment/entry.py':SMOKE.encode()})
    info=execute(env,dest)
    assert info['rc']==0 and info['zero'] and info['success']
if __name__=='__main__':
    assert len(sys.argv)==3
    if sys.argv[2]=='build':build(sys.argv[1])
    else:probe(*sys.argv[1:])
