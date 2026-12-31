"""N65.1. Authenticated win64 source gate. No imports from the candidate or the project source tree."""
from pathlib import Path,PurePosixPath
import sys,os,zipfile,hashlib,stat,io,ast,re,json,struct,datetime,math,importlib.util
ROOT=Path('F:/Smarty_Chumkov_work')
W=ROOT/'work/w65'
HERE=W/'native'
BUILD=ROOT/'work/w63/code/nativebuild63.py'
ENTRY=ROOT/'work/repo/tools/exe_entry.py'
CP=ROOT/'resources/build310/tools/python.exe'
SITE=CP.parent/'Lib/site-packages'
PINNED={
  "resources/build310/tools/python.exe": "3cce33d75d6fdae4e004d0bdf149320b3147482a9caf370079dcb9c191a1b260",
  "resources/build310/tools/python310.dll": "14b06796f288bc6599e458fb23a944ab0c843e9868058f02a91d4606533505ed",
  "resources/build310/tools/Lib/site-packages/PyInstaller/archive/readers.py": "71cf3e02ff3c3617e0663920bf924cdc314dc93a4d8d04f41bba2a292d99eddd",
  "resources/build310/tools/Lib/site-packages/PyInstaller/loader/pyimod01_archive.py": "730dde64bc0589d9122f30ab6da1a316e7af9718f14808b4d8483f4b67ae6d6c",
  "resources/build310/tools/Lib/site-packages/PyInstaller/__init__.py": "fd4250bcfe5037cc4ba20845c5c78d2d3912baa0dc3fc9865899865dbec82485",
  "resources/build310/tools/Lib/site-packages/PyInstaller/bootloader/Windows-64bit-intel/run.exe": "28446d509ba7d14f9cf6ba0920da7dd81f9b06ee091a277e4e99edcc72d77f4d",
  "resources/build310/tools/Lib/site-packages/PyInstaller/archive/writers.py": "ef422bc35c25a85a6d361615a63488f8d885dec1f11e9f03f8fdc76393eb8af4",
  "work/w63/code/nativebuild63.py": "dd76371f3c6f1e8bccd494e4a32c4bc020f36253dedc7c93756139ade2b9e1c0",
  "work/repo/tools/exe_entry.py": "1336da9be37c73207547b8ceef127c97f9635f074a324cf437011228fc413c37",
  "work/w64/review/Session64.ps1": "faaf1c9e4b3dd0a2f82d8d1e74d154c7585f36882951a3e10bc76484e6c57fca",
  "work/w65/package/plan.md": "06757806b79ec62dbde5872966e8115233797cc8a7d3ff6eddc20317520af52b"
}
BASE_SHA='ce8f49fbac53deb014b01cfa1e20877f6cd415cc890d494ea9267d47d0458a5b'
INDEX='SHA256SUMS.txt'
ARCHIVE='spanver-0.2.3+rule53.zip'
EXE='spanver-0.2.3.exe'
ZIP_MAX=600_000
EXE_MAX=9_000_000
REGISTERED='3e4fde5b9e48cf9b6541c4c398ff9f665e6d70c92beedfe40747905b450acfa3'
VERSIONS={'PyInstaller':'6.11.1','setuptools':'80.10.2','pyinstaller-hooks-contrib':'2026.11',
    'packaging':'26.4','altgraph':'0.17.5','pefile':'2023.2.7','pywin32-ctypes':'0.2.3'}
EXCLUDED=('torch','transformers','numpy','sklearn','pyarrow')
BUILD_VERSIONS=['3.10.11','6.11.1','80.10.2','2026.11']
FLAGS=['--noconfirm','--onefile','--console','--noupx','--name','spanver','--paths','.','--collect-data','spanver']
for _name in EXCLUDED:FLAGS.extend(['--exclude-module',_name])
EPOCH=int(datetime.datetime(2026,12,26,tzinfo=datetime.timezone.utc).timestamp())
BAD=re.compile(r'(?i)(?:^|[/_.-])(?:val|held|protected|dataset|test301|semantic|artifacts|extra|M7|M8|gold|splits[.]json)(?:\d|[/_.-]|$)|[.](?:jsonl|parquet|ndjson|csv|tsv)(?:[.]|$)')
EXT=re.compile(r'spanver/(?:_rules53/)?[A-Za-z0-9_][A-Za-z0-9_.-]*[.](?:py|json|zlib)')
LOCKED={'spanver/web.py','spanver/api.py','spanver/cli.py','spanver/__main__.py','spanver/__init__.py','spanver/splits.py'}
FEATURE='spanver/feat65.py'
CLIENTS=('spanver/web.py','spanver/api.py','spanver/cli.py','spanver/__main__.py','spanver/__init__.py')
EXCLUDE={'dataset','datasets','val','test301','held','heldout','private','gold','train','splits','corpus','m7','m8','semantic','protected','artifacts'}
H=lambda b:hashlib.sha256(b).hexdigest()
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def need(ok,msg):
    if not ok:raise ValueError(msg)
