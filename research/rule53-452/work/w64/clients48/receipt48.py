"""Strict receipt and package identity. Only registered paths are opened."""
import struct
from basis48 import *
import maps48
PREFIX='work/w64/'
ROOT='runtime/light48/'
PRIMARY='XGP-196'
SECOND='XGO-5'
def receipt(obj):
    return (json.dumps(obj,ensure_ascii=False,indent=2,sort_keys=True,allow_nan=False)+'\n').encode()
def expected(blob,hashcode,error):
    need(sha(blob)==hashcode,error)
    return blob
def pinned_inputs(a,extra,tech):
    # This is a collection of trusted scripts and technical receipts only.
    refs=dict(a['pins'])
    for it in (extra,tech):
        for rel,h in it['pins'].items():
            need(rel not in refs or refs[rel]==h,'pin_overlap')
            refs[rel]=h
    return refs
def records(a,extra,tech,proposal,old,files,blob,record):
    refs=pinned_inputs(a,extra,tech)
    leg=record['l48']
    need(leg['schema']=='technical48.1' and leg['mode']=='L48' and leg['placement']=='full' and
         leg['linked_plugin'] is True and leg['share']=='full' and leg['source_mode']=='L47','technical_family')
    need(leg['reference']==a['parents']['L47']['zip'] and leg['receipt']==a['parents']['L47']['receipt'],'technical_parent')
    need(leg['prior_product']==old['product'] and leg['prior_plugin']==old['plugin'][PLUG] and
         leg['prior_entry']==old['entry63'] and leg['e2']==a['transforms']['S51'],'technical_origin')
    need(leg['table']==a['resource'] and leg['table_bytes']==len(files[TABLE]),'technical_table')
    need(leg['lexical']=={PROD:proposal['lexical']} and leg['compressed']==proposal['files'],'technical_plan')
    need(leg['sv26']==witness(a,'runtime/light48/v26-results/first/complete.json')['control'],'technical_sv26')
    need(sorted(leg['changed'])==a['changed'] and leg['reused']==78,'technical_set')
    need(leg['plan']==refs[ROOT+'plan-d.md'] and leg['threshold']==595904,'technical_version')
    for key in ('proof','implementation'):
        declared=leg[key]
        need(len(declared)>0 and all(refs.get('runtime/'+k)==h for k,h in declared.items()),'technical_dependencies')
        need(tech[key]==declared,'technical_inventory')
    need(leg['proof']['share51/check01/complete.json']==refs['runtime/share51/check01/complete.json'],'shared_record')
    need(leg['implementation'][tech['builder']]==refs['runtime/'+tech['builder']],'builder')
    need(record['identical_rebuild'] is True and record['demo'] is True and record['name']=='TECH-'+PRIMARY and
         record['version']=='0.4.1' and record['zip_pass'] is True and record['count']==86,'technical_identity')
    need(record['zip']==tech['zip']==sha(blob) and record['zip_bytes']==tech['bytes']==len(blob)==594584,'technical_bytes')
    need(record['projection']['source']==extra['original'] and record['product']==extra['packed']==sha(files[PROD]),
         'packed_identity')
    need(record['plugin']=={PLUG:sha(files[PLUG])} and record['entry63']==sha(files[ENTRY]),'module_identity')
    need(record['manifest']==sha(files[INDEX]) and record['expanded']==sum(map(len,files.values())),'technical_listing')
    need(record['code']==stamp({key:sha(raw) for key,raw in files.items() if key.endswith('.py')}),'code_identity')
    need(record['model_packed']==sha(files[MODEL]) and record['content_sha']==record['model_json']==sha(inflated(files[MODEL])),'numeric_identity')
    need(record['web']==sha(files[WEB]) and record['calibration']==sha(files[CAL]),'fixed_ui')
    need(record['bytecode']==['3.10.11','3.12.14'] and record['bytecode_no_debug_ranges']==['3.12.14'],'technical_abi')
    need(record['training_graph']['isolated'] and record['training_graph']['removed']==old['training_graph']['removed'],'graph_isolated')
    for key in ('asset','theta','web','limits','model_json','model_packed','calibration','long','plugin_model',
                'source_listing','reduction','assembly_inputs','name','version','plans'):
        need(record[key]==old[key],'inherited_'+key)
    route=tech['base']+'/'
    receipts=[witness(tech,route+f'rebuild-{i}.json') for i in (1,2)]
    raw={key:value for key,value in record.items() if key!='identical_rebuild'}
    need(receipts[0]==receipts[1]==dict(sha256=sha(blob),size=len(blob),normalized_receipt=sha(receipt(raw))),'double_build')
    bodies={k:sha(files[k][16:]) for k in PYC}
    need(bodies==leg['body_sha256']==tech['bodies'],'checked_pyc_bodies')
    for i in (1,2):
        trial=witness(tech,route+f'diagnostic-{i}.json')
        need(trial['body']==bodies and trial['plan']==refs[ROOT+'plan-e.md'],'diagnostic_input')
        pairs=trial['pair']
        need(set(pairs)=={'3.10.11','3.12.14'} and all(len(v)==2 and v[0]==v[1] and
             re.fullmatch('[a-f0-9]{64}',v[0]) for v in pairs.values()),'diagnostic_pair')
    need(leg['lexical_origin']=='estimates/combined/spaces.json','map_provenance')
    ticket=witness(tech,route+'selected.json')
    need(ticket['receipt']==tech['receipt'] and ticket['sha256']==tech['zip'] and
         ticket['shell']['success'] and ticket['shell']['files_ok']==86 and ticket['deterministic'] and
         ticket['path']==tech['folder'][len(ROOT):] and ticket['checked'],'technical_selection')
    with zipfile.ZipFile(io.BytesIO(blob)) as z:
        for key in z.namelist():
            entry=z.getinfo(key)
            need(record['compression'][key][:2]==[entry.compress_type,entry.compress_size],'technical_stream')
            if key not in proposal['files']:continue
            row=proposal['files'][key]
            need(row['method']==entry.compress_type and row['packed']==entry.compress_size,'technical_deflate')
            i=entry.header_offset
            path_bytes,extra_bytes=struct.unpack_from('<HH',blob,i+26)
            offset=i+30+path_bytes+extra_bytes
            need(sha(blob[offset:offset+entry.compress_size])==row['encoded'],'technical_stream_sha')
    return dict(code=record['code'],graph=record['training_graph']['graph_sha'],implementation=stamp(leg['implementation']),
                proof=stamp(leg['proof']),rebuild=receipts[0]['normalized_receipt'],windows_shell_prior=ticket['shell']['files_ok'],
                technical_only=True,checked_streams=len(proposal['files']),members=len(files))
