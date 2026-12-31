"""R64.6 static provenance. No product, builder, training, case or test imports."""
import ast,hashlib,json,re,zlib
from pathlib import Path
from identity4 import (ROOT,C64,XM,XP,MODEL,PRODUCT,PLUGIN,need,sha,js,stamp,known,module_info,source_id,model_id,
                       entrypoints,binding,client_registration,client_check)
from format3 import CACHES,PY,WEB,RUNTIME,INDEX,REPLACE
import paired6
SYS='runtime/release40/'
SUMMARY='1d4cc50ab03da9f3ce1cdf93dc18c99cd53828fc860bb72ab390e33c1f51c2fe'
ANCHORS={
  "README.md": "3934da52b95ceb06dfde33a81cb6ca787603e9347b7ecd3e19dfa868f3e61fc4",
  "TECHNICAL.md": "b02e4f0ae00830c7b47907d9bfd9066aed01616f669adedff9312a38dc1c410f",
  "plan.md": "9f5ee7347b274fd7eebf28d914c6e25a4227d109f66a8d4875b1b83ff4f4534d",
  "release40.py": "aceb62a2bd6efb4f9fe07d72593c42279f2dea292f0332c654e8ee95b8554269",
  "bind40.py": "a274539cd3a04b8340aa34e220eef325e230d7cf55de5b59dfefe2052a595a63",
  "native40.py": "39f8565f5a34a3b437385eaae428714192909cc4d41766c43fb814c46fff01f5",
  "container40.py": "f9cce3216170d60e7805106e82feb0471c8bdb52092316144287648f96431691"
}
XGD='6d82573936d05690681ff96a7f49deda1db3db8c55340778a758dd177f3421bc'
CORE='15274c78781fe1a875cbeff77d3b9132cc227e00eebd6a96e2a37fed4a73812c'
VIRTUAL=b'from .xp64 import infer64\n'
def controller(pins):
    docs={k:known(SYS+k,h)for k,h in ANCHORS.items()}
    record=json.loads(known(SYS+'control-a/summary.json',SUMMARY))
    need(record['schema']=='release-control.2' and record['generation']=='R40' and record['plan']==ANCHORS['plan.md'],'r40_generation')
    need(all(record[k] is False for k in ('executed','measured','accepted','release_built')),'r40_state')
    fields={n.targets[0].id:ast.literal_eval(n.value) for n in ast.parse(docs['bind40.py']).body
           if isinstance(n,ast.Assign) and getattr(n.targets[0],'id','') in ('FORM','RECIPE')}
    need(set(fields['FORM'])==set(fields['RECIPE'])==set(record['methods'])=={p['method'] for p in pins.values()},'registered_methods')
    for tag,pin in pins.items():
        method=pin['method']
        row=record['methods'][method]
        need(fields['FORM'][method]==[tag,pin['family'],'first',pin['zip'],pin['receipt'],pin['full'],pin['active']],'r40_technical')
        need(fields['RECIPE'][method]==pin['recipe'] and row['model_json']==pin['envelope'] and row['source_count']==pin['source_count'],'r40_projection')
        need(row['unchanged'] is True and len(row['rejected'])==12 and all(row['rejected'].values()),'r40_proof')
        for key,rel,h in [('input',SYS+'control-a/inputs/'+method+'.json',pin['r40']),
                          ('audit',SYS+'control-a/'+method+'-existing.json',pin['comparison']),
                          ('existing_zip','runtime/'+pin['folder']+'/standard/spanver-0.4.1.zip',pin['zip'])]:
            need(ROOT/rel==Path(row[key]['path']) and h==row[key]['sha256'],'r40_path')
            need((ROOT/rel).stat().st_size==row[key]['bytes'],'r40_bytes')
    return dict(programs=ANCHORS,summary=SUMMARY,verified_inputs=len(pins),generation='R40')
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
    xgd=load('xgd/models/XGD-523.json',XGD)
    need(record['xgd_parent']==XGD and record['common_xp']==XP,'xgd_parent')
    need(set(xgd)==set(xp)|{'schema','law','locator','xz'} and xgd['schema']=='xz64.1','xgd_layout')
    need(js({k:xgd[k] for k in xp})==js(dict(xp,recipe=xgd['recipe'])),'xgd_common')
    rank,heads=xgd['locator'][1]
    head=heads[1]
    selected=xgd['xz'][1]
    need(len(rank)==42 and list(map(len,head))==[42,42,42],'locator_layout')
    need(list(map(len,selected))==[52,52,5,5] and all(len(v)==53 for part in selected[2:] for v in part),'switch_widths')
    additional={'letters':{'letters','tables'},'joint':{'joint'}}[kind]
    need(set(full)==set(xgd)|additional and js({k:full[k] for k in xgd})==js(dict(xgd,recipe=pin['recipe'])),'head_parent')
    if kind=='letters':
        tables=full['tables']
        letters=full['letters']
        need(len(tables)==2 and len(letters)==3,'letters_shape')
        for row,lo,hi in zip(tables,(0,-64),(31,64),strict=True):
            need(len(row)==4096 and all(type(v) is int and lo<=v<=hi for v in row),'letters_table')
        for (mu,scale,rows),n in zip(letters,(16,16,32),strict=True):
            need(len(rows)==3 and all(len(x)==n and all(type(v)is int for v in x) for x in [mu,scale,*rows]),'letters_widths')
        result=dict(core,recipe=pin['recipe'],locator=[None,[rank,[None,head]]],xz=[None,selected,None,None,None],
                    tables=tables,letters=[mu,scale,rows[:2]])
        need(js(load('transport799/active/full.json',pin['active']))==js(result),'letters_projection')
    else:
        need(set(full['joint'])==set('012345'),'joint_heads')
        joint=full['joint']['3']
        use=tuple(range(22))+tuple(range(40,87))
        need(len(joint)==3 and all(len(row)==111 and all(type(v) in (int,float) for v in row) for row in joint),'joint_widths')
        need(all(joint[0][i]==0 for i in range(111) if i not in use),'joint_center')
        keep=[[r[j] for j in use] for r in joint]
        result=dict(core,recipe=pin['recipe'],xx=[rank,head],keep=keep,drop=[selected[0],selected[1],selected[3][0]])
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
            ('Техническая сборка с F41.','Включена коррекция F41.')]:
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
    need('_adjust_factory64' not in names and predicted['edits_owner']=='spanver.product' and predicted['edits_sha']==paired6.F41 and predicted['legacy_sha']==paired6.F29,'plugin_edits')
    need(predicted['mandatory']==['spanver.product','spanver.plugin64'] and predicted['mode']==tag,'plugin_required')
    for path in (PRODUCT,PLUGIN):
        node=predicted['entries'][path[:-3].replace('/','.')]
        need(node['sha256']==sha(files[path]) and node['mandatory'] and node['f41']==(path==PRODUCT) and node['detector']==(path==PLUGIN),'module_binding')
    functions={n.name:n for n in bridge.body if isinstance(n,ast.FunctionDef)}
    keys={'L41':{'active38':'9fbbbf3a3052e158f32bc151c7a9c288f191bb7358e2ab89219468134fbb6a65',
                 'switch38':'7edf3c62678598fc2f82b1e1be57d4b4c8bf656a8a26a7840ec5d10aa3aba10a'},
          'L42':{'veto39':'2bb7661f7b9134d2f1a1204227222f42651fa6c2a91510bec1f28198cbaac671',
                 'switch39':'f5e9039f404ebef273324c17397b30655687abef23898b0680752fd05e2a72d9'}}[tag]
    need(all(k in functions and sha(ast.dump(functions[k]).encode())==v for k,v in keys.items()),'plugin_body')
    used=[n for n in ast.walk(tree) if isinstance(n,ast.Call) and getattr(n.func,'id','')==pin['switch']]
    need(len(used)==1 and len(used[0].args)==(9 if tag=='L41' else 7) and not used[0].keywords,'plugin_dispatch')
    return dict(imports=imports,exports=decl,functions=len(names),ast=keys,sha256=sha(files[PLUGIN]))
