"""Read-only release guard for a future owner's freeze. Refuses unsealed or approximate inputs."""
from receipt48 import *
CLIENT='work/w64/clients48/'
NEXT='work/w64/clientsnext/'
APPLICANTS=(PRIMARY,SECOND)
def digest64(obj):
    # qualification/sealinputs64.py → qpaths64.envelope → common62.digest, without LF.
    return sha(js(obj)[:-1])
def pairs(rows):
    need(type(rows) is list and len(rows)==2 and all(type(x) is dict for x in rows),'roles_count')
    need([r.get('role') for r in rows]==['primary','comparison'],'roles_order')
    need([r.get('name') for r in rows]==list(APPLICANTS),'roles_name')
    need(rows[0].get('exe') and rows[0].get('exe_sha256') and 'exe' not in rows[1] and 'exe_sha256' not in rows[1],'roles_exe')
    return rows
def safe_release(rel,suffix):
    need(type(rel) is str and bool(re.fullmatch(r'[A-Za-z0-9_./\-]+',rel)) and
         all(x not in ('.','..','') and not x.endswith('.') for x in rel.split('/')),'freeze_path')
    q=PurePosixPath(rel)
    need((q.is_relative_to('work/w64') or q.is_relative_to('outputs/wave64')) and q.suffix.lower()==suffix and
         not re.search(r'(?i)(?:^|[/_.-])(?:val|held|protected|test301|extra|M7|M8|artifacts|splits)(?:\d|[/_.-]|$)',rel),'freeze_domain')
    return BASE/rel
def frozen(record):
    need(record.get('state')=='frozen' and record.get('mode')=='research-release' and record.get('protocol_version')=='1.0.0','freeze_state')
    need(record.get('held_authorized') is False and record.get('allow_ci') is False,'freeze_permissions')
    need(type(record.get('pinned')) is dict,'freeze_pins')
    return pairs(record.get('products'))
def map_pins(record,required):
    for k,h in required.items():
        need(type(h) is str and re.fullmatch('[a-f0-9]{64}',h) and record['pinned'].get(k)==h,'required_pin')
def source(record,item,p,auth):
    need(item.get('input_sha256')==auth and record['pinned'].get(PREFIX+p)==auth,'issuer_binding')
def registered_issuer(a,e,record,row,issuer):
    primary=row['role']=='primary'
    key=e['proposal'] if primary else e['parent_comparison']
    expected=issuer if primary else a['pins'][key]
    need(re.fullmatch('[a-f0-9]{64}',expected) and
         issuer!=a['pins']['runtime/release45/control-b/inputs/XGP-196.json'],'issuer_previous')
    source(record,row,key,expected)
    cfg=strict(known(key,expected))
    name=row['name']
    need(cfg['method']==name and cfg['schema']=='release-input.2' and
         cfg['generation']==('R52' if primary else 'R45'),'issuer_schema')
    need(cfg['acceptance'] is False and cfg['approved_build'] is False,'issuer_phase')
    return cfg
def pinned_client():
    return {NEXT+'manifest.json':C64,NEXT+'next.json':sha(read(C/'next.json')),
            **{CLIENT+p:sha(read(HERE/p)) for p in ('manifest.json','admissions.json','gate48.py')}}
def issue_identity(a,record,row,cfg,baseline,files,zip_bytes,zip_sha):
    method=row['name']
    old,rec,pin,anc,note=baseline
    need(zip_sha!=note['zip'] and cfg['engineering']['zip']==note['zip'],'issue_archive')
    need(cfg['configuration']['method']==method and
         cfg['configuration']['mode']==('L48' if method==PRIMARY else 'L46'),'issue_controller')
    need(cfg['configuration']['model_json']==anc['envelope'] and cfg['configuration']['active']==pin['active'],'issue_controller_model')
    info=release_form(a,baseline,files,method)
    v=strict(inflated(files[MODEL]))
    required=dict(name=method,zip_sha256=zip_sha,entries=len(files),weights=pin['full'],version='0.4.1',
      active=digest64(v['model']),theta=digest64(v['theta']),envelope=info['envelope'],zipped_model=info['packed'],
      config=digest64(v),detector=info['detector'],calibration=info['calibration'],recipe=info['recipe'],
      zip_bytes=zip_bytes,zip_limit=600000,zip_ok=True)
    need(all(row.get(k)==x for k,x in required.items()),'freeze_model')
    f=row['folder']
    need(type(f) is str and re.fullmatch(r'portable/[a-z0-9-]+/package',f),'portable_path')
    map_pins(record,{row['zip']:zip_sha,**{'work/w64/qualification/'+f+'/'+name:sha(blob) for name,blob in files.items()}})
    return required
def preflight(a,e,tech,products,client,lock_path,lock_sha,primary_input,zip_path,exe_path):
    c,page=client
    need(Path(lock_path)==W/'qualification/release-lock.json','freeze_file')
    need(re.fullmatch('[a-f0-9]{64}',lock_sha),'freeze_hash')
    raw=read(lock_path,lock_sha,cap=29_999_999)
    lock=strict(raw)
    rows=frozen(lock)
    map_pins(lock,pinned_client())
    need(lock['procedures']['clients']==C64,'original_procedure')
    seen=[]
    for n,(tag,item) in enumerate(zip(('L48','L46'),rows,strict=True)):
        cfg=registered_issuer(a,e,lock,item,primary_input)
        zp=safe_release(item['zip'],'.zip')
        if n==0:need(zp==Path(zip_path),'primary_zip')
        blob=read(zp,item['zip_sha256'],cap=600000)
        need(sha(blob) not in {value[-1]['zip'] for value in products.values()},'prior_package')
        files=unpack(blob,a)
        b=issue_identity(a,lock,item,cfg,products[tag],files,len(blob),sha(blob))
        b.update(ui=client_zip(a,c,page,zp,files,item['name']),cache=check_cache(files),input=item['input_sha256'])
        read(zp,sha(blob))
        seen.append(b)
    xp=safe_release(rows[0]['exe'],'.exe')
    need(xp==Path(exe_path),'primary_exe')
    exe=read(xp,rows[0]['exe_sha256'],cap=9_000_000)
    need(exe.startswith(b'MZ'),'exe_signature')
    read(lock_path,lock_sha)
    return dict(lock=lock_sha,products=seen,exe=sha(exe),bytes=len(exe),static_only=True,
                native_gate_required=True,source_gate_required=True,client_manifest=C64,
                client_gate_required=True,client_runs=0,product_runs=0)
