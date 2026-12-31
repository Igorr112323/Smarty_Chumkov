"""Windows Shell ZIP compatibility. Use native streams to extract, no invocation of a shell command."""
from pathlib import Path
import sys,os,io,zipfile,datetime,json,ctypes as ct,uuid
from ctypes import wintypes as wt
HOME=Path(__file__).resolve().parent
sys.path.insert(0,str(HOME))
import xppack64 as u
from budget128 import task_limits
from bundle64 import read,write,receipt,sha,shafile,archive,CAP,PACKED,listing
from dualcache64 import zipped,optimize,CODES,METHODS
PLAN='50323bb741497d9ca93feb193a7222ee1dfff28615a97eb5db2fab7fb9bf3d46'
ROOT=HOME/'technical-20-shell'
SAMPLES={'W4':('w4-artifacts/XN-6229/W4/standard','14ad7fc1c5d5a97bffb8f7d17fd955889b1d4c8bde4ba0a3701239771a61e4fa'),
    'P2':('xp-artifacts/XP-2982/P2/standard','a33bef1ed59bd7f6190c3fce55740707b21900944e333b0b809529fee692d998')}
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def manifest(source,code):
    rows={}
    with zipfile.ZipFile(io.BytesIO(source)) as z:
        assert not z.testzip()
        names=z.namelist()
        assert all(n.isascii() and not n.startswith('/') and not any(x in n for x in (':','\\','..')) for n in names)
        assert len(names)==len({k.lower() for k in names})
        files={k:z.read(k) for k in names}
        if code:
            assert files['SHA256SUMS.txt']==listing({k:v for k,v in files.items() if k!='SHA256SUMS.txt'})
            assert 'spanver/ranker_weights_v26.zlib' in files
        for k,v in files.items():
            rows[k]=dict(sha256=sha(v),size=len(v),method=METHODS[z.getinfo(k).compress_type])
    return rows
def dual(code,folder,digest):
    raw=read(folder/PACKED)
    meta=json.loads(read(folder/'receipt.json'))
    assert digest==sha(raw)==meta['zip'] and meta['demo']
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        files={n:z.read(n) for n in z.namelist() if n!='SHA256SUMS.txt'}
    assert archive(files)[0]==raw
    source={'spanver/product.py':files['spanver/product.py']}
    assert u.bytecode(source,'3.10.11')=={n:b for n,b in files.items() if n.endswith('.pyc')}
    caches=u.bytecode(source,'3.12.14')
    assert caches==u.bytecode(source,'3.12.14')
    omit=meta['attempts'][-1]['omitted']
    if any(n.startswith('spanver/lt/') for n in files):
        graph=u.auditlt64.audit(files)
        after=omit+list(graph['removed'])
        files={k:v for k,v in files.items() if k not in graph['removed']}
    else:
        graph=meta['training_graph']
        after=omit
    assert graph['isolated']
    old=u.text_guide(meta['name'],omit,['3.10.11'],True)
    new=u.text_guide(meta['name'],after,['3.10.11','3.12.14'],True)
    assert files['README.txt'].startswith(old)
    files['README.txt']=new+files['README.txt'][len(old):]
    files.update(caches)
    normal,contents=archive(files)
    trial=optimize(contents)
    table={METHODS[c]:c for c in CODES}
    methods={k:table[v] for k,v in trial['independent']['methods'].items()}
    mixed,_=zipped(contents,methods)
    assert sha(mixed)==trial['independent']['zip']
    if code=='W4':
        prior=json.loads(read(HOME/'technical-18-dual/W4.json'))
        assert prior['zip_deflate']==sha(normal) and prior['independent']['zip']==sha(mixed)
    write(ROOT/(code+'-dual-deflate.zip'),normal)
    write(ROOT/(code+'-dual-mixed.zip'),mixed)
    write(ROOT/(code+'-sizes.json'),receipt(dict(source=digest,deflate=len(normal),sha256=sha(normal),
        limit=CAP,graph=graph['graph_sha'],**trial)))
    return normal,mixed
def generate():
    records={}
    def append(key,path,content,official=False):
        if not path.exists():write(path,content)
        assert sha(content)==shafile(path)
        records[key]=dict(path=str(path),sha256=sha(content),size=len(content),rows=manifest(content,official))
    message=('Документ 912. Установлены стенды. 🧰\r\n'*110).encode('utf8')
    for n in CODES:
        key='probe-'+METHODS[n]
        content,_=zipped({'example/probe.txt':message},{'example/probe.txt':n})
        append(key,ROOT/(key+'.zip'),content)
    for key,(folder,digest) in SAMPLES.items():
        src=HOME/folder
        append(key+'-original',src/PACKED,read(src/PACKED),True)
        normal,mixed=dual(key,src,digest)
        append(key+'-dual-deflate',ROOT/(key+'-dual-deflate.zip'),normal,True)
        append(key+'-dual-mixed',ROOT/(key+'-dual-mixed.zip'),mixed,True)
        print(key,len(normal),len(mixed),flush=True)
    write(ROOT/'inventory.json',receipt(records))
    return records

