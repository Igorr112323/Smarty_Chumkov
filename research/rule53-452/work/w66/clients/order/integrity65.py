"""C66.452. Read application files only after an independent exact SHA and positive inventory."""
from pathlib import Path,PurePosixPath
import sys,os,zipfile,hashlib,stat,io,ast,re,json,struct,datetime,math
from collections import Counter
ROOT=Path('F:/Smarty_Chumkov_work')
W=ROOT/'work/w66'
HERE=W/'clients/order'
AUTH='aa49f90a746894101861532f622afc8b5bdf160bd4b70a8edf6a77400dea9343'
CLIENT_PATCH='e4ce85ec415c0358daf50c94c56449d8e066462b529a95a4651bc86eac574148'
INDEX='SHA256SUMS.txt'
REGISTERED='3e4fde5b9e48cf9b6541c4c398ff9f665e6d70c92beedfe40747905b450acfa3'
PY={'zip310':'3cce33d75d6fdae4e004d0bdf149320b3147482a9caf370079dcb9c191a1b260',
    'zip312':'c42d93504af87179011bdf7cbd81a1fd1e834ce8df36e49e34f12148e32c368d'}
ACTUAL={'zip310':(3,10,11),'zip312':(3,12,14)}
WEB={'node':'b29e0c4f4f9ebcd1aabc5824a0ac8993b407733c3531d6f486bcc0f39051c484',
     'browser':'ce4635cd0e5dc0e21494542a701f347e91c1f1d821970578d97ed8df4ced50ef',
     'inventory':'cc2b91665bdd1c3f8748b18444c48b92972906916d0a662d773a2c17d6da5597'}
BAD=re.compile(r'(?i)(?:^|[/_.-])(?:val|held|protected|dataset|test301|semantic|artifacts|extra|M7|M8|gold|splits[.]json)(?:\d|[/_.-]|$)|[.](?:jsonl|parquet|ndjson|csv|tsv)(?:[.]|$)')
EXT=re.compile(r'spanver/(?:_rules53/)?[A-Za-z0-9_][A-Za-z0-9_.-]*[.](?:py|json|zlib)')
LOCKED={'spanver/web.py','spanver/api.py','spanver/cli.py','spanver/__main__.py','spanver/__init__.py','spanver/splits.py'}
FEATURE='spanver/feat65.py'
CLIENTS=('spanver/web.py','spanver/api.py','spanver/cli.py','spanver/__main__.py','spanver/__init__.py')
EXCLUDE={'dataset','datasets','val','test301','held','heldout','private','gold','train','splits','corpus','m7','m8','semantic','protected','artifacts'}
LOCAL=('127.0.0.1',8765)
ORIGIN='http://127.0.0.1:8765'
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
def selection(p,ext,expected,cap):
    p=Path(p)
    need(p.is_absolute() and (p.is_relative_to(W)),'must be F wave66')
    need(not BAD.search(p.as_posix()) and p.suffix.lower()==ext and digest(expected),'outside scope or missing SHA')
    return content(p,expected,cap)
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
def staged_rule(root,identity):
    need(not identity['technical'] and identity['rule_source']==identity['files'][RULE],'variant binding')
    variant=rule_name(local(root/'package'/RULE,identity['rule_source']))
    need(variant==identity['rule_variant'],'variant changed since admission')
    return variant
def auth():
    here=W/'qa'
    need(not (here/'__pycache__').exists(),'qa cache')
    source=content(here/'approval452.py',AUTH)
    import types
    mod=types.ModuleType('approval452')
    mod.__file__=str(here/'approval452.py')
    exec(compile(source,mod.__file__,'exec'),mod.__dict__)
    mod.input_checks()
    return mod
def registered(tag,sha):
    need(re.fullmatch('a[0-9]+',tag)and digest(sha),'official product lock only')
    binding=auth()
    q,folder,rec,index,exe,proof=binding.approved(tag,sha)
    need(len(index)==126 and rec['zip']==q['zip']and proof['exe']==q['exe'],'source identity')
    return q,folder/binding.ARCH,index,exe
