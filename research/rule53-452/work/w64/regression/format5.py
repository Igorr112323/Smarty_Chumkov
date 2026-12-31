"""R64.5 immutable composition registry. Static inspection only. Reuses the independently pinned R64.3 validators."""
import ast,base64,json,os,subprocess
from pathlib import Path
import identity5 as dag,scope5,paired5
from functools import lru_cache
from paired5 import WORDS,runtime_table
from format3 import (HERE,WORK,TREE,WEB,PAGE,BYTE,CLIENTS,PY,CACHES,PROD,MODEL,RUNTIME,PLUGIN,INDEX,REPLACE,
                     sha,need,checked,names,literal,restricted_paths,unpack,index,interpreters,uncompressed,verify_pyc)
PREVIOUS='f1a31ccd42348a6e3508ab32beabe3aeb1b291c349ae58295f86dfee1e9b5984'
PREVIOUS3='364883c81d3aeb66cacae7f09ba01086a94857df6c534922d3df6152ceca81bf'
PLAN='22072d2745b7acb93c9cb1ed7e0d39f12c927a1dc71cd5517edd9e1a8e27b4df'
SUPPLEMENT='b2c7528eafa0bc331254485c58d39f78e17cc684bfe381517622c41c2ad52265'
REGISTRY='e72db5cb72758a607db95ad9d5106d34a53bf07f3126a88a33790f704a8b7f04'
PINS=json.loads(checked('registration5.json',REGISTRY))
DAGS={'L33':'c692fc24eb7618ef0174d548f532271c208604765720598a5d033f6e15dd6b13',
      'L34':'2803a6a76e5d28b3ae379131b2199e58a1831d74d46a54fe659f717e677aa7b6',
      'L35':'aaf1e34631811a9cf9ea437317d2f1e585c1af700e5e8431a0bee6ca679ed949',
      'L36':'6f01af53531afc526724daca9034ad47f637302d4ebe3159ca7b3cf5b56f418a'}
SCOPE='b464d27f75b869abf2771a36a5c069c2db160387b129c7c5e044dd64ffc0be34'
# Only pure, byte-keyed static operations. No file checks or actual release receipts are cached.
literal=lru_cache(maxsize=36)(literal)
runtime_table=lru_cache(maxsize=3)(runtime_table)
@lru_cache(maxsize=8)
def loader_sha(product):
    refs=[x for x in ast.parse(product).body if isinstance(x,ast.FunctionDef) and x.name=='_constants64']
    need(len(refs)==1,'asset_loader')
    checks=[item for item in ast.walk(refs[0]) if isinstance(item,ast.Call) and isinstance(item.func,ast.Name) and item.func.id=='_verified']
    need(len(checks)==1 and len(checks[0].args)==2,'asset_loader_signature')
    return ast.literal_eval(checks[0].args[1])
@lru_cache(maxsize=8)
def product_edges(product):
    return dag.module_info(product)
def folder_of(tag):
    return WORK/'runtime'/PINS[tag]['folder']/'standard'
def material(tag):
    pins=PINS[tag]
    folder=folder_of(tag)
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
    need(proof['asset']['word_sha']==WORDS and proof['asset']['keys']==86 and proof['asset']['words']==53902,'receipt_table')
    need(proof['product']==d[PROD] and proof['model_packed']==d[MODEL],'receipt_model')
    need(literal(files[PROD],'NAME')==pins['name'],'technical_name')
    return files,d,proof
def setup():
    checked('plan-fix4.md',PLAN)
    checked('plan-fix4-format.md',SUPPLEMENT)
    checked('pep3/byte64.py',BYTE)
    need({p.name for p in (HERE/'pep3').iterdir()}=={'byte64.py'},'compiler_dir')
    interpreters()
    previous=json.loads(checked('manifest3.json',PREVIOUS3))['formats']
    historical=json.loads(checked('manifest4.json',PREVIOUS))
    inventory=scope5.inventory(historical,PINS)
    controller=dag.controller(PINS)
    refs={}
    identities={}
    need(set(PINS)==set(DAGS) and len(set(DAGS.values()))==len(PINS),'registered_families')
    for tag,pin in PINS.items():
        raw,d,proof=material(tag)
        refs[tag]={k:h for k,h in d.items() if k not in REPLACE}
        need(len(refs[tag])==80,'reference_count')
        routes=scope5.package_check(raw)
        need(dag.stamp(routes)==SCOPE,'legacy_route_hash')
        numeric=uncompressed(raw[MODEL],'model_stream')
        z=dag.provenance(tag,pin,raw,d,proof,previous,numeric)
        z['legacy_routes']=routes
        need(z['dag']==DAGS[tag],'dependency_dag')
        identities[tag]=z
    need(len({(p['plugin'],p['runtime'],identities[k]['product'],identities[k]['model']) for k,p in PINS.items()})==len(PINS),'duplicate_composition')
    return dict(tree=TREE,technical=PINS,reference=refs,python=PY,compiler=BYTE,word_sha=WORDS,
                web=WEB,page=PAGE,identity=identities,registry=REGISTRY,clients=dag.client_registration(),
                controller=controller,test_scope=inventory)