VOID=ct.c_void_p
OUT=ct.POINTER(VOID)
HRESULT=wt.LONG
ULONG=wt.ULONG
def guid(value):
    return ct.create_string_buffer(uuid.UUID(value).bytes_le)
ISHELLITEM=guid('43826D1E-E718-42EE-BC55-A1E261C37BFE')
ISTREAM=guid('0000000C-0000-0000-C000-000000000046')
BHID_STREAM=guid('1CEBB3AB-7C10-499A-A417-92CA16C4CB83')
def method(ptr,idx,out,*args):
    vtbl=ct.cast(ptr,ct.POINTER(ct.POINTER(VOID))).contents
    return ct.WINFUNCTYPE(out,VOID,*args)(vtbl[idx])
def release(ptr):
    if ptr.value:method(ptr,2,ULONG)(ptr)
class Failed(Exception):pass
def ok(result,which):
    if result<0:raise Failed('%s=0x%08X'%(which,result&0xffffffff))
def stream(shell,path,name,size):
    item=VOID()
    content=VOID()
    try:
        virtual=str(path)+'\\'+name.replace('/','\\')
        ok(shell.SHCreateItemFromParsingName(virtual,None,ISHELLITEM,ct.byref(item)),'SHCreateItemFromParsingName')
        assert item.value
        bind=method(item,3,HRESULT,VOID,VOID,VOID,OUT)
        ok(bind(item,None,BHID_STREAM,ISTREAM,ct.byref(content)),'IShellItem.BindToHandler')
        assert content.value
        fetch=method(content,3,HRESULT,VOID,ULONG,ct.POINTER(ULONG))
        out=bytearray()
        buf=ct.create_string_buffer(65536)
        while True:
            count=ULONG(0)
            result=fetch(content,buf,len(buf),ct.byref(count))
            ok(result,'IStream.Read')
            assert count.value<=len(buf)
            if not count.value:break
            out.extend(buf.raw[:count.value])
            if len(out)>size:raise Failed('Expanded size exceeded')
            if result==1:break
        if len(out)!=size:raise Failed('Truncated member')
        return bytes(out)
    finally:
        release(content)
        release(item)
def verify(shell,key,details):
    zip_path=Path(details['path'])
    assert HOME in zip_path.resolve().parents and shafile(zip_path)==details['sha256']
    dest=ROOT/'streams'/key
    assert not dest.exists()
    failures=[]
    valid=0
    methods={}
    for name,row in details['rows'].items():
        m=row['method']
        methods[m]=methods.get(m,0)+1
        try:
            data=stream(shell,zip_path,name,row['size'])
            if sha(data)!=row['sha256']:raise Failed('Member SHA mismatch')
            write(dest/name,data)
            valid+=1
        except Failed as exc:failures.append(dict(path=name,code=str(exc),method=m))
    assert shafile(zip_path)==details['sha256']
    result=dict(total=len(details['rows']),files_ok=valid,methods=methods,failures=failures,
        success=not failures and valid==len(details['rows']))
    print(key,valid,'/',len(details['rows']),failures[:1],flush=True)
    write(ROOT/(key+'-streams.json'),receipt(result))
    return result
def main():
    cap=task_limits()
    u.check();u.check_plan()
    assert shafile(HOME/'plan-shell.md')==PLAN and not ROOT.exists()
    assert shafile(HOME/'dualcache64.py')=='83c1f8a7c8cd3e83423c7e89c0b7a60dd2f9a548c5a5efbeacb829b7ceb9372f'
    system=Path(os.environ['SYSTEMROOT'])/'System32'
    info=dict(utc=now(),plan=PLAN,script=shafile(Path(__file__).resolve()),job=cap(),windows=list(sys.getwindowsversion()),
        zipfldr=shafile(system/'zipfldr.dll'),shell32=shafile(system/'shell32.dll'))
    write(ROOT/'start.json',receipt(info))
    cases=generate()
    shell=ct.WinDLL('shell32')
    ole=ct.WinDLL('ole32')
    create=shell.SHCreateItemFromParsingName
    create.restype=HRESULT
    create.argtypes=(wt.LPCWSTR,VOID,VOID,OUT)
    ole.CoInitializeEx.argtypes=(VOID,wt.DWORD)
    ole.CoInitializeEx.restype=HRESULT
    ole.CoUninitialize.argtypes=()
    ole.CoUninitialize.restype=None
    ok(ole.CoInitializeEx(None,2),'CoInitializeEx')
    reports={}
    try:
        for key,value in cases.items():
            if not key.startswith('probe-') and not reports['probe-DEFLATE']['success']:continue
            reports[key]=verify(shell,key,value)
    finally:ole.CoUninitialize()
    write(ROOT/'complete-streams.json',receipt(dict(utc=now(),job=cap(),passed={key:r['success'] for key,r in reports.items()},
          need_folder_copy=not reports['probe-DEFLATE']['success'],inventory=shafile(ROOT/'inventory.json'))))
    print('Finished',cap())
if __name__=='__main__':main()
