"""CP65.1. Only the approved i2 directory. Never imports the application here."""
import hashlib,json,os,pathlib,re,stat,subprocess,sys,datetime,traceback
from pathlib import Path
TOP=Path(__file__).resolve().parent
W=Path('F:/Smarty_Chumkov_work/work/w65')
HERE=W/'coldprobe'
SRC=W/'package/cache/i2/copy-1'
APP=SRC/'expanded'
ZIP='715f0e134533f267e0740a005f19ae56a3f8a37ef6e1798f3f334bcc80d4501b'
REC='23b57c043c2589c5b7a4d28eb080d4ee97758fac453fb95830851d59705ef87f'
MEMBERS='04b044aaf4ccb9f589360b74fbd06dd53bde5692ebb5accfbc7908282976ec2b'
VERSION={'310':'3.10.11','312':'3.12.14'}
PYHASH={'310':'3cce33d75d6fdae4e004d0bdf149320b3147482a9caf370079dcb9c191a1b260',
        '312':'c42d93504af87179011bdf7cbd81a1fd1e834ce8df36e49e34f12148e32c368d'}
CONTROL={
  "plan.md": "71b0ca346f133b996e1ef287a6fb26ee6c78d25339e8c683da3e03b0fc986a11",
  "probe.py": "623d7fe13ddb5cd2dcfad444be783bd8512f936c2805c8126ca623d3af8a49cb",
  "registration.json": "515940035e38ecf68eac9a3b37762808de65209f891ec1e1078c982fa188340c"
}
CLOCK="""    started=time.perf_counter()
    from spanver.product import verify
    first=verify(a,d,backend='compact')
    cold=time.perf_counter()-started"""
ORDER=('copy','number','near','brief')
def need(test,msg):
    if not test:raise ValueError(msg)
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def sha(raw):return hashlib.sha256(raw).hexdigest()
def js(item):return json.dumps(item,sort_keys=True,ensure_ascii=False,allow_nan=False,separators=(',',':')).encode()+b'\n'
def safe(p,folder=False):
    need(p.is_absolute() and p.is_relative_to(W) and p.resolve(strict=True)==p,'path')
    for f in [p,*p.parents]:
        st=f.lstat()
        need(not st.st_file_attributes&stat.FILE_ATTRIBUTE_REPARSE_POINT,'link')
        if f==p and not folder:need(st.st_nlink==1 and stat.S_ISREG(st.st_mode),'regular file')
        else:need(stat.S_ISDIR(st.st_mode),'directory')
        if f==W:break
    return p
def file(p,expected):
    raw=safe(p).read_bytes()
    need(sha(raw)==expected,'SHA '+p.name)
    return raw
def put(p,raw):
    need(p.parent.parent==TOP and not p.exists(),'new forensic file')
    safe(p.parent,True)
    with p.open('xb') as stream:stream.write(raw)
    file(p,sha(raw))
    return sha(raw)
def schedule():
    queue=[]
    for r in range(4):
        cases=ORDER[r:]+ORDER[:r]
        for j,case in enumerate(cases):
            for abi in (('310','312') if (j+r)%2==0 else ('312','310')):
                modes=['trace'] if r==3 else (['plain','importtime'] if (r+j+(abi=='312'))%2==0 else ['importtime','plain'])
                for mode in modes:
                    queue.append(dict(identifier='%02d-'%(len(queue)+1)+abi+'-'+case+'-'+mode,mode=mode,case=case,abi=abi,round=r+1))
    need(len(queue)==56,'process count')
    return queue
