"""Static identity checks. No imports from the release or data loaders."""
import ast,ctypes,datetime,hashlib,json,os,re,shutil,stat,sys,zipfile
from pathlib import Path
HERE=Path(__file__).resolve().parent
WORK=HERE.parent
BASE=WORK.parents[1]
ROOT=BASE/'work/repo'
PROTOCOL='1.0.0'
HASH=lambda b:hashlib.sha256(b).hexdigest()
REFERENCE='419d28df1a462b5035b113ad67619c1ea0638a6721b59794d89ace0112572237'
BASE_WEB='8d7047fcecc16031d78cb6dfb12e517ed0390e9c8ca1bd9dc75a685a037ca1a2'
TECH_WEB='7908603b33208a0871cf653bf10961e2e7c2398b824cf6c5f92eb0fdca0d6944'
CLIENTS={
  'cli.py':'e6800f24e5b1027bce6dcf2e428eb3feb110733efe38af3e8e2b399924d01f62',
  'api.py':'7452c0c32c328199ead4691902bd9a6265bd4cb2927a2827b01f115157ec4fe3',
  '__main__.py':'935a1c1166b0c1ea35a82256345000bf2c73ded718d77773bc27a71ecce28f7d',
  'update.py':'67e8be95760f8c9d62c2741cd402f0e2d5d866582b3380243ed8b77931fa1087'}
PYHASH={
 '3.10.11':'3cce33d75d6fdae4e004d0bdf149320b3147482a9caf370079dcb9c191a1b260',
 '3.12.14':'c42d93504af87179011bdf7cbd81a1fd1e834ce8df36e49e34f12148e32c368d',
 '3.11.9':'5f7b89a612c9b8af1d6456cdfcd1dbe5ca630849e79aebced9bee9a6694952ec',
 '3.13.17':'7c2fc2b303a4ee3cc14cc17b47bc6e8bca98c78792edd123b846a560da44b203',
 '3.14.11':'fc50e7da042c5afdf66de615ddeb8aeea12bbfe098edd81b82340dbd9d8d0da6',
 '3.15.3':'095bd96a1ed7aa196be8dfd6cee4d72b947e833c3688ae48a263dafd95aac88b'}
PRIMARY=('3.10.11','3.12.14')
NAMES=('plan.md','registration.json','plan-amendment.md','deps64.py','deps/copy.json','specimens64.py','owner64.py','direct64.py',
       'static64.py','calls64.py','session64.py','client64.py','browser64.cjs','verify64.py',
       'plan-next.md','next.json','prepare.py','page_assertions.py','analysis/summary64.py','web.diff','static.diff')
WEBHASH={
 'node':'b29e0c4f4f9ebcd1aabc5824a0ac8993b407733c3531d6f486bcc0f39051c484',
 'browser':'ce4635cd0e5dc0e21494542a701f347e91c1f1d821970578d97ed8df4ced50ef',
 'playwright/package.json':'ca170ec143a88ed3043ac953eb3b2377b2b97304104f4e1e23316684ce2c35af',
 'playwright/index.js':'4e98f65f0a9d9bcab8cffc0c5cfdd87fd3f5b0be74fc494ff166a466b204cd44',
 'playwright-core/package.json':'07c47543631fef9508760365dee9fbe958c562093ec8d122543949ed231f233f',
 'playwright-core/index.js':'a58fb2cec4293e7dcf73c58a179898a4f3986666451a19da4e731fa3af63265b'}
def now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()
def js(x):
    return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode('utf8')
def read(p):
    return json.loads(Path(p).read_bytes())
def digest(x):return HASH(js(x))
def sha(p):
    with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def no_link(x):
    st=x.lstat()
    assert not x.is_symlink() and not(st.st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT)
    assert stat.S_ISDIR(st.st_mode) or stat.S_ISREG(st.st_mode)
    if stat.S_ISREG(st.st_mode):assert st.st_nlink==1
def checked(p,root=HERE):
    p=Path(p)
    assert p.is_absolute() and p.resolve()==p and root.drive.upper()=='F:' and p.is_relative_to(root)
    current=root
    no_link(current)
    for name in p.relative_to(root).parts:
        assert name not in ('','.','..') and ':' not in name and not name.endswith(('.',' '))
        current=current/name
        if current.exists():no_link(current)
    return p
