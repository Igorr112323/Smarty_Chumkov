"""R64.6 static classification of the unchanged R64.2 test list, with no test or application imports."""
import ast,collections,json,re
from identity4 import known,sha,stamp,need
from format3 import HERE,PROD,MODEL,PLUGIN,RUNTIME
def inventory(previous,pins):
    nodes=previous['nodes']
    require=previous['inputs']
    selected=collections.defaultdict(list)
    for n in nodes:
        path,name=n.split('::')
        selected[path].append(name)
    need(len(nodes)==70 and len(selected)==13 and len(require)==19,'test_selection')
    rows=[]
    ids=[str(p['method']) for p in pins.values()]
    bound=[x for p in pins.values() for x in (p['zip'],p['full'],p['plugin'],p['active'],p['graph'])]
    forbidden=ids+bound+['plugin64','model64.json.z','runtime64.z','_xx_factory64','switch33','switch34','switch36','switch38','switch39','_adjust_factory64']+[p['switch'] for p in pins.values()]
    all_hashes={filename:sha(known('regression/pinned/'+filename,h)) for filename,h in require.items()}
    need(all_hashes==require,'scripts')
    for path,functions in selected.items():
        module=ast.parse(known('regression/pinned/'+path,require[path]))
        imports=sorted({x.module for x in ast.walk(module) if isinstance(x,ast.ImportFrom) and x.module and x.module.startswith('spanver')})
        definitions={n.name:n for n in module.body if isinstance(n,ast.FunctionDef)}
        need(all(k in definitions for k in functions),'known_nodes')
        need(not any(k in ast.dump(module) for k in forbidden),'candidate_selector')
        is_cli=path=='tests/test_cli.py'
        product=path=='tests/test_product34.py'
        need(('spanver.product' in imports)==product and not any('plugin64' in x for x in imports),'test_reference')
        if is_cli:
            helper=ast.unparse(definitions['run_cli'])
            need('subprocess.run' in helper and "sys.executable, '-m', 'spanver'" in helper,'cli_helper')
        for name in functions:
            item=definitions[name]
            calls=[n.func.id for n in ast.walk(item) if isinstance(n,ast.Call) and isinstance(n.func,ast.Name)]
            if is_cli:
                need('run_cli' in calls,'cli_dependencies')
                kind='cli_model_error' if name.startswith('test_model_backend_') else 'cli_compact'
            elif product:
                if name=='test_feature_geometry':
                    need('shape' in calls and 'verify' not in calls,'feature_helper')
                    kind='fixed_feature'
                else:
                    need('verify' in calls,'product_dependencies')
                    kind='product_verify'
            else:kind='legacy_and_utilities'
            rows.append(dict(node=path+'::'+name,source=all_hashes[path],ast=sha(ast.dump(item).encode()),
                             assertions=sum(isinstance(n,ast.Assert) for n in ast.walk(item)),
                             dependencies=imports,kind=kind))
    counts=dict(collections.Counter(r['kind'] for r in rows))
    need([r['node'] for r in rows]==nodes and counts==dict(cli_model_error=2,cli_compact=2,product_verify=4,
         legacy_and_utilities=61,fixed_feature=1),'categories')
    need(all(b'unit_data_guard' in known('regression/pinned/'+n,require[n]) for n in
             ('tests/isolation/sitecustomize.py','tests/conftest.py')),'isolation_integration')
    return dict(rows=rows,counts=counts,nodes_sha=stamp(nodes),scripts_sha=stamp(all_hashes),
                node_count=len(nodes),candidate_constants=0,test_imports=0,test_runs=0,
                guard=all_hashes['tests/isolation/unit_data_guard.py'],worker=previous['controls']['worker2.py'])
def package_check(files):
    code={p:files['spanver/'+p+'.py'] for p in ['module','evaluate','detector','ranker','evidence34','cli','api','__init__']}
    for p,raw in code.items():
        if p not in ('api','cli'):
            for item in ast.walk(ast.parse(raw)):
                if isinstance(item,ast.ImportFrom):
                    need(item.module not in ('product','plugin64','spanver.product','spanver.plugin64'),'utility_import')
                if isinstance(item,ast.Constant) and type(item.value) is str:
                    need(not any(k in item.value for k in ('model64.json.z','runtime64.z','plugin64.py')),'utility_resource')
    def imports(module,key,name):
        return any(isinstance(e,ast.ImportFrom) and e.module==key and any(n.name==name for n in e.names)
                   for e in ast.walk(ast.parse(code[module])))
    need(imports('evaluate','module','verify') and imports('module','ranker','select_spans'),'historical_route')
    need(imports('cli','product','verify') and imports('api','product','verify'),'client_route')
    need(b'ranker_weights.json' in code['ranker'] and b'ranker_weights_v26.zlib' in code['ranker'],'ranker_binding')
    return dict(historical={k:sha(v) for k,v in code.items()},legacy_json=sha(files['spanver/ranker_weights.json']),
                legacy_zlib=sha(files['spanver/ranker_weights_v26.zlib']),cli='product.verify',evaluate='module.verify')
