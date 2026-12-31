"""R64.7 static provenance. No product, builder, training, case or test imports."""
import ast,hashlib,json,re,zlib
from pathlib import Path
from identity4 import (ROOT,C64,XM,XP,MODEL,PRODUCT,PLUGIN,need,sha,js,stamp,known,module_info,source_id,model_id,
                       entrypoints,binding,client_registration,client_check)
from format3 import CACHES,PY,WEB,RUNTIME,INDEX,REPLACE
import paired7,lexical7,numerical7 as num
from ancestry7 import parental,receipt43
SYS='runtime/release45/'
SUMMARY='62eb2b1fbb6de1b8f456a7dd2ae3d90edebf3d1d5cb36db1bd889594e358c698'
ANCHORS={
  "bind45b.py": "bdaed93ee4b98afa5d1eff0e747cddd6068c2c9e0479dc7f22ac670468c7dff7",
  "container45b.py": "c5b0a193ab3676e86397852fb7e949227f6c17ced2ea45571f592e0a255fe362",
  "native45.py": "01114f2cf867ca00223e379b254f64a46d3dedc4720c27bd82a2dcf56899d45b",
  "release45b.py": "844c19a0c76a054f4f2437acc8faae55dc33479047bec344a5b3ded37d237600",
  "plan.md": "c937c47e56dbc7fcc79b22d0dbe924f5f147e372b5e26397929debda5877d4eb",
  "trusted-checks.txt": "986ecb4ecd9bb3432920f424082aeff4ad77d53cb924c172c518ebc64d224ba6",
  "README.md": "45890d47426ddbdee14ea4e828790404b8ebf2bbd9394818d39d7229d395216d",
  "TECHNICAL.md": "d8263cea03109b17d2d9700b6802a4f903e6a43312ba2611b890c8ce7b61a50c"
}
VIRTUAL=b'from .xp64 import infer64\n'
def controller(pins):
    docs={k:known(SYS+k,h)for k,h in ANCHORS.items()}
    confirmations=docs['trusted-checks.txt'].decode('utf8').splitlines()
    expected={'Input unchanged '+v['method']+' '+v['r45']+' '+v['envelope'] for v in pins.values()}
    need(len(confirmations)==len(pins) and set(confirmations)==expected,'r45_trusted_inputs')
    record=json.loads(known(SYS+'control-b/summary.json',SUMMARY))
    need(record['schema']=='release-control.2' and record['generation']=='R45' and record['plan']==ANCHORS['plan.md'],'r45_generation')
    need(all(record[k] is False for k in ('executed','measured','accepted','release_built')),'r45_state')
    fields={n.targets[0].id:ast.literal_eval(n.value) for n in ast.parse(docs['bind45b.py']).body
           if isinstance(n,ast.Assign) and getattr(n.targets[0],'id','') in ('FORM','RECIPE','PLACEMENT')}
    need(fields['PLACEMENT']=={k:p['placement'] for k,p in pins.items()},'r45_placements')
    need(set(fields['FORM'])==set(fields['RECIPE'])==set(record['methods'])=={p['method'] for p in pins.values()},'registered_methods')
    for tag,pin in pins.items():
        method=pin['method']
        row=record['methods'][method]
        need(fields['FORM'][method]==pin['form45']==[tag,pin['family'],pin['folder'].split('/')[1],pin['zip'],pin['receipt'],pin['full'],pin['active']],'r45_technical')
        need(pin['folder']=='/'.join([pin['family'],fields['FORM'][method][2],tag,pin['placement'],method,tag]),'registered_path')
        need(fields['RECIPE'][method]==pin['recipe'] and row['model_json']==pin['envelope'] and row['source_count']==pin['source_count'],'r45_projection')
        required={'method','hash','weight','program','edits','legacy_edits','template29','template41','template43','plugin','resource','recipe','generation','zip'}
        need(row['unchanged'] is True and set(row['rejected'])==set(pin['refusals'])==required and all(row['rejected'].values()),'r45_proof')
        for key,rel,h in [('input',SYS+'control-b/inputs/'+method+'.json',pin['r45']),
                          ('audit',SYS+'control-b/'+method+'-existing.json',pin['comparison']),
                          ('existing_zip','runtime/'+pin['folder']+'/standard/spanver-0.4.1.zip',pin['zip'])]:
            need(ROOT/rel==Path(row[key]['path']) and h==row[key]['sha256'],'r45_path')
            need((ROOT/rel).stat().st_size==row[key]['bytes'],'r45_bytes')
    return dict(programs=ANCHORS,summary=SUMMARY,verified_inputs=len(pins),generation='R45')