def ensure_dir(path,*,fresh=True):
    p=checked(path)
    p.mkdir(parents=True,exist_ok=not fresh)
    assert p.is_dir()
    return checked(p)
def put(path,content):
    p=checked(path)
    assert not p.exists()
    if not p.parent.exists():ensure_dir(p.parent,fresh=False)
    with p.open('xb') as f:
        f.write(content);f.flush();os.fsync(f.fileno())
    assert sha(p)==HASH(content)
    return HASH(content)
def emit(path,record):
    return put(path,js(record)+b'\n')
def inventory(root):
    checked(root)
    output={}
    for folder,dirs,files in os.walk(root,followlinks=False):
        for name in dirs+files:no_link(Path(folder)/name)
        for name in sorted(files):
            path=Path(folder)/name
            output[path.relative_to(root).as_posix()]=sha(path)
    assert output
    return output
def specimen_descriptors():
    import specimens64
    return specimens64.descriptors()
def assert_pins():
    assert __debug__ and os.name=='nt' and sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode
    assert sys.version_info[:3]==(3,12,14)
    assert BASE==Path('F:/Smarty_Chumkov_work') and HERE==BASE/'work/w64/clientsnext'
    assert not HERE.is_symlink() and checked(HERE,BASE)
    for k in ('TMP','TEMP','TMPDIR','APPDATA','LOCALAPPDATA','XDG_CACHE_HOME','PIP_CACHE_DIR'):
        assert Path(os.environ[k]).resolve().is_relative_to(BASE/'scratch')
    pins=read(HERE/'registration.json')
    assert sha(HERE/'registration.json')==REFERENCE and pins['protocol_version']==PROTOCOL and pins['plan']==sha(HERE/'plan.md')
    for part,h in pins['references'].items():assert sha(BASE/part)==h,part
    for name,h in CLIENTS.items():assert sha(ROOT/'spanver'/name)==h
    assert sha(ROOT/'spanver/web.py')==BASE_WEB
    assert sha(WORK/'clients/manifest.json')=='2cdd9a01cffa5544cb858424773409946e776975deb6124f656a18c7b5b3a04d'
    assert sha(HERE/'plan-next.md')=='be3327ea8340c51e00cac8b27a27dfebf733223b168bde8ff323c60e7a221eb3'
    assert sha(ROOT/'tests/test_api.py')=='b4afa4c8a6e0dfeb066934a2ecef237349249441b4533b75c985cf304400bff7'
    assert sha(WORK/'webcompat/web.py')=='0eaefdc4466b3dc37241bd7691a7e7c863ba4a2b35d8d6083ca0459ecf1d6605'
    check_page((WORK/'webcompat/web.py').read_bytes(),False)
def resources():
    assert_pins()
    py={PRIMARY[0]:Path(os.environ['PY10']),PRIMARY[1]:Path(sys.executable)}
    root=BASE/'work/minors63-01'
    registration=BASE/'work/w63/publication/minors/registration.json'
    assert sha(registration)=='93cd38b6f610011de63358e5d99d522cc9978bcc1b66b8c507a9c911837fe0dd'
    stamps={}
    for row in read(registration)['archive']:
        name=row['python']
        assert name in PYHASH and row['filename']=='python.'+name+'.nupkg'
        archive=BASE/'resources/minor-python'/row['filename']
        assert sha(archive)==row['sha256']
        py[name]=root/name/'tools/python.exe'
        original={}
        with zipfile.ZipFile(archive) as z:
            for entry in z.infolist():
                if not entry.filename.startswith('tools/') or entry.is_dir():continue
                key=entry.filename
                assert '\\' not in key and '..' not in key and ':' not in key
                path=root/name/key
                assert path.resolve(strict=True)==path and not path.is_symlink()
                payload=HASH(z.read(entry))
                assert sha(path)==payload
                original[key]=payload
        actual={p.relative_to(root/name).as_posix() for p in (root/name/'tools').rglob('*') if p.is_file()}
        assert set(original)==actual
        stamps[name]={'archive':row['sha256'],'file_count':len(original),'manifest':digest(original)}
    assert {k:sha(p) for k,p in py.items()}==PYHASH
    node=Path(os.environ['NODE63'])
    browser=Path(os.environ['WEBENGINE63'])
    pw=WORK/'clients/deps/node_modules'
    assert sha(HERE/'deps/copy.json')=='cc2b91665bdd1c3f8748b18444c48b92972906916d0a662d773a2c17d6da5597'
    os.environ['PW_DIR63']=str(pw)
    assert pw.resolve()==pw and browser.resolve()==browser and pw.is_relative_to(BASE) and browser.is_relative_to(BASE)
    files={'node':node,'browser':browser,**{k:pw/k for k in WEBHASH if '/' in k}}
    assert {k:sha(p) for k,p in files.items()}==WEBHASH
    code={}
    for top in ['playwright','playwright-core']:
        for p in sorted((pw/top).rglob('*')):
            if p.is_file():
                assert not p.is_symlink() and p.resolve()==p
                code[p.relative_to(pw).as_posix()]=sha(p)
    assert code==read(HERE/'deps/copy.json')['files']
    return dict(versions=PYHASH,web=WEBHASH,extra_python=stamps,pw=digest(code),pw_files=len(code),
        playwright=read(pw/'playwright/package.json')['version']),py