def matched(pin,tag,d,files,receipt):
    method=pin['method']
    ctrl=json.loads(known(SYS+'control-a/inputs/'+method+'.json',pin['r40']))
    audit=json.loads(known(SYS+'control-a/'+method+'-existing.json',pin['comparison']))['technical']
    cfg=ctrl['configuration']
    prev=ctrl['engineering']
    need(ctrl['generation']=='R40' and ctrl['schema']=='release-input.2' and ctrl['procedure']==ANCHORS['plan.md'],'release_generation')
    need(ctrl['acceptance'] is False and ctrl['approved_build'] is False and Path(ctrl['root'])==ROOT/SYS,'release_control')
    need(ctrl['method']==cfg['method']==method and cfg['mode']==tag and cfg['version']=='0.4.1','configuration_method')
    need(cfg['recipe']==pin['recipe'] and cfg['full']==pin['full'] and cfg['active']==pin['active'],'configuration_projection')
    need(cfg['model_json']==pin['envelope'] and cfg['plugin']==pin['plugin']==d[PLUGIN],'configuration_model')
    need(cfg['placement']=='product' and cfg['edits']==paired6.F41 and cfg['legacy_edits']==paired6.F29 and cfg['template_wrapper'].encode()==VIRTUAL,'configuration_assembly')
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
                if rel=='runtime/release37/control-a/summary.json':
                    need(p['sha256']=='94af5cce6bd5a2be4d00769a2dc13038e048ad4d5a0d86b33e9780d7dc612ba3','r37_summary')
                    continue
                need(rel.startswith('runtime/') and (path.suffix in ('.py','.cjs','.md') or rel=='runtime/light33/template/runtime64.z'),'program_kind')
                if path.suffix=='.md':continue
            elif name=='plugin':
                if rel in {'edits41/all37-complete.json','edits41/all37-start.json','edits41/plan.md','edits41/tested2.json',
                           'transport799/artificial.json','transport799/plan.md','transport799/projections.json'}: continue
                need(path.suffix=='.py' or rel in {'transport799/active/full.json','xgi/projection-XGI-4215.json'}
                     or re.fullmatch(r'(?:xm|xp|xgd|xgj|xgi)/models/[A-Z]+-[0-9]+\.json',rel),'plugin_kind')
            else:need(rel in ('webcompat/web.py','webcompat/build64.py'),'browser_source')
            need(bind(rel,p['sha256'])==p['bytes'],'registered_size')
    middle='runtime/'+pin['family']+'/'
    parent=receipt[leg['source_mode'].lower()]
    folder=pin['path']+'/core/spanver/'
    need({p.name for p in (ROOT/folder).glob('*.py')}==set(leg['scripts'])==set(parent['scripts']),'module_catalog')
    need(leg['scripts']==parent['scripts'] and len(leg['scripts'])=={'L41':18,'L42':17}[tag],'module_counts')
    for key,h in leg['scripts'].items():need(dependencies[folder+key]==h,'module_identity')
    path=pin['path']+'64.py'
    bind(pin['path']+'/'+path,leg['scripts'][path])
    for k,h in receipt['sources'].items():need(dependencies['runtime/'+k]==h,'builder_inherited')
    need(set(leg['implementation'])=={'adapter41.py','build41.py'},'builder_inputs')
    for key,h in leg['implementation'].items():need(dependencies[middle+key]==h,'builder_hash')
    for key,h in parent['implementation'].items():need(dependencies['runtime/'+leg['source']+'/'+key]==h,'builder_parent')
    for key,h in parent['ancestors'].items():
        if key.endswith('.py'):need(dependencies['runtime/light33/'+key]==h,'builder_ancestor')
    need(dependencies['edits/adjust.py']==leg['prior_edits']==parent['edits']==paired6.F29,'old_edit_sources')
    need(dependencies['edits/edcheck.py']==leg['prior_tests']==parent['tests'],'old_edit_tests')
    need(dependencies['edits41/adjust.py']==leg['edits']==paired6.F41 and dependencies['edits41/edcheck2.py']==leg['tests'],'edit_sources')
    need(dependencies['runtime/light28/encode.cjs']==leg['deflate']['engine'],'encoder_source')
    fit=['flow64.py','data64.py','xm/fit_xm.py','xm/xm_loss.py','xm/xm64.py','xp/fitxp.py','xp/xp64.py','xx/lossxx.py','xx/fitxx.py',
         'xz/fit_xz.py','xz/base_xz.py','xz/xz_loss.py','xz/xz_laws.py','xz/lossxx.py','xz/xm_loss.py','xgd/fitxgd.py']
    fit.append(pin['path']+'/fit'+pin['path']+'.py')
    for name in fit:bind(name)
    inputs={'spanver/'+k:v for k,v in leg['scripts'].items()}
    inputs.update({'spanver/adjust.py':paired6.F41,PLUGIN:sha(VIRTUAL)})
    need(inputs==receipt['assembly_inputs'],'linked_source')
    return dependencies,inputs