def archive(path,sha,approval=None,approval_sha=None):
    q,actual,index,native_path=registered(approval,approval_sha)
    need(path==actual and sha==q['zip'],'named archive')
    blob=selection(path,'.zip',sha,600000)
    tech=False
    changes=strict(selection(path.parent/'approval.json','.json',strict(content(path.parent/'receipt.json',q['receipt']))['approved'],65536))['delta']
    need(len(changes)==7 and all(index[k]==v for k,v in changes.items()),'frozen delta')
    need(all(changed_name(k) for k in changes),'approved names only')
    candidate=True
    with zipfile.ZipFile(io.BytesIO(blob)) as z:
        names=z.namelist()
        exact_names(names,index)
        need(not z.comment and sum(x.file_size for x in z.infolist())<=16_000_000,'ZIP volume')
        files={}
        for row in z.infolist():
            k=row.filename
            need(not BAD.search(k) and k==row.orig_filename and all(x not in ('.','..','') for x in k.split('/')) and
                 not PurePosixPath(k).is_absolute() and not row.is_dir() and not row.flag_bits&1 and
                 row.compress_type in (zipfile.ZIP_STORED,zipfile.ZIP_DEFLATED) and not stat.S_ISLNK(row.external_attr>>16),'member')
            data=z.read(row)
            need(H(data)==index[k],'member hash')
            files[k]=data
    need(files[INDEX]==''.join(index[p]+'  '+p+'\n' for p in sorted(index) if p!=INDEX).encode('ascii'),'embedded inventory')
    need(js_fields(files['spanver/__init__.py'])=={'__version__':'0.2.3'},'version')
    need(js_fields(files['spanver/product.py'])=={'LIMIT':2000000,'BACKENDS':('compact','model','lexical')},'api')
    page=js_fields(files['spanver/web.py'])['PAGE'].encode()
    for k in changes:
        if k.endswith('.py'):ast.parse(files[k],filename=k)
    origin=strict(local(HERE/'members65.json',REGISTERED))
    need(index['spanver/splits.py']==origin['spanver/splits.py']and index['spanver/web.py']==CLIENT_PATCH,'locked source')
    need(index[FEATURE]=='fde361fac65b1fce4d3da473842ed9fe399ebdfc458b06ef6cc322087f96938d','feature origin')
    origin['spanver/web.py']=CLIENT_PATCH
    immutable={n:H(files[n]) for n in CLIENTS}
    need(immutable=={k:origin[k] for k in CLIENTS},'exact client code')
    out=dict(technical=tech,zip=sha,zip_bytes=len(blob),entry_count=len(files),version='0.2.3',files=index,
             rule_variant=rule_name(files[RULE]) if candidate else None,rule_source=index[RULE],
             binding=approval_sha,declared_changes=changes,page=H(page),web=index['spanver/web.py'],
             clients=immutable,http_server=immutable['spanver/api.py'],feature_file=index.get(FEATURE),
             evidence34=index['spanver/evidence34.py'],version_source=immutable['spanver/__init__.py'])
    return files,out
def native(p,sha):
    raw=selection(p,'.exe',sha,9_000_000)
    need(raw[:2]==b'MZ' and len(raw)>2048,'DOS header')
    off=struct.unpack_from('<I',raw,60)[0]
    need(raw[off:off+6]==b'PE\0\0d\x86' and raw[off+24:off+26]==b'\x0b\x02','Windows x64 PE')
    need(b'MEI\014\013\012\013\016' in raw,'PyInstaller package marker')
    return raw
def environment():
    need(os.name=='nt' and sys.flags.no_site and sys.flags.isolated and sys.flags.utf8_mode and sys.dont_write_bytecode and __debug__,'isolated Python')
    need(HERE==Path(__file__).resolve().parent and Path(os.environ['WORK66'])==W,'workspace')
    for k in ('TMP','TEMP','TMPDIR','APPDATA','LOCALAPPDATA','PIP_CACHE_DIR','XDG_CACHE_HOME'):
        need(clean(Path(os.environ[k]),HERE,True)==HERE/'scratch','local temporary folders')
    need(not os.environ.get('PYTHONPATH') and not (HERE/'__pycache__').exists(),'controller paths')
    need(sys.version_info[:3]==ACTUAL['zip312'] and H(Path(sys.executable).read_bytes())==PY['zip312'],'primary interpreter')
def interpreter(mode):
    if mode=='zip310':
        p=ROOT/'resources/build310/tools/python.exe'
        need(Path(os.environ['PY10'])==p,'CP310 path')
        content(p,PY[mode])
    else:
        need(mode=='zip312','version')
        p=Path(sys.executable)
        need(H(p.read_bytes())==PY[mode],'CP312 SHA')
    return p
def browser_env():
    node=Path(os.environ['NODE63'])
    need(node.is_absolute() and node.resolve()==node and H(node.read_bytes())==WEB['node'],'node')
    p=ROOT/'resources/web-tests/chromium_headless_shell-1234/chrome-headless-shell-win64/chrome-headless-shell.exe'
    need(Path(os.environ['WEBENGINE63'])==p,'browser path')
    content(p,WEB['browser'],400_000_000)
    lib=ROOT/'work/w64/clients/deps/node_modules'
    need(Path(os.environ['PW_DIR63'])==lib and clean(lib,ROOT,True)==lib,'playwright')
    table=strict(content(ROOT/'work/w64/clientsnext/deps/copy.json',WEB['inventory']))['files']
    found={}
    for key in ('playwright','playwright-core'):
        for f in clean(lib/key,lib,True).rglob('*'):
            if f.is_file():found[f.relative_to(lib).as_posix()]=H(content(clean(f,lib)))
    need(found==table and bool(found),'Playwright inventory')
    return WEB
def show_error(e):
    import traceback
    frame=traceback.extract_tb(e.__traceback__)[-1]
    return dict(type=type(e).__name__,reason=str(e)[:370],source=Path(frame.filename).name,line=frame.lineno)
def net_guard(event,args):
    if event in ('socket.connect','socket.bind','socket.sendto') and args[-1]!=LOCAL:raise PermissionError('local endpoints only')
    if event=='socket.getaddrinfo' and args[:2]!=LOCAL:raise PermissionError('resolution disabled')
    if event in ('socket.gethostbyname','socket.gethostbyaddr') and args[0] not in ('127.0.0.1','localhost'):raise PermissionError('non-local name')
def unpack(files,place):
    root=mkdir(place/'package')
    for rel,blob in files.items():
        target=root/rel
        d=root
        for s in PurePosixPath(rel).parent.parts:
            d=d/s
            if not d.exists():mkdir(d)
        put(target,blob)
    return root
def inventory(root):
    clean(root,HERE,True)
    return {k.relative_to(root).as_posix():H(local(k)) for k in root.rglob('*') if k.is_file()}