def generated(source):
    target=HERE/'pep3/byte64.py'
    checked('pep3/byte64.py',BYTE)
    env={k:os.environ[k] for k in ['SYSTEMROOT','WINDIR','SYSTEMDRIVE'] if k in os.environ}
    for key in ['TEMP','TMP','TMPDIR','HOME','USERPROFILE','LOCALAPPDATA','APPDATA','XDG_CACHE_HOME']:
        env[key]=str(HERE/'peptemp5')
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
def release(tag,name,approved):
    need(tag in PINS and name==PINS[tag]['method'] and not name.upper().startswith('TECH-') and name in approved,'release_name')
def primary(rowset,method,zip_relative,zip_sha,pin):
    need(type(rowset) is dict and rowset.get('mode')!='rehearsal','freeze_mode')
    products=rowset.get('products')
    need(type(products) is list and bool(products) and all(type(p) is dict for p in products),'freeze_products')
    row=products[0]
    need(row.get('role')=='primary' and all(x.get('role')=='comparison' for x in products[1:]),'freeze_primary')
    need(row.get('name')==method==pin['method'],'freeze_name')
    need(row.get('zip')==zip_relative and row.get('zip_sha256')==zip_sha,'freeze_zip')
    need(row.get('input_sha256')==pin['r37'],'freeze_input')
    key='work/w64/runtime/release37/control-a/inputs/'+method+'.json'
    need(type(rowset.get('pinned')) is dict and rowset['pinned'].get(key)==pin['r37'],'freeze_reference')
    return dict(role='primary',name=method,zip=zip_relative,zip_sha256=zip_sha,input_sha256=pin['r37'],input_path=key)
def carrier(tag,contract,name,numeric,guide):
    need(name==PINS[tag]['method'],'release_id')
    need(sha(numeric)==contract['envelope']==PINS[tag]['envelope'],'release_envelope')
    need(guide==contract['guide'],'release_guide')
def complete_delta(base,observed):
    need(set(observed)==set(base) and {name for name,d in observed.items() if d!=base[name]}==REPLACE,'release_delta')
def choose(candidates,identities,source,numeric,packed,name,technical):
    if technical is not None:
        need(technical in candidates and name==PINS[technical]['name'],'technical_tag')
        series=technical
    elif len(candidates)>1:
        active=dag.model_id(numeric,name)
        text=dag.source_id(source,name,packed,sha(numeric))
        matches=[t for t in candidates if (identities[t]['model'],identities[t]['product'])==(active,text)]
        need(len(matches)==1,'registered_composition')
        series=matches[0]
    else:series=candidates[0]
    contract=identities[series]
    need(contract['dag']==DAGS[series],'dependency_dag')
    imports,review=product_edges(source)
    need(imports==contract['product_imports'] and not review,'product_graph')
    need(dag.source_id(source,name,packed,sha(numeric))==contract['product'],'product_source')
    need(dag.model_id(numeric,name)==contract['model'],'model_projection')
    return series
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
    need(len(pair)>0,'asset_pair')
    if technical is not None:need(technical in pair and name==PINS[technical]['name'],'technical_tag')
    need(literal(product,'MODEL_SHA')==d[MODEL],'model_hash')
    numeric=uncompressed(files[MODEL],'model_stream')
    need(literal(product,'NUMERIC_SHA')==sha(numeric),'numeric_hash')
    tag=choose(pair,manifest['formats']['identity'],product,numeric,d[MODEL],name,technical)
    ident=manifest['formats']['identity'][tag]
    if technical is None:
        release(tag,name,approved)
        carrier(tag,ident,name,numeric,d['README.txt'])
        complete_delta(ident['archive_sha'],d)
    baseline=manifest['formats']['reference'][tag]
    need({k:v for k,v in d.items() if k not in REPLACE}==baseline,'reference_files')
    need(literal(product,'CALIBRATION_SHA')==d['spanver/share_calibration.json'],'calibration_hash')
    need(loader_sha(product)==d[RUNTIME],'asset_hash')
    table=runtime_table(files[RUNTIME])
    need(compiled is None or (technical and compiled[0]==sha(product)),'memo_source')
    expected=generated(product) if compiled is None else compiled[1]
    pycs={v:verify_pyc(files[n],expected[v],v) for v,n in CACHES.items()}
    note=dict(variant=tag,model=name,source=d[PROD],model_packed=d[MODEL],model_unpacked=sha(numeric),
              runtime=table,plugin=d[PLUGIN],pycs=pycs,web=WEB,page=PAGE,unchanged=len(baseline),members=len(d),tree=TREE)
    note.update(dag=ident['dag'],graph=ident['graph'],dep_count=ident['dep_count'],weights=ident['weights'],client_static=ident['client'],
                bridge=ident['bridge'],input_sha256=ident['input_sha256'],edits=ident['edits'],legacy_routes=SCOPE,
                actual_caches=sorted(k for k in files if k.endswith(('.pyc','.pyo')) or '__pycache__/' in k),
                release_envelope=ident['envelope'],program_count=ident['modules'])
    need(note['actual_caches']==sorted(CACHES.values()),'unexpected_cache')
    return d,note,expected
