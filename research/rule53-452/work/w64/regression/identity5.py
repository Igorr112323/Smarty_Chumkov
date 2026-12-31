"""R64.5 static provenance. No product, builder, training, case or test imports."""
import ast,hashlib,json,re,zlib
from pathlib import Path
from identity4 import (ROOT,C64,XM,XP,MODEL,PRODUCT,PLUGIN,need,sha,js,stamp,known,module_info,source_id,model_id,
                       entrypoints,binding,client_registration,client_check)
from format3 import CACHES,PY,WEB,RUNTIME,INDEX,REPLACE
import paired5
SYS='runtime/release37/'
SUMMARY='94af5cce6bd5a2be4d00769a2dc13038e048ad4d5a0d86b33e9780d7dc612ba3'
ANCHORS={'README.md':'845cb0f4d2368c1d6b84d7fab8a6b0d9c55102511c7f2ccfe3ef39bfe50a10eb',
         'TECHNICAL.md':'ebb834308ff584a4d0e819550d351aacf1f46c9a2c55aab0d73fb056b23f9f06',
         'plan.md':'8c141bd4e83c2c699f5be5ba48ba8173349728fe9e4d4e8a001858af7651fdcb',
         'bind37.py':'91b0feb54136e7fe0084cbe9c600e6a7f5c43fc41831c67a93368f75a51a7016',
         'release37.py':'e23ef2801558fa72a913fcc5684b621426bbb16c043c417b9ef7a49ebfd5d621',
         'container37.py':'cb73a729772ac6a4ddc5084a62f07ecd5dff0d832894d3e77e978283128ee378',
         'native37.py':'752e02f2e2a17f2194e8238c419b2c5fe8e51cb4c620c4c57944918b88006552'}
XGD='6d82573936d05690681ff96a7f49deda1db3db8c55340778a758dd177f3421bc'
CORE='15274c78781fe1a875cbeff77d3b9132cc227e00eebd6a96e2a37fed4a73812c'
VIRTUAL=b'from .xp64 import infer64\n'
def controller(pins):
    docs={k:known(SYS+k,h)for k,h in ANCHORS.items()}
    record=json.loads(known(SYS+'control-a/summary.json',SUMMARY))
    need(record['schema']=='release-control.2' and record['generation']=='R37' and record['plan']==ANCHORS['plan.md'],'r37_generation')
    need(all(record[k] is False for k in ('executed','measured','accepted','release_built')),'r37_state')
    fields={n.targets[0].id:ast.literal_eval(n.value) for n in ast.parse(docs['bind37.py']).body
           if isinstance(n,ast.Assign) and getattr(n.targets[0],'id','') in ('FORM','RECIPE')}
    need(set(fields['FORM'])==set(fields['RECIPE'])==set(record['methods'])=={p['method'] for p in pins.values()},'registered_methods')
    for tag,pin in pins.items():
        method=pin['method']
        row=record['methods'][method]
        need(fields['FORM'][method]==[tag,pin['family'],'first',pin['zip'],pin['receipt'],pin['full'],pin['active']],'r37_technical')
        need(fields['RECIPE'][method]==pin['recipe'] and row['model_json']==pin['envelope'] and row['source_count']==pin['source_count'],'r37_projection')
        need(row['unchanged'] is True and len(row['rejected'])==10 and all(row['rejected'].values()),'r37_proof')
        for key,rel,h in [('input',SYS+'control-a/inputs/'+method+'.json',pin['r37']),
                          ('audit',SYS+'control-a/'+method+'-existing.json',pin['comparison']),
                          ('existing_zip','runtime/'+pin['folder']+'/standard/spanver-0.4.1.zip',pin['zip'])]:
            need(ROOT/rel==Path(row[key]['path']) and h==row[key]['sha256'],'r37_path')
            need((ROOT/rel).stat().st_size==row[key]['bytes'],'r37_bytes')
    return dict(programs=ANCHORS,summary=SUMMARY,verified_inputs=len(pins),generation='R37')