def authenticate():
    need(TOP==HERE and Path.cwd()==TOP and sys.version_info[:3]==(3,12,14) and __debug__ and
         sys.flags.no_site and sys.flags.isolated and sys.flags.dont_write_bytecode and sys.flags.utf8_mode,'CP312 context')
    need(all(safe(Path(os.environ[k]),True)==TOP/'scratch' for k in
              ('TEMP','TMP','TMPDIR','APPDATA','LOCALAPPDATA','XDG_CACHE_HOME','PIP_CACHE_DIR')),'temp')
    for k,h in CONTROL.items():file(TOP/k,h)
    code=file(TOP/'probe.py',CONTROL['probe.py']).decode()
    need(code.count(CLOCK)==1 and code.count('from spanver.product import verify')==1 and
         code.index('from spanver.module import verify as imported_for_parity')<code.index(CLOCK),'clock ordering')
    meta=json.loads(file(SRC/'receipt.json',REC))
    need(meta['members']==MEMBERS and meta['zip']==ZIP and meta['zip_ok'] is True,'source receipt')
    need(len(file(SRC/'spanver-0.2.3+rule53.zip',ZIP))==meta['bytes'],'archive')
    index=json.loads(file(SRC/'members.json',MEMBERS))
    need(len(index)==meta['files']==103 and index['SHA256SUMS.txt']==meta['manifest'],'member count')
    need(all(n in ('README.txt','SHA256SUMS.txt') or (re.fullmatch(r'spanver/(?:(?:_rules53|lt)/)?[\w-]+[.](py|json|zlib)',n)
             and not n.endswith('splits.json')) for n in index),'signed names')
    listing=''.join(h+'  '+n+'\n' for n,h in sorted(index.items()) if n!='SHA256SUMS.txt').encode()
    need(listing==file(APP/'SHA256SUMS.txt',meta['manifest']),'manifest')
    stack=[safe(APP,True)]
    found=[]
    while stack:
        for p in stack.pop().iterdir():
            name=p.relative_to(APP).as_posix()
            if p.is_dir():
                need(name in ('spanver','spanver/_rules53','spanver/lt'),'unexpected directory')
                stack.append(safe(p,True))
            else:
                need(name in index,'unexpected file')
                file(p,index[name])
                found.append(name)
    need(sorted(found)==sorted(index),'file list')
    paths={'310':Path(os.environ['CP65_PY10']),'312':Path(sys.executable)}
    need(all(sha(p.read_bytes())==PYHASH[v] for v,p in paths.items()),'Python versions')
    info=dict(schema='CP65.1',synthetic=True,official=False,zip=ZIP,receipt=REC,members=MEMBERS,manifest=meta['manifest'],
              count=len(found),expanded=APP.relative_to(W).as_posix(),programs={**CONTROL,'collect.py':sha(Path(__file__).read_bytes())},
              python=PYHASH,versions=VERSION,queue=schedule(),name=meta['recipe']['method'])
    return info,paths,sorted(index)
def child_env(keys,py):
    keep={'SYSTEMROOT','WINDIR','COMSPEC','NUMBER_OF_PROCESSORS','PROCESSOR_ARCHITECTURE','PROCESSOR_IDENTIFIER',
          'PROGRAMFILES','PROGRAMFILES(X86)','SYSTEMDRIVE','PATHEXT','TEMP','TMP','TMPDIR','APPDATA','LOCALAPPDATA','XDG_CACHE_HOME','PIP_CACHE_DIR'}
    env={k:v for k,v in os.environ.items() if k.upper() in keep}
    env.update(USERPROFILE=str(TOP/'scratch'),HOME=str(TOP/'scratch'),PYTHONNOUSERSITE='1',PYTHONDONTWRITEBYTECODE='1',
               PATH=str(py.parent)+os.pathsep+os.path.join(os.environ['SystemRoot'],'System32'),COLD65_ALLOWED=';'.join(keys))
    return env
def batch(tag):
    need(re.fullmatch('[a-z0-9-]{2,20}',tag),'tag')
    info,paths,keys=authenticate()
    folder=TOP/('run-'+tag)
    folder.mkdir(exist_ok=False)
    active='startup'
    rows=[]
    try:
        start=put(folder/'start.json',js(dict(utc=now(),**info)))
        for spec in info['queue']:
            active=spec['identifier']
            abi,case,mode=(spec[k] for k in ('abi','case','mode'))
            py=paths[abi]
            cmd=[str(py),'-I','-B','-S','-X','utf8']
            if mode=='importtime':cmd.extend(['-X','importtime'])
            cmd.extend([str(TOP/'probe.py'),case,mode])
            p=subprocess.run(cmd,cwd=APP,env=child_env(keys,py),stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,creationflags=subprocess.CREATE_NO_WINDOW,timeout=30)
            err=put(folder/(active+'.log'),p.stderr)
            out=put(folder/(active+'.json'),p.stdout)
            need(p.returncode==0,'child exit '+str(p.returncode))
            row=json.loads(p.stdout)
            need(row['mode']==mode and row['python']==VERSION[abi] and row['case']==case,'child identity')
            need(p.stderr.count(b'@@CP65_START@@')==p.stderr.count(b'@@CP65_STOP@@')==1,'time markers')
            rows.append(dict(**spec,stdout=out,stderr=err,exit=p.returncode))
        active='closing'
        need(authenticate()==(info,paths,keys),'package or controls changed')
        digest=put(folder/'receipt.json',js(dict(finished=now(),start=start,synthetic=True,official=False,rows=rows)))
        print(digest,len(rows),flush=True)
    except BaseException as exc:
        put(folder/'failed.json',js(dict(failed=now(),phase=active,reason=str(exc)[:300],finished=len(rows))))
        raise
if __name__=='__main__':
    if sys.argv[1:]==['inspect']:
        info,_,_=authenticate()
        print(sha(js(info)),info['count'],info['name'])
    elif len(sys.argv)==3 and sys.argv[1]=='run':batch(sys.argv[2])
    else:raise SystemExit('inspect | run UNIQUE-TAG')
