"""R64.4 immutable composition registry. Static inspection only. Reuses the independently pinned R64.3 validators."""
import ast,base64,json,os,subprocess
from pathlib import Path
import identity4 as dag
from format3 import (HERE,WORK,TREE,WEB,PAGE,WORDS,BYTE,CLIENTS,PY,CACHES,PROD,MODEL,RUNTIME,PLUGIN,INDEX,REPLACE,
                     sha,need,checked,names,literal,restricted_paths,unpack,index,interpreters,uncompressed,runtime_table,verify_pyc)
PREVIOUS='364883c81d3aeb66cacae7f09ba01086a94857df6c534922d3df6152ceca81bf'
PLAN='fa6f555ebfbf5fc9abbfc2c11358def1500b409fbb68a079ec86184aeb5321cc'
REGISTRY='5ccef8634cca88c239a4b544949a8d5283826a190a8e3f4db7f7aed2e3ebc891'
PINS=json.loads(checked('registration4.json',REGISTRY))
DAGS={'L29':'266d33fde526f3a01dfb72cb330bc830b9b87fe5b1214eb9f25bfc5cffe312c0',
      'L30':'e6dafa1f272a9633771df8a2aeeac07f8fa90a706973d8cdc174abc661a3d2bb',
      'L31':'658f940ce319a70646a86ffcc3fce2ea6e91a3e6f8646f7c0d7b02ecb3c218fd'}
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
    need(proof['asset']['word_sha']==WORDS and proof['asset']['keys']==75 and proof['asset']['words']==43826,'receipt_table')
    need(proof['product']==d[PROD] and proof['model_packed']==d[MODEL],'receipt_model')
    need(literal(files[PROD],'NAME')==pins['name'],'technical_name')
    return files,d,proof
def setup():
    checked('plan-fix3.md',PLAN)
    checked('pep3/byte64.py',BYTE)
    need({p.name for p in (HERE/'pep3').iterdir()}=={'byte64.py'},'compiler_dir')
    interpreters()
    previous=json.loads(checked('manifest3.json',PREVIOUS))['formats']
    refs={}
    identities={}
    need(set(PINS)==set(DAGS) and len(set(DAGS.values()))==len(PINS),'registered_families')
    for tag,pin in PINS.items():
        raw,d,proof=material(tag)
        refs[tag]={k:h for k,h in d.items() if k not in REPLACE}
        need(len(refs[tag])==80,'reference_count')
        stream=uncompressed(raw[RUNTIME],'asset_stream')
        runtime_table(raw[RUNTIME])
        values=json.loads(stream[4:4+int.from_bytes(stream[:4],'little')])[0]
        numeric=uncompressed(raw[MODEL],'model_stream')
        z=dag.provenance(tag,pin,raw,d,proof,previous,numeric,values)
        need(z['dag']==DAGS[tag],'dependency_dag')
        identities[tag]=z
    need(len({(p['plugin'],p['runtime'],identities[k]['product'],identities[k]['model']) for k,p in PINS.items()})==len(PINS),'duplicate_composition')
    return dict(tree=TREE,technical=PINS,reference=refs,python=PY,compiler=BYTE,word_sha=WORDS,
                web=WEB,page=PAGE,identity=identities,registry=REGISTRY,clients=dag.client_registration())
def generated(source):
    target=HERE/'pep3/byte64.py'
    checked('pep3/byte64.py',BYTE)
    env={k:os.environ[k] for k in ['SYSTEMROOT','WINDIR','SYSTEMDRIVE'] if k in os.environ}
    for key in ['TEMP','TMP','TMPDIR','HOME','USERPROFILE','LOCALAPPDATA','APPDATA','XDG_CACHE_HOME']:
        env[key]=str(HERE/'peptemp4')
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
    need(tag in PINS and not name.upper().startswith('TECH-') and name in approved,'release_name')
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
    dag.binding(contract,source,numeric,packed,name)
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
    if technical is None:release(tag,name,approved)
    baseline=manifest['formats']['reference'][tag]
    need({k:v for k,v in d.items() if k not in REPLACE}==baseline,'reference_files')
    need(literal(product,'CALIBRATION_SHA')==d['spanver/share_calibration.json'],'calibration_hash')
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
    ident=manifest['formats']['identity'][tag]
    note.update(dag=ident['dag'],graph=ident['graph'],dep_count=ident['dep_count'],weights=ident['weights'],client_static=ident['client'])
    return d,note,expected