def projection(pin,record,model,deps):
    def load(rel,digest):
        need(deps[rel]==digest,'numerical_registration')
        raw=known(rel,digest)
        obj=json.loads(raw)
        need(js(obj)==raw,'numerical_encoding')
        return obj
    root=pin['path']
    full=load(root+'/models/'+pin['method']+'.json',pin['full'])
    xm=load('xm/models/XM-3127.json',XM)
    xp=load('xp/models/XP-2982.json',XP)
    stripped={k:v for k,v in xp.items() if k!='forest'}
    stripped['recipe']=xm['recipe']
    need(js(stripped)==js(xm) and set(xp['forest'])=={'E','T','W'},'xp_parent')
    core=dict(xp,forest={'W':xp['forest']['W']})
    need(stamp(core)==CORE==record['common_xp_active'] and len(core['forest']['W'][1])==72,'xp_projection')
    need(record['recipe']==pin['recipe']==full['recipe'] and record['full']==pin['full'],'numerical_recipe')
    kind=pin['form']
    selected=None
    if kind=='transport':
        need(set(full)==set(core)|{'xx','schema','switch'} and full['schema']=='xz64.1','xz_fields')
        need(js({k:full[k] for k in core})==js(dict(core,recipe=pin['recipe'])),'xz_parent')
        rank,head=full['xx']
        selected=full['switch']
        result=full
    else:
        dropped={'locator':{'qda'},'xz':{'schema','law','xz'},'benefit':{'schema','law','xz','benefit'}}[kind]
        need(set(full)==set(xp)|dropped|{'locator'} and record['common_xp']==XP,'full_layout')
        need(js({k:full[k] for k in xp})==js(dict(xp,recipe=pin['recipe'])),'full_xp')
        if kind=='benefit':
            xgd=load('xgd/models/XGD-523.json',XGD)
            need(record['xgd_parent']==XGD and js({k:v for k,v in full.items() if k!='benefit'})==js(dict(xgd,recipe=pin['recipe'])),'xge_parent')
        rank,heads=full['locator'][1]
        head=heads[1]
        result=dict(core,recipe=pin['recipe'],locator=[None,[rank,[None,head]]])
        if kind!='locator':
            need(len(full['xz'])==5 and full['schema']=='xz64.1','switch_layout')
            selected=full['xz'][1]
            result['xz']=[None,selected,None,None,None]
    need(len(rank)==42 and list(map(len,head))==[42,42,42],'locator_layout')
    if selected is not None:
        need(list(map(len,selected))==[52,52,5,5] and all(len(v)==53 for part in selected[2:] for v in part),'switch_widths')
    need(js(result)==js(model['model']) and stamp(result)==record['active']==pin['active'],'projection_active')
    need(js(result['theta'])==js(model['theta']) and len(model['theta'])==10,'theta_binding')
    return dict(full=pin['full'],active=pin['active'],active_no_lf=sha(js(result)[:-1]),recipe=pin['recipe'],
                reduction=stamp(record),forest_w=72,rank=42,head=[42,42,42],selector=selected is not None,
                common_xm=XM,common_xp=XP,xgd_parent=record.get('xgd_parent'))
def guide(raw,method):
    # Bytewise reconstruction of the three documented README substitutions, with exact uniqueness.
    for original,new in [('TECH-'+method,method),
            ('Демонстрационная сборка для инженерной проверки. Не оценивает качество.',
             'Исследовательская версия. Для приёмки требуется отдельное подтверждение.'),
            ('Техническая сборка с F29.','Включена коррекция F29.')]:
        need(raw.count(original.encode())==1,'technical_guide')
        raw=raw.replace(original.encode(),new.encode())
    return sha(raw)
