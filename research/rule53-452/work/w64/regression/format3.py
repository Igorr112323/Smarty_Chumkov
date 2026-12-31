"""R64.3 static archive checks. Never import the product, load shipped bytecode, or execute regular expressions from archives."""
import ast,base64,hashlib,io,json,os,re,stat,subprocess,sys,zipfile,zlib
from pathlib import Path
HERE=Path(__file__).resolve().parent
WORK=HERE.parent
PREVIOUS='71d811595beaf2d428fa1819633babd38fcbd93222b769e220064fd4b1951941'
PLAN='de04d1276e2e8f18a83e76d1bfacbd74ff20ecded3501d675a478897afd39c8b'
TREE='c21c8ed66cd844e22e85050b6189fdd1779953e9f0c56007892c52d5766861cc'
WEB='0eaefdc4466b3dc37241bd7691a7e7c863ba4a2b35d8d6083ca0459ecf1d6605'
PAGE='daa79ee30409408a1e6a4b9930ade6a3f91490d40544d32b9fe84ed6594881e7'
WORDS='7b9445627c582befcbd9a191226e479773736b409d25988b9d3b82d5949fdddd'
BYTE='6f7fc32acf96e2937649c53ff4d1ab64f308e7d843c5b34523a0209e7bd6bbb0'
PINS={'P6':dict(name='TECH-XP-2982',zip='c79e0e77464cef0ab478bc49193432573ed2471db66d39f96680740f60890632',
               receipt='27c664953febcd46bf7661f029185708256c74bd89c435f74d9095093242c6c5',
               runtime='45de0ff7243e566fe37888d50ed930e71d3a5843125eb9f33007ef45d8c0eec3',
               plugin='cd6478499b38f3d8a8b503abbe93cd790dc96286f86aeabb895c9b76563c8388'),
      'M6':dict(name='TECH-XM-3127',zip='88b888f89abbb9be868f3634afdfe280c2ae7bc8fdb675dc19b5d04feac5ba15',
               receipt='ec9fefd3248906921b9e7b7a8c807c7ed3faa138a5ac88e3b0dc87b7d78a092e',
               runtime='e67caf0e6c91d4756e389ba8936825a3cf0ed869f96dbcdfa0049d6deed56ebf',
               plugin='7c87e745c05774d0ea8447097ea4e9cb94908df0d9c18082a8c928442a396d17')}
CLIENTS={'spanver/cli.py':'e6800f24e5b1027bce6dcf2e428eb3feb110733efe38af3e8e2b399924d01f62',
         'spanver/api.py':'7452c0c32c328199ead4691902bd9a6265bd4cb2927a2827b01f115157ec4fe3',
         'spanver/__main__.py':'935a1c1166b0c1ea35a82256345000bf2c73ded718d77773bc27a71ecce28f7d',
         'spanver/update.py':'67e8be95760f8c9d62c2741cd402f0e2d5d866582b3380243ed8b77931fa1087'}
PY={'310':('3.10.11','3cce33d75d6fdae4e004d0bdf149320b3147482a9caf370079dcb9c191a1b260','6f0d0d0a'),
    '312':('3.12.14','c42d93504af87179011bdf7cbd81a1fd1e834ce8df36e49e34f12148e32c368d','cb0d0d0a')}
CACHES={version:f'spanver/__pycache__/product.cpython-{version}.pyc' for version in PY}
PROD='spanver/product.py'
MODEL='spanver/model64.json.z'
RUNTIME='spanver/runtime64.z'
PLUGIN='spanver/plugin64.py'
INDEX='SHA256SUMS.txt'
REPLACE={INDEX,'README.txt',PROD,MODEL,*CACHES.values()}
sha=lambda b:hashlib.sha256(b).hexdigest()
def need(condition,label):
    if not condition:raise ValueError(label)
def checked(rel,expected):
    path=HERE/rel
    need(path.resolve()==path and path.is_file() and path.stat().st_nlink==1,'controlled_path')
    data=path.read_bytes()
    need(sha(data)==expected,'controlled_hash')
    return data
def names():
    old=json.loads(checked('manifest2.json',PREVIOUS))
    removed={'spanver/lt/'+k+'.py' for k in ('__init__','base','compat','evaluator','trainer','transformer')}
    before=set(old['allowlist'])
    need(removed<=before and not {CACHES['312'],RUNTIME}&before,'legacy_delta')
    now=sorted(before-removed|{CACHES['312'],RUNTIME})
    need(len(now)==86 and sha(('\n'.join(now)+'\n').encode())==TREE,'allowlist')
    return now
def literal(raw,name):
    matches=[x for x in ast.parse(raw).body if isinstance(x,ast.Assign) and isinstance(x.targets[0],ast.Name) and x.targets[0].id==name]
    need(len(matches)==1,'literal_'+name)
    return ast.literal_eval(matches[0].value)