def provenance(tag,pin,files,d,receipt,previous,numeric):
    ctrl,audit=matched(pin,tag,d,files,receipt)
    leg=receipt['l41']
    orig=receipt[leg['source_mode'].lower()]
    need(orig['mode']==leg['source_mode']=={'L41':'L38','L42':'L39'}[tag] and leg['source']=='light'+leg['source_mode'][1:],'parent_mode')
    need(orig['native']==leg['native'] and leg['prior_plugin']==pin['plugin'],'native_identity')
    need(leg['mode']==receipt['link']['mode']==tag and leg['placement']=='product','method_registration')
    need(leg['table']==d[RUNTIME]==pin['runtime']==paired6.RESOURCE and leg['table_bytes']==len(files[RUNTIME]),'asset_binding')
    need(set(orig['changed'])==REPLACE|{PLUGIN,RUNTIME} and set(leg['changed'])==REPLACE-{MODEL} and leg['reused']==81,'technical_delta')
    need(receipt['zip_pass'] and receipt['zip_bytes']==pin['zip_bytes']<=600000,'technical_size')
    need(receipt['entry63']==d['spanver/entry63.py'] and receipt['projection']['table']==d[RUNTIME] and receipt['projection']['source']==d[PRODUCT],'projection_source')
    need(receipt['name']==pin['name'] and receipt['version']=='0.4.1' and receipt['demo'] is True and receipt['identical_rebuild'] is True,'technical_receipt')
    need(receipt['manifest']==d['SHA256SUMS.txt'] and receipt['web']==d['spanver/web.py'] and receipt['plugin']=={PLUGIN:d[PLUGIN]},'receipt_signature')
    need(receipt['expanded']==sum(map(len,files.values())) and receipt['calibration']==d['spanver/share_calibration.json'],'receipt_lengths')
    old=previous['technical']['P6']
    need(old['zip']==orig['template'] and old['receipt']==orig['template_receipt'] and old['runtime']==paired6.TEMPLATE,'template_link')
    need(orig['template_projection']==XP,'template_model')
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
    values,table,edits=paired6.validate(files[RUNTIME],files[PRODUCT],receipt['asset'],leg['native'],predicted)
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
                          table=table,bridge=bridge,input=pin['r40'],comparison=pin['comparison'],guide=note))
    return dict(dependencies=deps,graph=stamp(graph),modules=len(src),code=stamp(src),product=pr,model=mr,
                product_imports=graph[PRODUCT],assembly=stamp(inputs),dag=signature,weights=weights,
                dep_count=len(deps),fixed_asset=PRODUCT,client=entrypoints(files[PRODUCT],model,values),
                table=table,edits=edits,bridge=bridge,input_sha256=pin['r40'],comparison=pin['comparison'],
                envelope=pin['envelope'],guide=note,active_sources=len(leg['scripts']),archive_sha=d)