def plugin_info(tag,pin,files,predicted):
    tree=ast.parse(files[PRODUCT])
    bridge=ast.parse(files[PLUGIN])
    imports=sorted(n.name for node in ast.walk(tree) if isinstance(node,ast.ImportFrom) and node.level==1
                    and node.module=='plugin64' for n in node.names)
    need(imports==sorted(['_xx_factory64']+([pin['switch']] if pin['switch'] else []))==predicted['imports'],'plugin_imports')
    decl=[n.name for n in bridge.body if isinstance(n,ast.FunctionDef)]
    need(len(decl)==len(set(decl)) and set(imports)|{'infer64','infer_channels64'}<=set(decl),'plugin_exports')
    need([n for n in decl if n.startswith('switch')]==([pin['switch']] if pin['switch'] else []),'plugin_selection')
    names=[n.name for n in ast.walk(bridge) if isinstance(n,ast.FunctionDef)]
    need('_adjust_factory64' not in names and predicted['edits_owner']=='spanver.product' and predicted['edits_sha']==paired5.F29,'plugin_edits')
    need(predicted['mandatory']==['spanver.product','spanver.plugin64'] and predicted['mode']==tag,'plugin_required')
    for path in (PRODUCT,PLUGIN):
        node=predicted['entries'][path[:-3].replace('/','.')]
        need(node['sha256']==sha(files[path]) and node['mandatory'] and node['f29']==(path==PRODUCT) and node['detector']==(path==PLUGIN),'module_binding')
    geom=tag=='L36'
    if geom:
        need({'_previous36','_expected36','switch36','_take34'}<=set(names),'xge_geometry')
        selected={n.name:n for n in bridge.body if isinstance(n,ast.FunctionDef)}
        sw=selected['switch36']
        compare=selected['_take34']
        wanted=ast.parse("g >= 0.70 and not prior33(g)[0]+0.85*offset[0]>0.05",mode='eval').body
        need(ast.dump(compare.body[-1].value)==ast.dump(wanted),'xge_boundary')
        wanted=ast.parse("_take34(g, _offset33(x, -1, model['xz'][1]))",mode='eval').body
        need(ast.dump(sw.body[-1].value)==ast.dump(wanted),'xge_weight_selection')
        used=[n for n in ast.walk(tree) if isinstance(n,ast.Call) and getattr(n.func,'id','')=='switch36']
        need(len(used)==1 and len(used[0].args)==7,'xge_dispatch')
    return dict(imports=imports,exports=decl,functions=len(names),xge_geometry=geom,sha256=sha(files[PLUGIN]))
def matched(pin,tag,d,files,receipt):
    method=pin['method']
    ctrl=json.loads(known(SYS+'control-a/inputs/'+method+'.json',pin['r37']))
    audit=json.loads(known(SYS+'control-a/'+method+'-existing.json',pin['comparison']))['technical']
    cfg=ctrl['configuration']
    prev=ctrl['engineering']
    need(ctrl['generation']=='R37' and ctrl['schema']=='release-input.2' and ctrl['procedure']==ANCHORS['plan.md'],'release_generation')
    need(ctrl['acceptance'] is False and ctrl['approved_build'] is False and Path(ctrl['root'])==ROOT/SYS,'release_control')
    need(ctrl['method']==cfg['method']==method and cfg['mode']==tag and cfg['version']=='0.4.1','configuration_method')
    need(cfg['recipe']==pin['recipe'] and cfg['full']==pin['full'] and cfg['active']==pin['active'],'configuration_projection')
    need(cfg['model_json']==pin['envelope'] and cfg['plugin']==pin['plugin']==d[PLUGIN],'configuration_model')
    need(cfg['placement']=='product' and cfg['edits']==paired5.F29 and cfg['template_wrapper'].encode()==VIRTUAL,'configuration_assembly')
    need(cfg['linked_source']==receipt['assembly_inputs'] and cfg['limits']==[4096,65536],'configuration_inputs')
    need(all(cfg[k]==receipt[k] for k in ('long','limits','reduction','theta','plugin_model','web','calibration','entry63')),'configuration_common')
    need({k:len(v) for k,v in ctrl['sources'].items()}==pin['source_count'],'configuration_counts')
    need(prev['zip']==pin['zip'] and prev['graph']==pin['graph'] and prev['resource']==d[RUNTIME],'reference_assets')
    need(prev['product']==d[PRODUCT] and prev['model_packed']==d[MODEL] and prev['model_json']==receipt['model_json'],'reference_model')
    need(audit['count']==86 and audit['checked_hash'] and audit['crc'] and audit['exact_rebuilt_caches'],'audit_flags')
    need(audit['receipt']['sha256']==pin['receipt'] and audit['zip']['sha256']==pin['zip'] and audit['changed_from_technical']==[],'audit_registration')
    need(audit['model_json']==receipt['model_json'] and audit['model_packed']==d[MODEL] and audit['product']==d[PRODUCT],'audit_source')
    need(audit['manifest']==d[INDEX] and {k:v['sha256'] for k,v in audit['members'].items()}==d,'audit_members')
    for path,info in audit['members'].items():
        need(info['bytes']==len(files[path]) and info['crc32']==format(zlib.crc32(files[path]),'08x'),'audit_member_crc')
    caches=sorted(k for k in d if k.lower().endswith(('.pyc','.pyo')) or '__pycache__' in k.lower())
    need(caches==sorted(CACHES.values()) and audit['pep552']=={k:files[k][:16].hex() for k in caches},'audit_pyc')
    need(receipt['bytecode']==[PY[t][0] for t in ('310','312')] and receipt['bytecode_no_debug_ranges']==['3.12.14'],'cache_interpreters')
    return ctrl,audit
