"""Static proof of the new owner, the historical source paths and the unchanged test selection."""
import ast, json, re, sys
from pathlib import Path
import gate48 as gc
import maps48 as mapped
import format7 as parent
import identity7 as old
import paired7, lexical7, scope6
from format3 import PROD,PLUGIN,RUNTIME,MODEL,REPLACE,sha,need,index,uncompressed
from identity4 import module_info,known,stamp,source_id,model_id,entrypoints,client_check,client_registration,js
from identity7 import guide
HERE=Path(__file__).resolve().parent
REG=HERE.parent/'regression'
BEFORE='c794bf06a36528a1ea4d9572058aeb4ce9625f2297b8f87625a0a03ed07c2c93'
ATT='d048f27d8e5fc3d0fd64f501550b2762d5f029560916713c2feaf1342b673cb6'
PROOF='2e8d0a90666d72dd515278d4a8ed98410249b778dedccb9f0e82fed2705ada85'
ADMISSION='3dba6b9cffe1bcc5e80849c9543d2437723d19786a49b81ff846f580056b4c9c'
MAIN='XGP-196'
COMPARE='XGO-5'
KEYS={'L48':'work/w64/runtime/release52/control-a/inputs/XGP-196.json','L46':'work/w64/runtime/release45/control-b/inputs/XGO-5.json'}
PRIOR={'L48':'L47','L46':'L46'}
def client_identity():
    fixed,bundle=gc.prepare()
    note=gc.admission(fixed)
    need(gc.stamp(fixed)==PROOF and gc.stamp(note)==ADMISSION,'client_current')
    products=gc.proofs(*bundle)
    need({tag:row[-1] for tag,row in products.items()}==note['products'],'client_proof')
    return fixed,bundle,products
def binding(tag,src,bridge):
    # L48 exports references to the one AST-confirmed implementation, with no hot-path plugin import.
    need(tag=='L48','binding_version')
    fac=ast.parse(bridge)
    defs=mapped.defs(fac)
    aliases={}
    for item in fac.body:
        if isinstance(item,ast.Assign) and isinstance(item.value,ast.Attribute):
            expr=item.value
            if getattr(expr.value,'id',None)=='_implementation48':
                key=item.targets[0].id
                need(len(item.targets)==1 and key==expr.attr and key not in aliases,'plugin_exports')
                aliases[key]=expr.attr
    required={'_xx_factory64','_adjust_factory64','drop196','switch38','active38','features196','margin196','signals196','score196','below196'}
    need(required<=aliases.keys() and len(aliases)==48 and {'infer64','infer_channels64'}<=defs.keys(),'plugin_exports')
    wrapper=[x for x in fac.body if isinstance(x,ast.Assign) and getattr(x.targets[0],'id','')=='_implementation48']
    need(len(wrapper)==1 and ast.unparse(wrapper[0].value)=='_runtime48()','plugin_api')
    imports=[(x.level,x.module,a.name,a.asname) for x in fac.body if isinstance(x,ast.ImportFrom) for a in x.names if a.name=='_runtime48']
    need(imports==[(1,'product','_runtime48',None)],'plugin_owner')
    root=ast.parse(src)
    owner=[x for x in ast.walk(root) if isinstance(x,ast.FunctionDef) and x.name=='_runtime48']
    need(len(owner)==1 and owner[0] in root.body and [ast.unparse(x) for x in owner[0].decorator_list]==['lru_cache(maxsize=1)'],'plugin_factory')
    nested=mapped.defs(owner[0])
    need(required<=nested.keys() and not required & defs.keys(),'detector_owner')
    need(not any(isinstance(n,ast.ImportFrom) and n.module=='plugin64' for n in ast.walk(root)),'runtime_import')
    seen=[]
    for node in ast.walk(root):
        if isinstance(node,ast.Assign) and isinstance(node.value,ast.Attribute) and isinstance(node.value.value,ast.Call):
            if getattr(node.value.value.func,'id','')!='_runtime48':continue
            name=node.value.attr
            need(ast.unparse(node.targets[0])==name and len(node.targets)==1 and ast.unparse(node.value.value)=='_runtime48()','binding_name')
            seen.append(name)
    need(sorted(seen)==['_adjust_factory64','_xx_factory64','drop196','switch38','switch38'],'binding_count')
    for key,n,args in [('switch38',2,9),('drop196',1,7)]:
        calls=[x for x in ast.walk(root) if isinstance(x,ast.Call) and getattr(x.func,'id','')==key]
        need(len(calls)==n and all(len(x.args)==args and not x.keywords for x in calls),'binding_calls')
    need(sha(bridge)=='01e84a9c4d82622ee5301c3370786421b6533d3477624d3f7640aa3d849a2e3c','bridge_identity')
    return dict(imports=[],exports=sorted(aliases),owner='spanver.product',factory='_runtime48',
        calls=sorted(seen),sha256=sha(bridge),functions=len(nested),drop196=1,
        ast={key:sha(ast.dump(fn).encode()) for key,fn in nested.items()})
