"""C64.3. Offline identity of the original client and the three technical packages.
Python 3.12.14 -I -B -S -X utf8. No package path is put on sys.path.
"""
import ast, hashlib, importlib.util, io, json, os, re, stat, sys, zipfile, zlib
from pathlib import Path, PurePosixPath
HERE=Path(__file__).resolve().parent
W=HERE.parent
BASE=W.parents[1]
C=W/'clientsnext'
ANCHOR='9e0c7ff19c3d1bdd54a83ada163cb4e411685b7d9af39050b9e9265b2f336117'
PLAN='7092e700379c65aae34ae80ff0e6ecde17fc958f983d2a8fef66aa2dad2e8ae8'
REG='57accdbb6c45fba11e7ccaab73b26c077b8adc8937ec329e7212e4e0dfe9ec28'
C64='a443b7a6a3fd9ac9c122078e3f654b198c4b911380c16e5ceca35ed1009dfd21'
PROD='spanver/product.py'
PLUG='spanver/plugin64.py'
MODEL='spanver/model64.json.z'
TABLE='spanver/runtime64.z'
WEB='spanver/web.py'
ENTRY='spanver/entry63.py'
TREE='spanver/tree_model.py'
V26='spanver/ranker_weights_v26.zlib'
CAL='spanver/share_calibration.json'
INDEX='SHA256SUMS.txt'
PYC={f'spanver/__pycache__/product.cpython-{k}.pyc':bytes.fromhex(v)
     for k,v in [('310','6f0d0d0a'),('312','cb0d0d0a')]}
def need(value,code):
    if not value:raise ValueError(code)
def sha(blob):
    return hashlib.sha256(blob).hexdigest()
def js(obj,*,sort=True):
    return (json.dumps(obj,ensure_ascii=False,separators=(',',':'),allow_nan=False,sort_keys=sort)+'\n').encode()
def stamp(obj):
    return sha(js(obj))
def strict(blob):
    def pairs(p):
        need(len(dict(p))==len(p),'duplicate_json')
        return dict(p)
    def bad(x):raise ValueError('nonfinite_json')
    return json.loads(blob,object_pairs_hook=pairs,parse_constant=bad)
def clean(path,root=BASE):
    p=Path(path)
    need(p.is_absolute() and p.is_relative_to(root) and p.drive.upper()=='F:','origin')
    parts=p.relative_to(root).parts
    for name in parts:
        need(name not in ('.','..','') and ':' not in name and not name.endswith((' ','.')),'path_part')
    for item in (root,*[root.joinpath(*parts[:i]) for i in range(1,len(parts)+1)]):
        s=item.lstat()
        need(not s.st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT,'reparse')
        need(stat.S_ISDIR(s.st_mode) or (stat.S_ISREG(s.st_mode) and s.st_nlink==1 and item==p),'link')
    need(p.resolve(strict=True)==p,'resolved')
    return p
def read(p,expected=None,*,cap=32_000_000):
    p=clean(p)
    need(p.is_file() and 0<p.stat().st_size<=cap,'file_size')
    raw=p.read_bytes()
    need(expected is None or sha(raw)==expected,'file_sha')
    return raw
def known(rel,h):
    return read(W/rel,h)
def environment():
    need(__debug__ and sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode and sys.flags.utf8_mode,'python_flags')
    need(os.name=='nt' and sys.version_info[:3]==(3,12,14),'python')
    need(sha(Path(sys.executable).read_bytes())=='c42d93504af87179011bdf7cbd81a1fd1e834ce8df36e49e34f12148e32c368d','python_hash')
    need(HERE==Path('F:/Smarty_Chumkov_work/work/w64/clients48') and clean(HERE)==HERE,'location')
    for key in ('TMP','TEMP','TMPDIR','LOCALAPPDATA','APPDATA','XDG_CACHE_HOME','PIP_CACHE_DIR'):
        val=Path(os.environ[key])
        need(val.is_absolute() and val.resolve().is_relative_to(BASE/'scratch'),'temp')
def inputs():
    environment()
    anchor=strict(read(HERE/'anchors.json',ANCHOR))
    row=strict(read(HERE/'registration.json',REG))
    need(anchor['plan']==row['plan']==sha(read(HERE/'plan.md',PLAN)) and anchor['registration']==REG,'registration')
    need(row['protocol']==anchor['revision']=='C64.3' and row['previous']==C64,'previous')
    for rel,h in anchor['pins'].items():known(rel,h)
    return anchor