def collect(tag,pin,ctrl,leg,receipt):
    dependencies={}
    def bind(path,digest=None):
        value=known(path,digest)
        dependencies[path]=sha(value)
        return len(value)
    for name in ('programs','plugin','browser'):
        collection=ctrl['sources'][name]
        need(len({p['path'] for p in collection})==len(collection),'duplicate_source')
        for p in collection:
            path=Path(p['path'])
            need(path.is_relative_to(ROOT),'source_location')
            rel=path.relative_to(ROOT).as_posix()
            if name=='programs':
                need(rel.startswith('runtime/') and (path.suffix in ('.py','.cjs','.md') or rel=='runtime/light33/template/runtime64.z'),'program_kind')
                if path.suffix=='.md':continue
            elif name=='plugin':
                need(path.suffix=='.py' or re.fullmatch(r'(?:xm|xp|xz|xgd|xga|xge)/models/[A-Z]+-[0-9]+\.json',rel),'plugin_kind')
            else:need(rel in ('webcompat/web.py','webcompat/build64.py'),'browser_source')
            need(bind(rel,p['sha256'])==p['bytes'],'registered_size')
    middle='runtime/'+pin['family']+'/'
    folder=pin['path']+('/transport/spanver/' if tag=='L34' else '/core/spanver/')
    need({p.name for p in (ROOT/folder).glob('*.py')}==set(leg['scripts']),'module_catalog')
    for key,h in leg['scripts'].items():need(dependencies[folder+key]==h,'module_identity')
    need(len(leg['scripts'])=={'L33':17,'L34':15,'L35':13,'L36':19}[tag],'module_counts')
    if tag!='L34':
        path=pin['path']+'64.py'
        bind(pin['path']+'/'+path,leg['scripts'][path])
    for k,h in receipt['sources'].items():need(dependencies['runtime/'+k]==h,'builder_inherited')
    need(set(leg['implementation'])==({'adapter36.py','project36.py','geometry36.py','build36.py','switch36.py'} if tag=='L36' else
                                    {'adapter.py','project33.py','patterns.py','build.py','switch33.py'}),'builder_inputs')
    for key,h in leg['implementation'].items():need(dependencies[middle+key]==h,'builder_hash')
    for key,h in leg.get('ancestors',{}).items():
        if key.endswith('.py'):need(dependencies['runtime/light33/'+key]==h,'builder_ancestor')
    need(dependencies['edits/adjust.py']==leg['edits']==paired5.F29 and dependencies['edits/edcheck.py']==leg['tests'],'edit_sources')
    need(dependencies['runtime/light28/encode.cjs']==leg['deflate']['engine'],'encoder_source')
    fit=['flow64.py','data64.py','xm/fit_xm.py','xm/xm_loss.py','xm/xm64.py','xp/fitxp.py','xp/xp64.py','xx/lossxx.py','xx/fitxx.py']
    if tag!='L35':fit.extend(['xz/fit_xz.py','xz/base_xz.py','xz/xz_loss.py','xz/xz_laws.py','xz/lossxx.py','xz/xm_loss.py'])
    if tag in ('L33','L36'):fit.append('xgd/fitxgd.py')
    if tag=='L35':fit.append('xga/fitxga.py')
    if tag=='L36':fit.extend(['xge/fitxge.py','xge/observe.py'])
    for name in fit:bind(name)
    inputs={'spanver/'+k:v for k,v in leg['scripts'].items()}
    inputs.update({'spanver/adjust.py':paired5.F29,PLUGIN:sha(VIRTUAL)})
    need(inputs==receipt['assembly_inputs'],'linked_source')
    return dependencies,inputs