def ticket(a,extra,proposal,tech,parent,c,page):
    before,old,pin,ancestor,_=parent
    path=W/tech['folder']/'spanver-0.4.1.zip'
    blob=read(path,tech['zip'],cap=600000)
    record=strict(read(path.with_name('receipt.json'),tech['receipt']))
    files=unpack(blob,a)
    proof=maps48.proof(a,extra,proposal,before,old,files)
    identity=records(a,extra,tech,proposal,old,files,blob,record)
    info=model(a,files,'TECH-'+PRIMARY,pin)
    ui=client_zip(a,c,page,path,files,'TECH-'+PRIMARY)
    note=dict(folder=tech['folder'],zip=sha(blob),bytes=len(blob),receipt=tech['receipt'],model=info,client=ui,
              cache=check_cache(files),origin=proof,identity=identity)
    return files,record,pin,ancestor,note
def identity(a,extra,tech):
    refs=pinned_inputs(a,extra,tech)
    for path,key in tech['pins'].items():known(path,key)
    need(tech['anchors']==ANCHOR and tech['spaces']==maps48.SPACES and tech['method']==PRIMARY and
         tech['folder']==tech['base']+'/full/XGP-196/L48/standard','technical_registration')
    need(tech['base'].startswith(ROOT) and re.fullmatch(r'runtime/light48/[A-Za-z0-9_-]+/L48',tech['base']),'technical_folder')
    need(tech['bytes']==594584 and tech['zip'] not in {p['zip'] for p in a['parents'].values()},'technical_hash')
    return refs
def proofs(a,extra,proposal,tech,c,page):
    identity(a,extra,tech)
    parents={tag:source_parent(a,tag,c,page) for tag in ('L46','L47')}
    parents['L48']=ticket(a,extra,proposal,tech,parents['L47'],c,page)
    return parents
def changed(a,old,files):
    need(set(old)==set(files) and {k for k in old if old[k]!=files[k]}==set(a['issue']),'issue_files')
def release_text(old,files):
    updated=old[PROD]
    for key,value in (('NAME',fields(files[PROD])['NAME']),('MODEL_SHA',sha(files[MODEL])),
                      ('NUMERIC_SHA',sha(inflated(files[MODEL])))):
        target=key.encode()+b' = '
        candidates=[row for row in updated.splitlines(keepends=True) if row.startswith(target)]
        need(len(candidates)==1 and candidates[0]==target+repr(fields(old[PROD])[key]).encode()+b'\n','issue_literal')
        updated=maps48.single(updated,candidates[0],target+repr(value).encode()+b'\n')
    need(updated==files[PROD],'issue_product')
def release_form(a,baseline,files,method):
    old,_,pin,ancestor,_=baseline
    need(pin['method']==method,'issue_method')
    info=model(a,files,method,pin)
    changed(a,old,files)
    release_text(old,files)
    need(sha(files['README.txt'])==ancestor['guide'],'issue_guide')
    need(sha(inflated(files[MODEL]))==ancestor['envelope'],'issue_weights')
    need(files[INDEX]==''.join(sha(raw)+'  '+key+'\n' for key,raw in sorted(files.items()) if key!=INDEX).encode('ascii'),'issue_index')
    return info