def api_check(tag,pin,files,evidence):
    if tag=='L46':
        return old.plugin_info(tag,pin,files,evidence)
    return binding(tag,files[PROD],files[PLUGIN])
def active_sources(files,record,tag,pin):
    if tag=='L46':return lexical7.restore(files,record,pin)
    lexical=record.get('lexical',{})
    need(set(lexical)=={PROD},'lexical_layout')
    original=lexical7.recover(files[PROD],lexical[PROD])
    need(sha(original)==pin['uncompressed'][PROD] and old.stamp(lexical)==pin['lexical'],'lexical_sha')
    need(len(original)-len(files[PROD])==24282 and lexical[PROD]['gaps']==6475,'lexical_size')
    return {PROD:original,PLUGIN:files[PLUGIN]},dict(compacted=True,restored=24282,origin={PROD:sha(original),PLUGIN:sha(files[PLUGIN])},inverse=stamp(lexical))
def parent_check(tag,pin,active):
    if tag=='L46':return old.parental(tag,pin,active)
    need(sha(active[PLUGIN])==pin['uncompressed'][PLUGIN],'origin_plugin')
    need(sha(active[PROD])==pin['uncompressed'][PROD],'origin_product')
    return dict(source=pin['source'],ancestor=pin['ancestor'],plugin=pin['plugin'],product=pin['uncompressed'][PROD])
def dependency(files,record):
    imports={}
    flagged=[]
    sources={k:sha(v) for k,v in files.items() if k.endswith('.py')}
    for k in sorted(sources):
        names,review=module_info(files[k])
        imports[k]=names
        flagged.extend([k,n,name] for n,name in review)
    graph=record['training_graph']
    need(len(sources)==70 and stamp(sources)==record['code'],'source_signature')
    need(graph['isolated'] and graph['graph']==imports and stamp(imports)==graph['graph_sha'],'dependency_graph')
    need(flagged==graph['review']==[['spanver/exact_forests.py',60,'exec']],'review_inventory')
    return imports
def classify(previous,pins):
    study=scope6.inventory(previous,pins)
    need(study==previous['formats']['test_scope'],'same_classification')
    for path,h in previous['inputs'].items():
        contents=known('regression/pinned/'+path,h)
        for marker in (b'_runtime48',b'_implementation48',b'_common51',b'_expand48',b'drop196',b'gate196',b'below196',
                       b'signals196',b'features196',b'score196',b'XGP-196',b'XGO-5'):
            need(marker not in contents,'selection_coupling')
    need(len(study['rows'])==70 and study['node_count']==70 and study['scripts_sha']==stamp(previous['inputs']),'test_count')
    return study
