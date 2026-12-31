"""R64.4. Pure archive provenance checks. No evaluation of product, builder, weights, or data-loading functions."""
import ast,hashlib,json,re,stat,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
C64='a443b7a6a3fd9ac9c122078e3f654b198c4b911380c16e5ceca35ed1009dfd21'
XM='929dde72905a87abc09f65ae11f95ed29c589a5ff237f69c124da7ed077fdae7'
XP='b185bab05c360e58eade48b18f7d3bc69fa3684b433254842f38be7ba00f47b4'
LITERALS=('NAME','MODEL_SHA','NUMERIC_SHA')
CHANNELS=['attention_entropy_normalized','document_attention_mass','context_cosine','surprisal_nats','posterior_document_mass']
MODEL='spanver/model64.json.z'
PRODUCT='spanver/product.py'
PLUGIN='spanver/plugin64.py'
def need(cond,why):
    if not cond:raise ValueError(why)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def js(obj,*,sort=True):
    return (json.dumps(obj,ensure_ascii=False,allow_nan=False,sort_keys=sort,separators=(',',':'))+'\n').encode('utf-8')
def stamp(obj):return sha(js(obj))
def known(rel,expected=None):
    need(type(rel) is str and re.fullmatch(r'[A-Za-z0-9_./-]+',rel) and all(p not in ('','.','..') for p in rel.split('/')),'dependency_name')
    need(not re.search(r'(?i)(?:splits\.json|\.jsonl|(?:^|[/_.-])(?:val|held|protected|test301|extra|M7|M8|dataset)(?:\d|[/_.-]|$))',rel),'dependency_reserved')
    path=ROOT/rel
    need(path.resolve()==path and path.is_file() and path.stat().st_nlink==1 and path.stat().st_size<32_000_000,'dependency_path')
    p=ROOT
    for part in rel.split('/'):
        p=p/part
        need(not (p.lstat().st_file_attributes&stat.FILE_ATTRIBUTE_REPARSE_POINT),'dependency_link')
    data=path.read_bytes()
    need(expected is None or sha(data)==expected,'dependency_hash_'+rel)
    return data
def module_info(raw):
    names=set()
    review=[]
    for expr in ast.walk(ast.parse(raw)):
        if isinstance(expr,ast.Import):
            names.update(a.name for a in expr.names)
        elif isinstance(expr,ast.ImportFrom):
            prefix=('spanver.' if expr.level else '')+(expr.module or '')
            names.add(prefix)
            names.update((prefix.rstrip('.')+'.'+a.name).strip('.') for a in expr.names)
        elif isinstance(expr,ast.Call):
            fun=expr.func
            attr=fun.id if isinstance(fun,ast.Name) else fun.attr if isinstance(fun,ast.Attribute) else ''
            need(attr not in {'__import__','import_module','spec_from_file_location','exec_module'},'dynamic_import')
            if attr in {'exec','run_module','run_path'}:review.append([expr.lineno,attr])
        elif isinstance(expr,ast.Constant) and type(expr.value) is str:
            need(not re.search(r'(?:spanver[./\\]lt\b|[./\\]lt[./\\])',expr.value),'package_reference')
    need(not any(re.match(r'^(?:spanver\.)?lt(?:\.|$)',s) for s in names),'package_import')
    return sorted(names),review
def source_id(raw,name,packed,plain):
    # Rebuild only a literal, never a whole line or AST. No hidden code, changed whitespace or comments are ignored.
    fields=dict(NAME=name,MODEL_SHA=packed,NUMERIC_SHA=plain)
    need(type(name) is str and name.isprintable() and name and name.strip()==name,'name_text')
    need(all(re.fullmatch('[a-f0-9]{64}',v) for v in (packed,plain)),'hash_format')
    lines=raw.splitlines(keepends=True)
    for key,val in fields.items():
        prefix=key.encode()+b' = '
        found=[i for i,row in enumerate(lines) if row.startswith(prefix)]
        need(len(found)==1,'literal_shape')
        i=found[0]
        need(lines[i]==prefix+repr(val).encode('utf8')+b'\n','literal_shape')
        lines[i]=prefix+b"'<registered-literal>'\n"
    return sha(b''.join(lines))
def model_id(raw,name):
    model=json.loads(raw)
    need(type(model) is dict and list(model)==['name','model','theta','long','schema'],'model_schema')
    need(model['name']==name,'model_name_binding')
    need(js(model,sort=False)==raw,'model_serialization')
    model['name']='<registered-name>'
    return sha(js(model,sort=False))