def restricted_paths(paths,expected):
    distinct=set()
    for s in paths:
        need(re.fullmatch(r'[a-zA-Z0-9_.\-/]+',s) and all(t not in ('.','..','') and not t.endswith('.') for t in s.split('/')),'name_path')
        need(not re.search(r'(?i)(?:splits\.json|\.jsonl|(?:^|[/_.-])(?:val|held|protected|test301|extra|M7|M8|dataset)(?:\d|[/_.-]|$))',s),'reserved_path')
        need(s.casefold() not in distinct,'duplicate')
        distinct.add(s.casefold())
    need(len(paths)==86 and sorted(paths)==expected,'member_set')
def unpack(data,expected):
    need(len(data)<32_000_000,'archive_size')
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        infos=z.infolist()
        need(len(infos)<=150 and sum(i.file_size for i in infos)<30_000_000,'expanded_size')
        restricted_paths([i.filename for i in infos],expected)
        for i in infos:
            need(i.filename==i.orig_filename and not i.is_dir() and not stat.S_ISLNK(i.external_attr>>16) and not (i.flag_bits & 1),'member_kind')
        return {i.filename:z.read(i) for i in infos}
def index(files):
    rows={}
    for row in files[INDEX].decode('utf8').splitlines():
        need(re.fullmatch('[a-f0-9]{64}  [a-zA-Z0-9_./-]+',row),'index_shape')
        h,s=row.split('  ',1)
        need(s not in rows,'duplicate_index')
        rows[s]=h
    actual={s:sha(b) for s,b in files.items()}
    need(len(rows)==85 and rows=={s:d for s,d in actual.items() if s!=INDEX},'member_hash')
    return actual
def material(tag):
    pins=PINS[tag]
    folder=WORK/'runtime'/(tag.lower()+'-artifacts')/pins['name'][5:]/tag/'standard'
    path=folder/'spanver-0.4.1.zip'
    receipt=folder/'receipt.json'
    for f in [path,receipt]:
        need(f.resolve()==f and f.is_file() and f.stat().st_nlink==1,'reference_path')
    data=path.read_bytes()
    record=receipt.read_bytes()
    need(sha(data)==pins['zip'] and sha(record)==pins['receipt'],'reference_hash')
    files=unpack(data,names())
    d=index(files)
    proof=json.loads(record)
    need(proof['zip']==pins['zip'] and proof['zip_bytes']==len(data) and proof['count']==len(files),'receipt_archive')
    need(proof['asset']['payload']==d[RUNTIME]==pins['runtime'] and d[PLUGIN]==pins['plugin'],'receipt_runtime')
    need(proof['asset']['word_sha']==WORDS and proof['asset']['keys']==75 and proof['asset']['words']==43826,'receipt_table')
    need(proof['product']==d[PROD] and proof['model_packed']==d[MODEL],'receipt_model')
    need(literal(files[PROD],'NAME')==pins['name'],'technical_name')
    return files,d
def interpreters():
    p={'310':Path(os.environ['PY10']),'312':Path(sys.executable)}
    for v,path in p.items():
        need(path.resolve()==path and sha(path.read_bytes())==PY[v][1],'python_'+v)
    return p
def setup():
    checked('plan-fix2.md',PLAN)
    checked('pep3/byte64.py',BYTE)
    need({p.name for p in (HERE/'pep3').iterdir()}=={'byte64.py'},'compiler_dir')
    interpreters()
    references={}
    for tag in PINS:
        _,d=material(tag)
        references[tag]={name:d[name] for name in d if name not in REPLACE}
        need(len(references[tag])==80,'reference_count')
    need({k for k in references['P6'] if references['P6'][k]!=references['M6'][k]}=={PLUGIN,RUNTIME},'variant_delta')
    return dict(tree=TREE,technical=PINS,reference=references,python=PY,compiler=BYTE,word_sha=WORDS,web=WEB,page=PAGE)
def uncompressed(raw,label):
    obj=zlib.decompressobj()
    try:b=obj.decompress(raw,4_000_000)
    except zlib.error:raise ValueError(label) from None
    need(obj.eof and not obj.unused_data and not obj.unconsumed_tail and len(b)<4_000_000,label)
    return b
def runtime_table(raw):
    data=uncompressed(raw,'asset_stream')
    stop=4+int.from_bytes(data[:4],'little')
    need(4<stop<len(data),'asset_header')
    values,keys,bind=json.loads(data[4:stop])
    words=data[stop:]
    need(len(values)==144 and len(keys)==75 and len(bind)==43,'table_dimensions')
    need(all(type(i) is int and 0<=i<75 for i in bind),'table_bind')
    end=0
    for row in keys:
        need(isinstance(row,list) and len(row)==9,'table_record')
        slot,flags,final,groups,labels,lookup,start,a,b=row
        need(all(type(x) is int and x>=0 for x in (slot,flags,final,groups,start,a,b)),'table_integers')
        need(slot<len(values) and type(values[slot]) is str,'table_slot')
        need(type(labels) is list and type(lookup) is list and len(lookup)==groups+1,'table_groups')
        need(start==end and a>0 and b>0 and a%4==0 and b%4==0,'table_offsets')
        end=start+a+b
    need(end==len(words)==43826*4 and sha(words)==WORDS,'table_end')
    return dict(keys=len(keys),bindings=len(bind),values=len(values),words=end//4,word_sha=sha(words),
                header_sha=sha(data[4:stop]),payload=sha(raw))