def reductions(tag,leg,record,pin,active):
    # Verify the complete retained/omitted mapping independently of the R45 metadata.
    plan=num.NUM[pin['method']]
    full=json.loads(known(plan['folder']+'/models/'+pin['method']+'.json',pin['full']))
    source='runtime/light43/first/L43/product/XGJ-799/L43/standard/receipt.json'
    base=json.loads(known(source,leg['receipt']))['reduction']
    base.update(full=pin['full'],active=pin['active'],head=pin['method'],recipe=pin['recipe'],xgj_parent=num.XGJ)
    base['retained']['recipe']=stamp(pin['recipe'])
    if tag=='L46':base['omitted']['conv']=stamp(full['conv'])
    else:
        rows=full['bidirectional']
        chosen=rows[0][1]
        chosen[0]=chosen[1]=chosen[2][0]=None
        base['retained']['gate196']=stamp(active['gate196'])
        base['omitted']['bidirectional_except_gate196']=stamp(rows)
        chosen[0],chosen[1],chosen[2][0]=active['gate196']
        need(stamp(full)==pin['full'],'gate_inverse_weights')
    need(js(base)==js(record),'projection_audit')
    return stamp(record)
def projection(pin,record,model,deps):
    method=pin['method']
    plan=num.NUM[method]
    need(plan['recipe']==record['recipe']==pin['recipe'] and record['head']==method,'recipe_link')
    need(record['common_xp']==XP and record['common_xp_active']==num.CORE,'weight_core')
    need(record['xgj_parent']==num.XGJ and record['xgd_parent']==num.XGD,'weight_parent')
    need(plan['full']==pin['full']==record['full'] and plan['active']==pin['active']==record['active'],'weight_identity')
    checked=num.reconstruct(method,deps)
    need(js(checked)==js(model['model']) and js(checked['theta'])==js(model['theta']),'weight_reconstruction')
    if method=='XGP-196':
        need(stamp(checked['gate196'])==record['retained']['gate196'],'gate_record')
        need(len(js(checked))==74440 and len(js(checked)[:-1])==74439,'gate_stream')
        need(all(type(v)is float for x in checked['gate196'] for v in x) and min(checked['gate196'][1])>0,'gate_scale')
    return dict(full=pin['full'],active=pin['active'],active_no_lf=plan['plain'],recipe=pin['recipe'],
                reduction=stamp(record),forest_w=72,rank=42,head=[42,42,42],common_xm=XM,common_xp=XP,
                xgd_parent=num.XGD,xgj_parent=num.XGJ,xgj_projection=num.ACTIVE,gate=list(map(len,checked.get('gate196',[]))))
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
    moved=pin['placement']=='plugin'
    owner=PLUGIN if moved else PRODUCT
    need(imports==sorted(['_xx_factory64',pin['switch']]+(['_adjust_factory64'] if moved else [])+(['drop196'] if tag=='L47' else []))==predicted['imports'],'plugin_imports')
    decl=[n.name for n in bridge.body if isinstance(n,ast.FunctionDef)]
    need(len(decl)==len(set(decl)) and set(imports)|{'infer64','infer_channels64'}<=set(decl),'plugin_exports')
    need([n for n in decl if n.startswith('switch')]==([pin['switch']] if pin['switch'] else []),'plugin_selection')
    names=[n.name for n in ast.walk(bridge) if isinstance(n,ast.FunctionDef)]
    need(('_adjust_factory64' in names)==moved and predicted['edits_owner']==owner[:-3].replace('/','.') and predicted['edits_sha']==paired7.F41 and predicted['legacy_sha']==paired7.F29,'plugin_edits')
    need(predicted['mandatory']==['spanver.product','spanver.plugin64'] and predicted['mode']==tag,'plugin_required')
    for path in (PRODUCT,PLUGIN):
        node=predicted['entries'][path[:-3].replace('/','.')]
        need(node['sha256']==sha(files[path]) and node['mandatory'] and node['f41']==(path==owner) and node['detector']==(path==PLUGIN),'module_binding')
    functions={n.name:n for n in bridge.body if isinstance(n,ast.FunctionDef)}
    keys={'active38':'9fbbbf3a3052e158f32bc151c7a9c288f191bb7358e2ab89219468134fbb6a65',
          'switch38':'7edf3c62678598fc2f82b1e1be57d4b4c8bf656a8a26a7840ec5d10aa3aba10a'}
    need(all(k in functions and sha(ast.dump(functions[k]).encode())==v for k,v in keys.items()),'plugin_body')
    used=[n for n in ast.walk(tree) if isinstance(n,ast.Call) and getattr(n.func,'id','')==pin['switch']]
    need(len(used)==1 and len(used[0].args)==9 and not used[0].keywords,'plugin_dispatch')
    drop=[n for n in ast.walk(tree) if isinstance(n,ast.Call) and getattr(n.func,'id','')=='drop196']
    need(len(drop)==int(tag=='L47') and all(len(t.args)==7 and not t.keywords for t in drop),'drop_dispatch')
    return dict(imports=imports,exports=decl,functions=len(names),ast=keys,sha256=sha(files[PLUGIN]),drop196=len(drop))