def projection(pin,record,model,inputs):
    # Only predeclared, full numerical model files. Verify each wire-format projection by direct field selection.
    def load(rel,expected):
        b=known(rel,expected)
        inputs[rel]=sha(b)
        obj=json.loads(b)
        need(stamp(obj)==expected and js(obj)==b,'weight_serialization')
        return obj
    root=pin['path']
    full=load(root+'/models/'+pin['name'][5:]+'.json',pin['full'])
    original=load('xm/models/XM-3127.json',XM)
    kind=pin['form']
    need(kind in ('base','joint','locator'),'method_schema')
    need(record['recipe']==full['recipe']==pin['recipe'] and record['full']==pin['full'],'projection_recipe')
    if kind=='base':
        current=full
        need(js(current)==js(original),'baseline_projection')
    else:
        xp=load('xp/models/XP-2982.json',XP)
        need(record['common_xp']==XP,'projection_parent')
        previous=dict(full,recipe=xp['recipe'])
        pair=previous.pop(kind)
        need(js(previous)==js(xp),'projection_common_xp')
        previous.pop('forest')
        previous['recipe']=original['recipe']
        need(js(previous)==js(original),'projection_common_xm')
        current=dict(full,forest={'W':full['forest']['W']})
        need(len(pair)==2 and len(full['forest']['W'][1])==72,'projection_layout')
        if kind=='joint':current[kind]=[None,pair[1]]
        else:
            rank,heads=pair[1]
            current[kind]=[None,[rank,[None,heads[1]]]]
    need(stamp(current)==record['active']==pin['active'] and js(current)==js(model['model']),'projection_active')
    need(js(current['theta'])==js(model['theta']),'theta_binding')
    return dict(full=pin['full'],active=pin['active'],projection=stamp(record),recipe=pin['recipe'])
def entrypoints(src,model,values):
    tree=ast.parse(src)
    functions={n.name:n for n in tree.body if isinstance(n,ast.FunctionDef)}
    for key in ('verify','iter_tokens'):
        need(key in functions and [a.arg for a in functions[key].args.args]==['answer','document'],'client_entry')
    verify=functions['verify']
    options=dict(zip((s.arg for s in verify.args.kwonlyargs),verify.args.kw_defaults,strict=True))
    need(ast.literal_eval(options['backend'])=='compact','client_backend')
    need(model['long']['name']=='Q-18651' and values[3]==CHANNELS,'client_channels')
    need(src.count(b'NAMES = _L64[3]\n')==1 and src.count(b"path='plugin64'")==1 and src.count(b"detector=cfg['name']")==1,'client_short')
    need(src.count(b"method=cfg['name']")==2 and src.count(b"path='E2-' + stats['path']")==1 and src.count(b"detector=LONG['name']")==1,'client_long')
    return {'backend':'compact','short':'plugin64','long':'E2-','detector_long':'Q-18651','channels':len(CHANNELS),'functions':['verify','iter_tokens']}