def strict(x):
    def unique(pairs):
        need(len(dict(pairs))==len(pairs),'duplicate JSON key')
        return dict(pairs)
    def ignore(k):raise ValueError('non-finite JSON')
    return json.loads(x,object_pairs_hook=unique,parse_constant=ignore)
def js(d):return json.dumps(d,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def stamp(d):return H(js(d))
def digest(s):return isinstance(s,str) and bool(re.fullmatch('[a-f0-9]{64}',s))
def clean(p,root=ROOT,folder=False):
    p=Path(p)
    need(p.is_absolute() and root.is_relative_to(ROOT) and p.is_relative_to(root) and p.resolve(strict=True)==p,'origin')
    parts=p.relative_to(ROOT).parts
    need(all(n not in ('..','.') and not n.endswith(('.',' ')) and ':' not in n for n in parts),'path')
    for x in [ROOT]+[ROOT.joinpath(*parts[:i]) for i in range(1,len(parts)+1)]:
        s=x.lstat()
        need(not(s.st_file_attributes&stat.FILE_ATTRIBUTE_REPARSE_POINT),'reparse')
        if x==p and not folder:need(stat.S_ISREG(s.st_mode) and s.st_nlink==1,'regular single-link file')
        else:need(stat.S_ISDIR(s.st_mode),'directory')
    return p
def content(p,expected=None,cap=24_000_000):
    p=clean(p)
    need(0<=p.stat().st_size<=cap,'input size')
    raw=p.read_bytes()
    if expected is not None:need(digest(expected) and H(raw)==expected,'SHA discrepancy '+p.name)
    return raw
def local(p,expected=None,cap=24_000_000):
    return content(clean(p,HERE),expected,cap)
def read(p):return strict(local(p))
def put(p,raw):
    clean(p.parent,HERE,True)
    need(p.name not in ('.','..') and ':' not in p.name and not p.exists(),'new file only')
    with p.open('xb') as f:
        f.write(raw)
        f.flush()
        os.fsync(f.fileno())
    result=H(raw)
    local(p,result)
    return result
def emit(p,item):return put(p,js(item)+b'\n')
def mkdir(p):
    clean(p.parent,HERE,True)
    need(not p.exists() and ':' not in p.name and p.name not in ('..','.'),'new directory only')
    p.mkdir()
    return clean(p,HERE,True)
def js_fields(src):
    out={}
    for x in ast.parse(src).body:
        if isinstance(x,ast.Assign) and len(x.targets)==1 and isinstance(x.targets[0],ast.Name) and x.targets[0].id in ('PAGE','LIMIT','BACKENDS','__version__'):
            k=x.targets[0].id
            need(k not in out,'repeated literal')
            out[k]=ast.literal_eval(x.value)
    return out
def changed_name(k):
    if not isinstance(k,str) or k in LOCKED or BAD.search(k):return False
    if k in ('README.txt',INDEX):return True
    if not EXT.fullmatch(k) or '..' in k or len(k)>176:return False
    leaf=k.split('/')[-1].lower()
    stem=leaf.split('.')[0]
    return not (stem in {'con','prn','aux','nul'} or re.fullmatch(r'(?:com|lpt)\d',stem) or
                set(re.split(r'[^a-z0-9]+',leaf)) & EXCLUDE)
def exact_delta(original,proposal,sha):
    need(type(proposal) is dict and set(proposal)=={'schema','baseline','zip','files'} and
         proposal['schema']=='client-delta.2' and proposal['baseline']==BASE_SHA and
         digest(sha) and proposal['zip']==sha and sha!=BASE_SHA,'approval identity')
    changes=proposal['files']
    need(type(changes) is dict and {INDEX,FEATURE,'spanver/product.py'}<=set(changes),'explicit product, feat65 and manifest')
    for k,v in changes.items():
        need(changed_name(k) and digest(v) and v!=original.get(k),'invalid change name or SHA')
    expanded={**original,**changes}
    need(len(expanded)==len(set(k.casefold() for k in expanded)),'member-name collision')
    need(all(expanded[n]==original[n] for n in LOCKED),'immutable client')
    return expanded,changes
def exact_names(names,expected):
    need(len(names)==len(set(k.casefold() for k in names))==len(expected) and set(names)==set(expected),'ZIP inventory')
RULE='spanver/rule53.py'
def rule_name(raw):
    tree=ast.parse(raw,filename=RULE)
    stores=[node for node in ast.walk(tree) if isinstance(node,ast.Name) and node.id=='NAME' and isinstance(node.ctx,(ast.Store,ast.Del))]
    matches=[node for node in tree.body if isinstance(node,ast.Assign) and len(node.targets)==1 and isinstance(node.targets[0],ast.Name)
             and node.targets[0].id=='NAME' and isinstance(node.value,ast.Constant)]
    need(len(stores)==len(matches)==1,'unique module-level literal NAME required')
    name=matches[0].value.value
    need(type(name) is str and name and name==name.strip() and name.isprintable(),'invalid rule variant')
    return name

def pinned(p):
    return PINNED[p.relative_to(ROOT).as_posix()]
def environment():
    need(os.name=='nt' and __debug__ and sys.version_info[:3]==(3,10,11) and sys.flags.no_site and sys.flags.isolated
        and sys.flags.dont_write_bytecode and sys.flags.utf8_mode and Path(sys.executable)==CP,'isolated CPython 3.10.11')
    need(Path(__file__).resolve().parent==HERE and Path(os.environ['WORK65'])==W and clean(HERE,ROOT,True)==HERE,'root')
    need(not os.environ.get('PYTHONPATH') and not (HERE/'__pycache__').exists(),'paths')
    for k in ('TEMP','TMP','TMPDIR','LOCALAPPDATA','APPDATA','XDG_CACHE_HOME','PIP_CACHE_DIR'):
        need(clean(Path(os.environ[k]),HERE,True)==HERE/'scratch','temp context')
    for k,h in PINNED.items():content(ROOT/k,h)
    if str(SITE) not in sys.path:sys.path.append(str(SITE))
    from importlib.metadata import distribution
    for k,v in VERSIONS.items():
        d=distribution(k)
        need(d.version==v and Path(d.locate_file('')).resolve()==SITE,'dependency '+k)
    from PyInstaller.archive import readers
    from PyInstaller.loader import pyimod01_archive as loader
    for mod,part in ((readers,'archive/readers.py'),(loader,'loader/pyimod01_archive.py')):
        p=SITE/'PyInstaller'/part
        need(Path(mod.__file__)==p,'reader origin')
        content(p,pinned(p))
    ensure_no_app()
    return readers.CArchiveReader
def ensure_no_app():
    need(not any(n=='spanver' or n.startswith('spanver.') for n in sys.modules),'package imported')
def guard(event,args):
    if event in ('socket.connect','socket.bind','socket.sendto','socket.getaddrinfo','socket.gethostbyaddr','socket.gethostbyname'):
        raise PermissionError('network unavailable')
    if event=='import' and (args[0]=='spanver' or args[0].startswith('spanver.')):raise PermissionError('no application import')
    if event in ('os.system','os.startfile','os.posix_spawn','os.exec','os.spawn'):
        raise PermissionError('unapproved command')
    if event=='subprocess.Popen':
        exe,cmd,cwd,env=args
        need(PERMITTED and (exe is None or Path(exe)==CP) and type(cmd) is str and cwd and env,
             'only nativebuild63.one may invoke build Python here')
        want_cmd,want_dir,want_env=PERMITTED[0]
        need(cmd==want_cmd and Path(cwd)==want_dir and env==want_env,'unexpected builder command')
        PERMITTED.pop(0)
PERMITTED=[]
def commands(stage,env):
    import subprocess
    tree=ast.parse(content(BUILD,pinned(BUILD)))
    text,=[n.value.value for n in ast.walk(tree) if isinstance(n,ast.Assign)
           and isinstance(n.targets[0],ast.Name) and n.targets[0].id=='get_versions']
    need(text.startswith('import sys,PyInstaller,importlib.metadata as md'),'metadata query')
    a=[CP,'-I','-B','-X','utf8','-c',text]
    b=[CP,'-s','-B','-X','utf8','-m','PyInstaller',*FLAGS,
       '--specpath',stage/'spec','--distpath',stage/'dist','--workpath',stage/'build',stage/'exe_entry.py']
    return [(subprocess.list2cmdline(a),stage,env),(subprocess.list2cmdline(b),stage/'src',env)]
def path_input(expanded):
    p=Path(expanded)
    need(p.is_absolute() and p.is_relative_to(W) and not p.is_relative_to(HERE)
         and p.parts[-2:]==('copy-1','expanded'),'use an absolute copy-1/expanded under WORK65')
    rel=p.relative_to(W)
    need(not BAD.search(rel.as_posix()) and all(re.fullmatch('[A-Za-z0-9_+.-]+',x)
         and x not in ('.','..') and not (set(re.split(r'[^a-z0-9]+',x.lower()))&EXCLUDE)
         for x in rel.parts),'input scope')
    return clean(p,W,True)
def same_tree(path,files):
    clean(path,ROOT,True)
    todo=[path]
    wanted={PurePosixPath(k).parent.as_posix() for k in files}
    wanted={str(v) for k in wanted for v in [PurePosixPath(k),*PurePosixPath(k).parents]}
    seen=set()
    while todo:
        for f in todo.pop().iterdir():
            k=f.relative_to(path).as_posix()
            st=f.lstat()
            need(not st.st_file_attributes&stat.FILE_ATTRIBUTE_REPARSE_POINT,'links not permitted')
            if stat.S_ISDIR(st.st_mode):
                need(k in wanted,'extra directory')
                todo.append(f)
            else:
                need(k in files and k not in seen,'unlisted file')
                need(content(f,cap=len(files[k]))==files[k],'expanded member differs '+k)
                seen.add(k)
    need(seen==set(files),'missing files')
def unpacked(blob,index):
    need(0<len(blob)<=ZIP_MAX,'ZIP limit')
    with zipfile.ZipFile(io.BytesIO(blob)) as z:
        exact_names(z.namelist(),index)
        need(not z.comment and sum(x.file_size for x in z.infolist())<=16_000_000,'archive volume')
        files={}
        for item in z.infolist():
            n=item.filename
            need(n.isascii() and not BAD.search(n) and n==item.orig_filename and all(x not in ('..','.','') for x in n.split('/'))
                 and not PurePosixPath(n).is_absolute() and not item.is_dir() and not item.flag_bits&1
                 and item.compress_type in (zipfile.ZIP_STORED,zipfile.ZIP_DEFLATED)
                 and not stat.S_ISLNK(item.external_attr>>16),'invalid ZIP member')
            data=z.read(item)
            need(H(data)==index[n],'ZIP member '+n)
            files[n]=data
    need(files[INDEX]==''.join(index[p]+'  '+p+'\n' for p in sorted(index) if p!=INDEX).encode('ascii'),'manifest bytes')
    need(js_fields(files['spanver/__init__.py'])=={'__version__':'0.2.3'},'package version')
    need(js_fields(files['spanver/product.py'])=={'LIMIT':2000000,'BACKENDS':('compact','model','lexical')},'API')
    return files
def fields(rec,files,delta,zip_hash,size):
    recipe=rec['recipe']
    variant=rule_name(files[RULE])
    need(rec['zip']==zip_hash and rec['zip_ok'] is True and rec['bytes']==size and
         rec['margin']==ZIP_MAX-size>=0 and rec['files']==len(files) and rec['delta']==len(delta),'receipt dimensions')
    for key,name in [('manifest',INDEX),('code','spanver/product.py'),('active_config',RULE),('web','spanver/web.py')]:
        need(rec[key]==H(files[name]),'receipt '+key)
    need(recipe['baseline']==BASE_SHA and recipe['method']==variant and recipe['route']==rec['mode'],'recipe identity')
    need(all(digest(rec[k]) for k in ('config','builder','members','approved')),'receipt hashes')
    need(type(recipe.get('fold')) in (str,int),'fold identity')
    return variant
def load_input(expanded,zip_hash,receipt_hash):
    need(digest(zip_hash) and digest(receipt_hash) and zip_hash!=BASE_SHA,'trusted SHA256 required')
    location=path_input(expanded)
    parent=location.parent
    rec=strict(content(parent/'receipt.json',receipt_hash,128_000))
    need(digest(rec['members']) and digest(rec['approved']) and rec['zip']==zip_hash,'receipt binding')
    approval=strict(content(parent/'approval.json',rec['approved'],65536))
    base=strict(local(HERE/'base-members.json',REGISTERED))
    need(len(base)==96 and all(digest(v) for v in base.values()),'prior membership')
    index,delta=exact_delta(base,approval,zip_hash)
    members=strict(content(parent/'members.json',rec['members'],256_000))
    need(index==members,'declared and approved members')
    blob=content(parent/ARCHIVE,zip_hash,ZIP_MAX)
    files=unpacked(blob,index)
    variant=fields(rec,files,delta,zip_hash,len(blob))
    same_tree(location,files)
    summary=dict(expanded=location.relative_to(W).as_posix(),source=ARCHIVE,zip=zip_hash,zip_bytes=len(blob),
                 zip_receipt=receipt_hash,manifest=H(files[INDEX]),members=rec['members'],approval=rec['approved'],
                 bytes_expanded=sum(map(len,files.values())),recipe=stamp(rec['recipe']),fold=rec['recipe']['fold'],
                 method=variant,config=rec['config'],mode=rec['mode'],files=len(files),code=rec['code'],
                 active_config=rec['active_config'],version='0.2.3',web=rec['web'],delta=delta)
    return summary,files,blob