def matched(pin,tag,d,files,receipt):
    method=pin['method']
    ctrl=json.loads(known(SYS+'control-b/inputs/'+method+'.json',pin['r45']))
    audit=json.loads(known(SYS+'control-b/'+method+'-existing.json',pin['comparison']))['technical']
    cfg=ctrl['configuration']
    prev=ctrl['engineering']
    need(ctrl['generation']=='R45' and ctrl['schema']=='release-input.2' and ctrl['procedure']==ANCHORS['plan.md'],'release_generation')
    need(ctrl['acceptance'] is False and ctrl['approved_build'] is False and Path(ctrl['root'])==ROOT/SYS,'release_control')
    need(ctrl['method']==cfg['method']==method and cfg['mode']==tag and cfg['version']=='0.4.1','configuration_method')
    need(cfg['recipe']==pin['recipe'] and cfg['full']==pin['full'] and cfg['active']==pin['active'],'configuration_projection')
    need(cfg['model_json']==pin['envelope'] and cfg['plugin']==pin['plugin']==d[PLUGIN],'configuration_model')
    need(cfg['placement']==pin['placement'] and cfg['edits']==paired7.F41 and cfg['legacy_edits']==paired7.F29 and cfg['template_wrapper'].encode()==VIRTUAL,'configuration_assembly')
    need(cfg['linked_source']==receipt['assembly_inputs'] and cfg['limits']==[4096,65536],'configuration_inputs')
    need(all(cfg[k]==receipt[k] for k in ('long','limits','reduction','theta','plugin_model','web','calibration','entry63')),'configuration_common')
    need({k:len(v) for k,v in ctrl['sources'].items()}==pin['source_count'],'configuration_counts')
    chain={'template29':('l41','d27fe4c092db51601f48ddc1f2de644d196ebb043ffaf40d0740721f796bde6c'),
           'template41':('l43','e9ca99ae3b8fd10c3574d776799a7209338e7c26102df9bbdc8729d15ce35d4a'),
           'template43':(tag.lower(),'6bce9a361b6802e91699ed984b602cad910f7239db9522a96cf2189993bc00db')}
    need(all(prev[k]==receipt[part]['reference']==h for k,(part,h) in chain.items()),'origin_chain')
    need(prev['zip']==pin['zip'] and prev['graph']==pin['graph'] and prev['resource']==d[RUNTIME],'reference_assets')
    need(prev['product']==d[PRODUCT] and prev['model_packed']==d[MODEL] and prev['model_json']==receipt['model_json'],'reference_model')
    native=audit['predicted_native']
    need(native['source_only'] is True and native['executable_built'] is False and native['name']==pin['name'],'native_role')
    need(native['model_json']==receipt['model_json'] and all(native['assets'][k]==d[k] for k in (MODEL,RUNTIME)),'native_payload')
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
                if rel=='runtime/release40/control-a/summary.json':
                    need(p['sha256']=='1d4cc50ab03da9f3ce1cdf93dc18c99cd53828fc860bb72ab390e33c1f51c2fe','r40_summary')
                    continue
                if rel=='runtime/release37/control-a/summary.json':
                    need(p['sha256']=='94af5cce6bd5a2be4d00769a2dc13038e048ad4d5a0d86b33e9780d7dc612ba3','r37_summary')
                    continue
                need(rel.startswith('runtime/') and (path.suffix in ('.py','.cjs','.md') or rel=='runtime/light33/template/runtime64.z'),'program_kind')
                if path.suffix=='.md':continue
            elif name=='plugin':
                if rel in {'edits41/all37-complete.json','edits41/all37-start.json','edits41/plan.md','edits41/tested2.json',
                           'transport799/artificial.json','transport799/plan.md','transport799/projections.json'}: continue
                if rel in {'xgo/models/full.json','xgp/models/full.json','qualification/port46/projections.json','qualification/port47/projections.json'}:continue
                need(path.suffix=='.py' or rel in {'transport799/active/full.json','qualification/port46/active/full.json','qualification/port47/active/full.json'}
                     or re.fullmatch(r'(?:xm|xp|xgd|xgj|xgp|xgo)/models/[A-Z]+-[0-9]+\.json',rel),'plugin_kind')
            else:need(rel in ('webcompat/web.py','webcompat/build64.py'),'browser_source')
            need(bind(rel,p['sha256'])==p['bytes'],'registered_size')
    middle='runtime/'+pin['family']+'/'
    parent=receipt['l38']
    folder=pin['path']+'/core/spanver/'
    need({p.name for p in (ROOT/folder).glob('*.py')}==set(leg['scripts']),'module_catalog')
    need(len(leg['scripts'])==19 and set(leg['scripts'])==set(parent['scripts'])|{pin['path']+'64.py'},'module_counts')
    need(all(leg['scripts'][k]==v for k,v in parent['scripts'].items()),'parent_scripts')
    for key,h in leg['scripts'].items():need(dependencies[folder+key]==h,'module_identity')
    for key,h in parent['scripts'].items():need(dependencies['xgj/core/spanver/'+key]==h,'parent_module_identity')
    path=pin['path']+'64.py'
    bind(pin['path']+'/'+path,leg['scripts'][path])
    for k,h in receipt['sources'].items():need(dependencies['runtime/'+k]==h,'builder_inherited')
    need(set(leg['implementation'])==set(pin['builder']) and leg['plan']==pin['plan'],'builder_inputs')
    need(all(pin['builder'][k]==v for k,v in pin['fixed'].items()),'registered_builders')
    for key,h in leg['implementation'].items():need(dependencies[middle+key]==pin['builder'][key]==h,'builder_hash')
    if tag=='L47':
        old={'adapter47.py':'222b8d9af086281a34854b7f72da7feb7d46b625a2295faace244c8a10a0fb5a',
             'project47.py':'f915532db54571f5ff0a263166ff1dad7ce1b93ed05dcdfe707b1cf37afbb6b1'}
        for key,h in old.items():bind(middle+key,h)
        before=known(middle+'adapter47.py',old['adapter47.py'])
        adjusted=before.replace(b'project47',b'project47b').replace(old['project47.py'].encode(),pin['fixed']['project47b.py'].encode())
        need(adjusted==known(middle+'adapter47b.py',pin['fixed']['adapter47b.py']),'adapter_revision')
        base=known(middle+'project47.py',old['project47.py'])
        revised=base.replace(b'len(exact_json(values))==74439',b'len(exact_json(values)[:-1])==74439')
        need(revised!=base and revised==known(middle+'project47b.py',pin['fixed']['project47b.py']),'length_revision')
    for g in ('l38','l41','l43'):
        for key,h in receipt[g]['implementation'].items():need(dependencies['runtime/light'+g[1:]+'/'+key]==h,'builder_parent')
    for key,h in parent['ancestors'].items():
        if key.endswith('.py'):need(dependencies['runtime/light33/'+key]==h,'builder_ancestor')
    need(dependencies['edits/adjust.py']==leg['prior_edits']==parent['edits']==paired7.F29,'old_edit_sources')
    need(dependencies['edits/edcheck.py']==leg['prior_tests']==parent['tests'],'old_edit_tests')
    need(dependencies['edits41/adjust.py']==leg['edits']==paired7.F41 and dependencies['edits41/edcheck2.py']==leg['tests'],'edit_sources')
    need(dependencies['runtime/light28/encode.cjs']==leg['deflate']['engine'],'encoder_source')
    fit=['flow64.py','data64.py','xm/fit_xm.py','xm/xm_loss.py','xm/xm64.py','xp/fitxp.py','xp/xp64.py','xx/lossxx.py','xx/fitxx.py',
         'xz/fit_xz.py','xz/base_xz.py','xz/xz_loss.py','xz/xz_laws.py','xz/lossxx.py','xz/xm_loss.py','xgd/fitxgd.py','xgj/fitxgj.py','xgj/xgj64.py']
    fit.append(pin['path']+'/fit'+pin['path']+'.py')
    for name in fit:bind(name)
    inputs={'spanver/'+k:v for k,v in leg['scripts'].items()}
    inputs.update({'spanver/adjust.py':paired7.F41,PLUGIN:sha(VIRTUAL)})
    need(inputs==receipt['assembly_inputs'],'linked_source')
    return dependencies,inputs