def provenance(tag,pin,files,d,receipt,previous,numeric,values):
    stamp_info=receipt[pin['stamp']]
    need(stamp_info['mode']==tag and stamp_info['placement']==pin['placement'],'method_registration')
    need(receipt['name']==pin['name'] and receipt['version']=='0.4.1' and receipt['demo'] is True and receipt['identical_rebuild'] is True,'technical_receipt')
    need(receipt['manifest']==d['SHA256SUMS.txt'] and receipt['web']==d['spanver/web.py'] and receipt['plugin']=={PLUGIN:d[PLUGIN]},'receipt_signature')
    need(receipt['expanded']==sum(map(len,files.values())) and receipt['calibration']==d['spanver/share_calibration.json'],'receipt_lengths')
    old=previous['technical'][pin['parent']]
    need(old['zip']==stamp_info['template'] and old['receipt']==stamp_info['template_receipt'] and old['runtime']==pin['runtime'],'template_link')
    need(stamp_info['template_projection']==(XM if pin['form']=='base' else XP),'template_model')
    ref=previous['reference'][pin['parent']]
    need(all(d[k]==v for k,v in ref.items() if k!=PLUGIN),'template_files')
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
    deps={}
    def dependency(path,expected=None):
        raw=known(path,expected)
        deps[path]=sha(raw)
        return raw
    middle='runtime/'+pin['folder'].split('/')[0]+'/'
    folder=pin['path']+('/transport/spanver/' if pin['form']=='base' else '/core/spanver/')
    for k,h in stamp_info['scripts'].items():dependency(folder+k,h)
    dependency(pin['path']+'/'+pin['module'],stamp_info['scripts'][pin['module']])
    for k,h in receipt['sources'].items():dependency('runtime/'+k,h)
    need(set(stamp_info['implementation'])=={'adapter.py','build.py'},'builder_inputs')
    for k,h in stamp_info['implementation'].items():dependency(middle+k,h)
    dependency(middle+'plan.md',stamp_info['plan'])
    if 'extra' in pin:
        dependency(middle+pin['extra'],stamp_info['location_program'])
        dependency(middle+'plan-c.md',stamp_info['location_plan'])
    edits=dependency('edits/adjust.py',stamp_info['edits'])
    dependency('edits/edcheck.py',stamp_info['tests'])
    dependency('runtime/light28/encode.cjs',stamp_info['deflate']['engine'])
    for n in ('flow64.py','data64.py','xm/fit_xm.py','xm/xm_loss.py','xm/plan.md','xm/xm64.py',
              'runtime/auditlt64.py','runtime/codec64.py','runtime/p3adapter64.py','runtime/xmadapter64.py',
              'runtime/light28/pack.py','runtime/light28/packm.py','runtime/light28/lossless.py','runtime/light29/adapter.py'):
        dependency(n)
    if pin['form']!='base':
        for n in ('xp/plan.md','xp/fitxp.py','xp/xp64.py',pin['path']+'/plan.md',pin['path']+'/fit'+pin['path']+'.py'):
            dependency(n)
    if pin['form']=='locator':dependency(pin['path']+'/lossxx.py')
    inputs={'spanver/'+k:h for k,h in stamp_info['scripts'].items() if k.endswith('64.py')}
    inputs['spanver/adjust.py']=sha(edits)
    parent_module='xm64' if pin['form']=='base' else 'xp64'
    inputs[PLUGIN]=sha(('from .'+parent_module+' import infer64\n').encode())
    need(inputs==receipt['assembly_inputs'],'linked_source')
    holder=PLUGIN if pin['placement'].startswith('plugin') else PRODUCT
    factory=[x for x in ast.walk(ast.parse(files[holder])) if isinstance(x,ast.FunctionDef) and x.name=='_adjust_factory64']
    need(len(factory)==1 and ast.dump(ast.Module(body=factory[0].body[:-1],type_ignores=[]))==ast.dump(ast.parse(edits)),'edit_implementation')
    need(files[PRODUCT].count(b'_adjust_factory64()(d, a, intervals, events)')==1,'edit_binding')
    name=pin['name']
    model=json.loads(numeric)
    need(receipt['content_sha']==receipt['model_json']==sha(numeric),'content_hash')
    need(stamp(model['model'])==receipt['plugin_model']==pin['active'],'active_hash')
    need(model['long']==receipt['long'] and stamp(model['theta'])==receipt['theta'],'recipe_hash')
    weights=projection(pin,receipt['reduction'],model,deps)
    pr=source_id(files[PRODUCT],name,d[MODEL],sha(numeric))
    mr=model_id(numeric,name)
    signature=stamp(dict(product=pr,model=mr,assets={n:d[n] for n in (PLUGIN,'spanver/runtime64.z')},
                         graph=stamp(graph),deps=deps,weights=weights,imports=graph[PRODUCT]))
    return dict(dependencies=deps,graph=stamp(graph),modules=len(src),code=stamp(src),product=pr,model=mr,
                product_imports=graph[PRODUCT],assembly=stamp(inputs),dag=signature,weights=weights,
                dep_count=len(deps),fixed_asset=holder,client=entrypoints(files[PRODUCT],model,values))
def binding(base,source,numeric,packed_sha,name):
    imports,review=module_info(source)
    need(imports==base['product_imports'] and not review,'product_graph')
    need(source_id(source,name,packed_sha,sha(numeric))==base['product'],'product_source')
    need(model_id(numeric,name)==base['model'],'model_projection')
def client_registration():
    manifest=json.loads(known('clientsnext/manifest.json',C64))
    need(len(manifest['scripts'])==21,'client_inventory')
    for rel,h in manifest['scripts'].items():known('clientsnext/'+rel,h)
    need(manifest['scripts']['page_assertions.py']==sha(known('regression/page_assertions.py')),'page_assertion_identity')
    return dict(manifest=C64,scripts=stamp(manifest['scripts']),count=len(manifest['scripts']))
def client_check(path,approved,ref,pin,web,page):
    need(client_registration()==approved,'client_control')
    sys.path.insert(0,str(ROOT/'clientsnext'))
    try:
        import static64 as c
        need(c.HERE==ROOT/'clientsnext','client_origin')
        c.assert_pins()
        x=c.specimens_zip(path)
    finally:
        sys.path.pop(0)
    need(x['count']==86 and x['files']==ref and x['model']==pin['name'] and x['version']=='0.4.1','client_package')
    need(x['ui']['static_same'] and x['ui']['web']==web and x['ui']['page']==page and x['ui']['css_technical']==3,'client_web')
    return dict(count=x['count'],version=x['version'],name=x['model'],ui=x['ui'],script_sha=stamp(x['client_sha']),
                control=approved['manifest'],mode='static specimens_zip only')