def generated_manifest():
    tooling,_=resources()
    return dict(protocol_version=PROTOCOL,registration=REFERENCE,scripts={p:sha(HERE/p) for p in NAMES},
                tools=tooling,inputs=digest(specimen_descriptors()),experimental_only=True,external=False)
def findall(x):
    if isinstance(x,str):yield x
    elif isinstance(x,list):
        for t in x:yield from findall(t)
    elif isinstance(x,dict):
        for t in x.values():yield from findall(t)
def literal(code,name):
    values=[]
    for expr in ast.parse(code).body:
        if isinstance(expr,ast.Assign) and isinstance(expr.targets[0],ast.Name) and expr.targets[0].id==name:
            values.append(ast.literal_eval(expr.value))
    assert len(values)==1
    return values[0]
def interpreters():
    return {n:(Path(os.environ['PY10']) if n==PRIMARY[0] else Path(sys.executable) if n==PRIMARY[1] else BASE/'work/minors63-01'/n/'tools/python.exe') for n in PYHASH}
def check_page(web,original_xi):
    old=(ROOT/'spanver/web.py').read_bytes()
    assert HASH(old)==BASE_WEB and HASH(web)==(TECH_WEB if original_xi else '0eaefdc4466b3dc37241bd7691a7e7c863ba4a2b35d8d6083ca0459ecf1d6605')
    ref=literal(old,'PAGE')
    new=literal(web,'PAGE')
    if not original_xi:
        from page_assertions import check
        assert HASH(new.encode())=='daa79ee30409408a1e6a4b9930ade6a3f91490d40544d32b9fe84ed6594881e7'
        assert check(ROOT/'tests/test_api.py',new)['passed']==10
    body=lambda s:s[s.index('</style>'):s.index('<script>')]
    assert body(ref)==body(new)
    before=ref[:ref.index('</style>')]
    expected=before.replace('.details{display:grid;gap:8px}', '.details{display:grid;gap:8px;grid-template-columns:minmax(0,1fr)}')
    expected=expected.replace('.row{width:100%;','.row{min-width:0;width:100%;')
    expected=expected.replace('.row .quote{overflow:hidden;', '.row .quote{min-width:0;overflow:hidden;')
    assert expected==new[:new.index('</style>')]
    assert ref[ref.index('async function check()'):]==new[new.index('async function check()'):]
    return dict(base=BASE_WEB,web=HASH(web),body=HASH(body(ref).encode()),css=HASH(expected.encode()),
         page=HASH(new.encode()),static_same=True,css_technical=3,byte_identical=ref==new)