def witness(a,rel):
    return strict(known(rel,a['pins'][rel]))
def clients(a):
    manifest=strict(read(C/'manifest.json',C64))
    need(len(manifest['scripts'])==21 and manifest['inputs']==a['clients']['inputs'],'original_client')
    for rel,h in manifest['scripts'].items():read(C/rel,h)
    # Only the original trusted, source-only verifier and its expression reader.
    sys.path.insert(0,str(C))
    try:
        import static64 as c
        import page_assertions as page
    finally:sys.path.pop(0)
    need(Path(c.__file__)==C/'static64.py' and Path(page.__file__)==C/'page_assertions.py','client_origin')
    need(c.HERE==C and c.BASE==BASE and set(manifest['scripts'])==set(c.NAMES),'client_modules')
    c.assert_pins()
    need(c.PYHASH==manifest['tools']['versions'] and c.WEBHASH==manifest['tools']['web'],'client_tooling')
    return c,page
def inflated(blob,label='zlib'):
    dec=zlib.decompressobj()
    try:raw=dec.decompress(blob,2**21)
    except zlib.error as exc:raise ValueError(label) from exc
    need(0<len(raw)<2**21 and dec.eof and not dec.unconsumed_tail and not dec.unused_data,label)
    return raw
def safe_names(names,expected):
    need(len(set(s.casefold() for s in names))==len(names),'duplicate')
    need(all(re.fullmatch(r'[A-Za-z0-9_./-]+',s) and
        all(q not in ('','.','..') and not q.endswith('.') for q in s.split('/')) for s in names),'member_path')
    need(len(names)==86 and sha(('\n'.join(sorted(names))+'\n').encode())==expected,'members')
def unpack(blob,a):
    need(0<len(blob)<=600000,'zip_limit')
    with zipfile.ZipFile(io.BytesIO(blob)) as z:
        names=z.namelist()
        safe_names(names,a['names'])
        need(sum(x.file_size for x in z.infolist())<30_000_000,'expanded_size')
        for e in z.infolist():
            need(not e.is_dir() and not stat.S_ISLNK(e.external_attr>>16) and
                not e.flag_bits&1 and e.compress_type in (zipfile.ZIP_STORED,zipfile.ZIP_DEFLATED),'member_type')
        files={k:z.read(k) for k in names}
    check_index(files)
    return files
def hashes(files):
    return {k:sha(v) for k,v in files.items()}
def check_index(files):
    lines=files[INDEX].decode('utf8').splitlines()
    rows=[line.split('  ',1) for line in lines]
    need(all(len(p)==2 for p in rows) and len(rows)==len(files)-1,'index_count')
    need({n:h for h,n in rows}=={k:sha(v) for k,v in files.items() if k!=INDEX},'index')
def check_ui(a,c,page,files):
    need(all(sha(files['spanver/'+key])==h for key,h in c.CLIENTS.items()),'client_files')
    need(sha(files[WEB])==a['clients']['web'],'web')
    text=c.literal(files[WEB],'PAGE')
    need(sha(text.encode())==a['clients']['page'],'page')
    ui=c.check_page(files[WEB],False)
    checks=page.check(c.ROOT/'tests/test_api.py',text)
    need(checks['passed']==10 and checks==strict(read(C/'next.json'))['approved_static_assertions'],'page_checks')
    need(ui['static_same'] and ui['css_technical']==3,'design')
    return ui
def check_cache(files):
    need({k for k in files if '__pycache__' in k or k.endswith(('.pyo','.pyc'))}==set(PYC),'cache_names')
    for key,magic in PYC.items():
        raw=files[key]
        need(len(raw)>16 and raw[:8]==magic+b'\3\0\0\0','cache_format')
        if '-312.' in key:need(raw[8:16]==importlib.util.source_hash(files[PROD]),'cache_source312')
    return {k:dict(sha=sha(files[k]),header=files[k][:16].hex()) for k in PYC}