def provenance(tag,pin,files,d,receipt,previous,numeric):
    ctrl,audit=matched(pin,tag,d,files,receipt)
    leg=receipt[tag.lower()]
    orig=receipt['l38']
    need(orig['native']==leg['native'],'native_identity')
    need(leg['mode']==receipt['link']['mode']==tag and leg['placement']==pin['placement'],'method_registration')
    need(leg['table']==d[RUNTIME]==pin['runtime']==paired7.RESOURCE and leg['table_bytes']==len(files[RUNTIME]),'asset_binding')
    need(set(orig['changed'])==REPLACE|{PLUGIN,RUNTIME},'technical_delta')
    inherited=receipt43(tag,pin,files,receipt,leg,numeric)
    active,lexical=lexical7.restore(files,leg,pin)
    parent=parental(tag,pin,active)
    need(receipt['zip_pass'] and receipt['zip_bytes']==pin['zip_bytes']<=600000,'technical_size')
    need(receipt['entry63']==d['spanver/entry63.py'] and receipt['projection']['table']==d[RUNTIME] and receipt['projection']['source']==d[PRODUCT],'projection_source')
    need(receipt['name']==pin['name'] and receipt['version']=='0.4.1' and receipt['demo'] is True and receipt['identical_rebuild'] is True,'technical_receipt')
    need(receipt['manifest']==d['SHA256SUMS.txt'] and receipt['web']==d['spanver/web.py'] and receipt['plugin']=={PLUGIN:d[PLUGIN]},'receipt_signature')
    need(receipt['expanded']==sum(map(len,files.values())) and receipt['calibration']==d['spanver/share_calibration.json'],'receipt_lengths')
    old=previous['technical']['P6']
    need(old['zip']==orig['template'] and old['receipt']==orig['template_receipt'] and old['runtime']==paired7.TEMPLATE,'template_link')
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
    moved=pin['placement']=='plugin'
    owner=PLUGIN if moved else PRODUCT
    values,table,edits=paired7.validate(files[RUNTIME],active[owner],receipt['asset'],leg['native'],predicted,active[PRODUCT] if moved else None)
    model=json.loads(numeric)
    need(receipt['content_sha']==receipt['model_json']==sha(numeric),'content_hash')
    need(stamp(model['model'])==receipt['plugin_model']==pin['active'],'active_hash')
    need(model['long']==receipt['long'] and model['schema']==ctrl['configuration']['schema'] and stamp(model['theta'])==receipt['theta'],'recipe_hash')
    need(sha(js(dict(model,name=pin['method']),sort=False))==pin['envelope'],'carrier_envelope')
    weights=projection(pin,receipt['reduction'],model,deps)
    need(weights['reduction']==reductions(tag,leg,receipt['reduction'],pin,model['model']),'reduction_registration')
    pr=source_id(files[PRODUCT],pin['name'],d[MODEL],sha(numeric))
    mr=model_id(numeric,pin['name'])
    note=guide(files['README.txt'],pin['method'])
    signature=stamp(dict(product=pr,model=mr,graph=stamp(graph),deps=deps,weights=weights,imports=graph[PRODUCT],edits=edits,
                          parent=parent,attachment=inherited,lexical=lexical,table=table,bridge=bridge,input=pin['r45'],comparison=pin['comparison'],guide=note))
    return dict(dependencies=deps,graph=stamp(graph),modules=len(src),code=stamp(src),product=pr,model=mr,
                product_imports=graph[PRODUCT],assembly=stamp(inputs),dag=signature,weights=weights,
                dep_count=len(deps),fixed_asset=owner,client=entrypoints(active[PRODUCT],model,values),
                parent=parent,attachment=inherited,lexical=lexical,table=table,edits=edits,bridge=bridge,input_sha256=pin['r45'],comparison=pin['comparison'],
                envelope=pin['envelope'],guide=note,active_sources=len(leg['scripts']),archive_sha=d)