def specimens_zip(path,save=None):
    with zipfile.ZipFile(path) as z:
        assert len(z.infolist())<=150 and sum(e.file_size for e in z.infolist())<30_000_000
        names=set()
        for e in z.infolist():
            key=e.filename
            assert not e.is_dir() and not stat.S_ISLNK(e.external_attr>>16)
            assert re.fullmatch(r'[a-zA-Z0-9_.\-/]+',key)
            assert all(t not in ('','.','..') and not t.endswith('.') for t in key.split('/'))
            assert key.casefold() not in names
            assert key in ('README.txt','SHA256SUMS.txt') or key.startswith('spanver/')
            assert not re.search(r'(?i)(?:splits\.json|\.jsonl|(^|[/_.-])(?:held|extra|test301|val|protected)(?:[0-9/_.-]|$))',key)
            names.add(key.casefold())
        assert 'spanver/splits.json' not in names
        files={key:z.read(key) for key in z.namelist()}
    index={}
    for line in files['SHA256SUMS.txt'].decode('utf8').splitlines():
        h,key=line.split('  ',1)
        assert key not in index
        index[key]=h
    digestmap={key:HASH(data) for key,data in files.items()}
    assert index=={k:h for k,h in digestmap.items() if k!='SHA256SUMS.txt'}
    for key,h in CLIENTS.items():assert digestmap['spanver/'+key]==h,key
    page_info=check_page(files['spanver/web.py'],sha(path)=='b2bdffe2d86df694b4709ccd9cb58e8c82fe3aa5935c5fefe95038c6de8dbb88')
    for key in ('cli.py','api.py','update.py','__main__.py'):
        assert files['spanver/'+key]==(ROOT/'spanver'/key).read_bytes()
    product=files['spanver/product.py']
    name=literal(product,'NAME')
    version=literal(files['spanver/__init__.py'],'__version__')
    assert version=='0.4.1' and isinstance(name,str) and name.strip()
    assert literal(product,'LIMIT')==2_000_000 and literal(product,'ROUTE_LIMITS')==(4096,65536)
    if save:
        ensure_dir(save)
        for p,data in files.items():assert put(save/p,data)==digestmap[p]
        assert inventory(save)==digestmap
    return dict(model=name,version=version,client_sha=CLIENTS,ui=page_info,files=digestmap,count=len(files),
       extracted=sum(map(len,files.values())),product=HASH(product))
def inspect(zip_file,exe_file,lock,lock_sha,rehearsal):
    paths=[checked(p,BASE) for p in (zip_file,exe_file,lock)]
    for p,suffix in zip(paths,['.zip','.exe','.json']):
        assert p.is_file() and p.suffix.lower()==suffix and (p.is_relative_to(WORK) or p.is_relative_to(BASE/'outputs/wave64'))
        assert not re.search(r'(?i)(?:^|[/_.-])(?:val|held|protected|test301|extra|M7|M8)(?:\d|[/_.-]|$)',p.as_posix())
    assert re.fullmatch('[0-9a-f]{64}',lock_sha) and sha(lock)==lock_sha
    assert lock.stat().st_size<30_000_000
    manifest=HERE/'manifest.json'
    required={sha(zip_file),sha(exe_file),sha(manifest)}
    assert len(required)==3
    values=set(findall(read(lock)))
    assert required<=values,'Missing ZIP, EXE or client manifest digest'
    if rehearsal:
        assert sha(zip_file)=='b2bdffe2d86df694b4709ccd9cb58e8c82fe3aa5935c5fefe95038c6de8dbb88'
        assert sha(exe_file)=='d0c65b11855b9f8a9a05a107cfe2385817757d9f6a95cb7da9fd42e8102fb2d1'
        assert read(lock).get('mode')=='rehearsal'
    else:
        assert read(lock).get('mode')!='rehearsal'
        assert sha(zip_file)!='b2bdffe2d86df694b4709ccd9cb58e8c82fe3aa5935c5fefe95038c6de8dbb88'
    assert read(manifest)==generated_manifest()
    info=specimens_zip(zip_file)
    assert info['model'] in values
    assert info['model']=='TECH-XI-130' if rehearsal else not info['model'].startswith('TECH-')
    assert exe_file.read_bytes()[:2]==b'MZ'
    return dict(zip=sha(zip_file),exe=sha(exe_file),lock=lock_sha,manifest=sha(manifest),
           zip_bytes=zip_file.stat().st_size,exe_bytes=exe_file.stat().st_size,
           size_ok=[zip_file.stat().st_size<=600000,exe_file.stat().st_size<=9000000],**info)