def fields(product):
    keys={'NAME','MODEL_SHA','NUMERIC_SHA','LIMIT','ROUTE_LIMITS','CALIBRATION_SHA'}
    actual={}
    for node in ast.parse(product).body:
        if not isinstance(node,ast.Assign) or not isinstance(node.targets[0],ast.Name):continue
        name=node.targets[0].id
        if name not in keys:continue
        need(name not in actual and len(node.targets)==1,'duplicate_literal')
        actual[name]=ast.literal_eval(node.value)
    need(set(actual)==keys,'fields')
    return actual
def model(a,files,name,reference):
    body=fields(files[PROD])
    need(body['NAME']==name,'method')
    need((body['LIMIT'],body['ROUTE_LIMITS'])==(2_000_000,(4096,65536)),'route')
    need(body['MODEL_SHA']==sha(files[MODEL]),'packed')
    need(body['CALIBRATION_SHA']==sha(files[CAL]),'calibration')
    need(sha(files[TABLE])==a['resource'],'runtime')
    raw=inflated(files[MODEL],'stream')
    need(sha(raw)==body['NUMERIC_SHA'],'numeric')
    cfg=strict(raw)
    need(list(cfg)==['name','model','theta','long','schema'] and cfg['schema']=='compact64.1','schema')
    need(cfg['name']==name and js(cfg,sort=False)==raw,'serialization')
    need(cfg['model']['theta']==cfg['theta'] and len(cfg['theta'])==10 and
         cfg['long']==dict(name='Q-18651',stage='Q',schema='compact63.1',recipe=[1,3,3,.7,.25,3]),'routing')
    need(stamp(cfg['model'])==reference['active'] and cfg['model']['recipe']==reference['recipe'],'weights')
    release=js(dict(cfg,name=reference['method']),sort=False)
    need(sha(release)==reference['envelope'],'envelope')
    return dict(name=name,theta=stamp(cfg['theta']),active=reference['active'],packed=sha(files[MODEL]),
        envelope=sha(raw),final_envelope=sha(release),calibration=body['CALIBRATION_SHA'],
        recipe=reference['recipe'],detector=sha(files[PROD]),config=stamp(cfg),long=cfg['long'])
def client_zip(a,c,page,path,files,name):
    ui=check_ui(a,c,page,files)
    info=c.specimens_zip(path)
    need(info['model']==name and info['version']=='0.4.1' and info['count']==86,'client_meta')
    need(info['files']==hashes(files) and info['ui']==ui,'client_package')
    return dict(model=name,version=info['version'],members=86,page_checks=10,ui=ui,
                client_files=info['client_sha'],expanded=info['extracted'],client_manifest=C64)
def source_parent(a,tag,c,page):
    pin=a['parents'][tag]
    method=pin['method']
    name='TECH-'+method
    folder=W/pin['folder']
    path=folder/'spanver-0.4.1.zip'
    blob=read(path,pin['zip'],cap=600000)
    need(len(blob)==pin['bytes'],'parent_size')
    rec=strict(read(folder/'receipt.json',pin['receipt']))
    files=unpack(blob,a)
    d=hashes(files)
    need(rec['zip']==pin['zip'] and rec['name']==name and rec['count']==len(files) and rec['demo'] is True,'parent_receipt')
    old=witness(a,'regression/manifest7.json')
    technical=old['formats']['technical'][tag]
    control=old['formats']['identity'][tag]
    static=witness(a,'regression/admissions7.json')
    need(static['manifest']==a['pins']['regression/manifest7.json'] and static['issuer']=='R45','r7_issuer')
    report=static['results'][tag]['positive']
    need(d==control['archive_sha'] and report['dag']==control['dag'],'parent_history')
    need(technical['zip']==report['zip']==pin['zip'] and technical['receipt']==report['receipt']==pin['receipt'],'parent_archive')
    key='runtime/release45/control-b/inputs/'+method+'.json'
    ctrl=witness(a,key)
    need(ctrl['generation']=='R45' and ctrl['method']==method and ctrl['engineering']['zip']==pin['zip'],'r45')
    need(ctrl['configuration']['active']==technical['active'] and a['pins'][key]==control['input_sha256'],'r45_identity')
    return files,rec,technical,control,dict(**pin,client=client_zip(a,c,page,path,files,name),
        model=model(a,files,name,technical),cache=check_cache(files),dag=control['dag'],input=a['pins'][key])