def generated(source):
    target=HERE/'pep3/byte64.py'
    checked('pep3/byte64.py',BYTE)
    env={k:os.environ[k] for k in ['SYSTEMROOT','WINDIR','SYSTEMDRIVE'] if k in os.environ}
    for key in ['TEMP','TMP','TMPDIR','HOME','USERPROFILE','LOCALAPPDATA','APPDATA','XDG_CACHE_HOME']:
        env[key]=str(HERE/'peptemp3')
    env.update(PYTHONUTF8='1',PYTHONIOENCODING='utf-8',PYTHONNOUSERSITE='1',PYTHONDONTWRITEBYTECODE='1',PYTHONHASHSEED='0')
    request=json.dumps({PROD:base64.b64encode(source).decode('ascii')}).encode('utf8')
    copies={}
    for v,exe in interpreters().items():
        args=[str(exe),'-B','-S','-X','utf8']
        if v=='312':args+=['-X','no_debug_ranges']
        args+=[str(target),PY[v][0]]
        proc=subprocess.run(args,cwd=target.parent,env=env,input=request,capture_output=True,timeout=80,creationflags=subprocess.CREATE_NO_WINDOW)
        need(proc.returncode==0 and not proc.stderr,'compiler_'+v)
        result=json.loads(proc.stdout)
        need(set(result)=={CACHES[v]},'compiler_name_'+v)
        copies[v]=base64.b64decode(result[CACHES[v]],validate=True)
    return copies
def verify_pyc(input_data,expected,v):
    need(input_data[:4]==expected[:4]==bytes.fromhex(PY[v][2]),'magic_'+v)
    need(input_data[4:8]==expected[4:8]==b'\3\0\0\0','flags_'+v)
    need(input_data[8:16]==expected[8:16],'source_hash_'+v)
    need(input_data==expected,'body_'+v)
    return dict(magic=input_data[:4].hex(),flags=3,source_hash=input_data[8:16].hex(),equal=True,sha256=sha(input_data),bytes=len(input_data))
def release(tag,name,approved):
    need(not name.upper().startswith('TECH-') and name in approved,'release_name')
def validate(files,manifest,technical=None,approved=None,compiled=None):
    restricted_paths(list(files),manifest['allowlist'])
    d=index(files)
    for n,h in CLIENTS.items():need(d[n]==h,'client_hash')
    need(d['spanver/web.py']==WEB and sha(literal(files['spanver/web.py'],'PAGE').encode())==PAGE,'web_hash')
    need(literal(files['spanver/__init__.py'],'__version__')=='0.4.1','version')
    product=files[PROD]
    name=literal(product,'NAME')
    need(isinstance(name,str) and name.strip()==name and bool(name),'model_name')
    need(literal(product,'LIMIT')==2_000_000 and literal(product,'ROUTE_LIMITS')==(4096,65536),'product_limits')
    pair=[k for k,p in PINS.items() if (d[PLUGIN],d[RUNTIME])==(p['plugin'],p['runtime'])]
    need(len(pair)==1,'asset_pair')
    tag=pair[0]
    if technical is not None:
        need(tag==technical and name==PINS[tag]['name'],'technical_tag')
    else:release(tag,name,approved)
    baseline=manifest['formats']['reference'][tag]
    need({k:v for k,v in d.items() if k not in REPLACE}==baseline,'reference_files')
    need(literal(product,'CALIBRATION_SHA')==d['spanver/share_calibration.json'],'calibration_hash')
    need(literal(product,'MODEL_SHA')==d[MODEL],'model_hash')
    numeric=uncompressed(files[MODEL],'model_stream')
    need(literal(product,'NUMERIC_SHA')==sha(numeric),'numeric_hash')
    refs=[x for x in ast.parse(product).body if isinstance(x,ast.FunctionDef) and x.name=='_constants64']
    need(len(refs)==1,'asset_loader')
    checks=[item for item in ast.walk(refs[0]) if isinstance(item,ast.Call) and isinstance(item.func,ast.Name) and item.func.id=='_verified']
    need(len(checks)==1 and len(checks[0].args)==2 and ast.literal_eval(checks[0].args[1])==d[RUNTIME],'asset_hash')
    table=runtime_table(files[RUNTIME])
    need(compiled is None or (technical and compiled[0]==sha(product)),'memo_source')
    expected=generated(product) if compiled is None else compiled[1]
    pycs={v:verify_pyc(files[n],expected[v],v) for v,n in CACHES.items()}
    note=dict(variant=tag,model=name,source=d[PROD],model_packed=d[MODEL],model_unpacked=sha(numeric),
              runtime=table,plugin=d[PLUGIN],pycs=pycs,web=WEB,page=PAGE,unchanged=len(baseline),members=len(d),tree=TREE)
    return d,note,expected