def provenance(tag,pin,files,d,receipt,previous,numeric):
    ctrl,audit=matched(pin,tag,d,files,receipt)
    leg=receipt['l36' if tag=='L36' else 'l33']
    need(leg['mode']==receipt['link']['mode']==tag and leg['placement']=='product','method_registration')
    need(leg['table']==d[RUNTIME]==pin['runtime']==paired5.RESOURCE and leg['table_bytes']==len(files[RUNTIME]),'asset_binding')
    need(set(leg['changed'])==REPLACE|{PLUGIN,RUNTIME},'technical_delta')
    need(receipt['zip_pass'] and receipt['zip_bytes']==pin['zip_bytes']<=600000,'technical_size')
    need(receipt['entry63']==d['spanver/entry63.py'] and receipt['projection']['table']==d[RUNTIME] and receipt['projection']['source']==d[PRODUCT],'projection_source')
    need(receipt['name']==pin['name'] and receipt['version']=='0.4.1' and receipt['demo'] is True and receipt['identical_rebuild'] is True,'technical_receipt')
    need(receipt['manifest']==d['SHA256SUMS.txt'] and receipt['web']==d['spanver/web.py'] and receipt['plugin']=={PLUGIN:d[PLUGIN]},'receipt_signature')
    need(receipt['expanded']==sum(map(len,files.values())) and receipt['calibration']==d['spanver/share_calibration.json'],'receipt_lengths')
    old=previous['technical']['P6']
    need(old['zip']==leg['template'] and old['receipt']==leg['template_receipt'] and old['runtime']==paired5.TEMPLATE,'template_link')
    need(leg['template_projection']==XP,'template_model')
    ref=previous['reference']['P6']
    need(all(d[k]==v for k,v in ref.items() if k not in (PLUGIN,RUNTIME)),'template_files')
    src={k:h for k,h in d.items() if k.endswith('.py')}
    need(len(src)==70 and stamp(src)==receipt['code'],'source_signature')
    graph={}
    reviews=[]
    for path in sorted(src):
        graph[path],review=module_info(files[path])
        reviews.extend([path,n,name] for n,name in review)
    graph_info=receipt['training_graph']
    need(graph_info['isolated'] is True and graph_info['graph']==graph and stamp(graph)==pin['graph']==graph_info['graph_sha'],'registered_graph')
    need(reviews==graph_info['review']==[['spanver/exact_forests.py',60,'exec']],'known_review')
    need(set(graph_info['removed'])=={'spanver/lt/'+s+'.py' for s in ('__init__','base','compat','evaluator','trainer','transformer')},'omitted_package')
    deps,inputs=collect(tag,pin,ctrl,leg,receipt)
    predicted=audit['predicted_native']
    bridge=plugin_info(tag,pin,files,predicted)
    values,table,edits=paired5.validate(files[RUNTIME],files[PRODUCT],receipt['asset'],leg['native'],predicted)
    model=json.loads(numeric)
    need(receipt['content_sha']==receipt['model_json']==sha(numeric),'content_hash')
    need(stamp(model['model'])==receipt['plugin_model']==pin['active'],'active_hash')
    need(model['long']==receipt['long'] and model['schema']==ctrl['configuration']['schema'] and stamp(model['theta'])==receipt['theta'],'recipe_hash')
    need(sha(js(dict(model,name=pin['method']),sort=False))==pin['envelope'],'carrier_envelope')
    weights=projection(pin,receipt['reduction'],model,deps)
    pr=source_id(files[PRODUCT],pin['name'],d[MODEL],sha(numeric))
    mr=model_id(numeric,pin['name'])
    note=guide(files['README.txt'],pin['method'])
    signature=stamp(dict(product=pr,model=mr,graph=stamp(graph),deps=deps,weights=weights,imports=graph[PRODUCT],edits=edits,
                          table=table,bridge=bridge,input=pin['r37'],comparison=pin['comparison'],guide=note))
    return dict(dependencies=deps,graph=stamp(graph),modules=len(src),code=stamp(src),product=pr,model=mr,
                product_imports=graph[PRODUCT],assembly=stamp(inputs),dag=signature,weights=weights,
                dep_count=len(deps),fixed_asset=PRODUCT,client=entrypoints(files[PRODUCT],model,values),
                table=table,edits=edits,bridge=bridge,input_sha256=pin['r37'],comparison=pin['comparison'],
                envelope=pin['envelope'],guide=note,active_sources=len(leg['scripts']),archive_sha=d)