def routes(tag,files,parent_identity):
    official=scope6.package_check(files)
    original=parent_identity['legacy_routes']
    if tag=='L48':
        need(official==dict(original,legacy_zlib='96757aaafc24427ddf4e0bcd7f31df40f4b5423c3f0a614000acae93b6718bd0'),'legacy_routes')
        need(sha(files[gc.TREE])=='dd7073cd8068576464ecd389e1a12a7a0467341d0a2b4b731473b7146c962fd8','legacy_reader')
    else:need(official==original,'legacy_routes')
    return official
def ancestry(tag,pin,packet,client_refs,prior):
    files,rec,prior_pin,previous,summary=packet
    d=index(files)
    need(sha(files[PLUGIN])==pin['plugin'] and sha(files[RUNTIME])==pin['runtime'],'asset_pair')
    need(rec['zip']==pin['zip'] and rec['name']==pin['name'] and pin['method']==prior_pin['method'],'tech_identity')
    body=uncompressed(files[MODEL],'model_stream')
    values,keys,bind,table=paired7.parsed(files[RUNTIME])
    active,lexical=active_sources(files,rec[tag.lower()],tag,pin)
    ancestor=parent_check(tag,pin,active)
    graph=dependency(files,rec)
    need(stamp(graph)==pin['graph'] and rec['code']==pin['code'],'program_binding')
    model=json.loads(body)
    need(js(model,sort=False)==body and stamp(model['model'])==pin['active'],'numeric_ancestry')
    need(source_id(files[PROD],pin['name'],d[MODEL],sha(body))==pin['source_id'],'technical_source')
    need(model_id(body,pin['name'])==previous['model'],'model_parent')
    client=entrypoints(active[PROD],model,values)
    need(client==previous['client'] and module_info(files[PROD])[0]==graph[PROD],'client_graph')
    bridge=previous['bridge'] if tag=='L46' else binding(tag,active[PROD],active[PLUGIN])
    edits=paired7.placement(active[PROD],values,keys)
    need(edits==previous['edits'] and table==previous['table'] and edits['identical_recovery'],'inline_edits')
    need(rec['asset']['bound']==bind and rec['asset']['payload']==paired7.RESOURCE,'table_ownership')
    need(pin['parent_dag']==previous['dag'] and previous['archive_sha'][MODEL]==d[MODEL],'training_origin')
    need(pin['parent_dag']==parent.DAGS[PRIOR[tag]] and previous==prior['formats']['identity'][PRIOR[tag]],'control_parent')
    need(guide(files['README.txt'],pin['method'])==previous['guide'],'guide_registration')
    if tag=='L48':
        original=summary['origin']
        need(original['binding']['assignments']==bridge['calls'] and original['binding']['exports']==len(bridge['exports']),'owner_proof')
        need(previous['fixed_asset']==PLUGIN and rec['l48']['native']==rec['l47']['native'],'prior_owner')
        need(original['sv26']['old_sha']==previous['legacy_routes']['legacy_zlib'],'binary_origin')
    else:
        need(previous['fixed_asset']==PROD and previous['archive_sha']==d,'legacy_owner')
    legacy=routes(tag,files,previous)
    dependencies=dict(previous['dependencies'])
    for name,h in client_refs.items():
        need(name not in dependencies or dependencies[name]==h,'overlapping_signatures')
        dependencies[name]=h
    identity=dict(product=pin['source_id'],product_imports=graph[PROD],model=previous['model'],
        modules=len(graph),code=rec['code'],graph=stamp(graph),weights=previous['weights'],fixed_asset=PROD,
        client=client,table=table,edits=edits,bridge=bridge,lexical=lexical,parent=ancestor,legacy_routes=legacy,
        dependencies=dependencies,dep_count=len(dependencies),guide=previous['guide'],envelope=previous['envelope'],
        archive_sha=d,release_input_path=KEYS[tag],parent_dag=previous['dag'],client_admission=ADMISSION)
    identity['dag']=stamp(identity)
    return identity
