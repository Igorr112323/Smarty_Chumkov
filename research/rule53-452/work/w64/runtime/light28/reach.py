"""Only parse imports for 70 historical unit nodes. No tests or product code are executed."""
import ast,json,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import lossless as l
from lossless import b,HOME
REG=HOME.parent/'regression/manifest3.json'
DIG='364883c81d3aeb66cacae7f09ba01086a94857df6c534922d3df6152ceca81bf'
T3=HOME/'technical-27-release/T3-inventory.json'
def imports(raw,modules):
    edges=set();review=[]
    for a in ast.walk(ast.parse(raw)):
        if isinstance(a,ast.Import):
            for alias in a.names:edges.add(alias.name)
        elif isinstance(a,ast.ImportFrom):
            key=('spanver.' if a.level else '')+(a.module or '')
            edges.add(key.rstrip('.'))
            for alias in a.names:edges.add(key.rstrip('.')+'.'+alias.name)
        elif isinstance(a,ast.Call):
            f=a.func
            key=f.id if isinstance(f,ast.Name) else f.attr if isinstance(f,ast.Attribute) else ''
            if key in ('__import__','exec','import_module','exec_module','spec_from_file_location','run_module','run_path'):
                review.append((key,a.lineno))
    return sorted(edges&modules),review
def graph(files,old):
    assert b.shafile(REG)==DIG
    ref=json.loads(b.read(REG))
    assert len(ref['nodes'])==70 and sorted(files)==sorted(ref['allowlist'])
    inputs={k.split('::')[0] for k in ref['nodes']}
    assert all(k.startswith('tests/test_') and k.endswith('.py') and k in ref['inputs'] for k in inputs)
    paths={k[:-3].replace('/','.'):k for k in files if k.endswith('.py')}
    mods=set(paths)
    unit={};prod={};special={}
    for name in sorted(inputs):
        p=b.BASE/'work/repo'/name
        assert b.shafile(p)==ref['inputs'][name]
        unit[name],manual=imports(b.read(p),mods)
        if manual:special[name]=manual
    for name,path in paths.items():
        prod[name],manual=imports(files[path],mods)
        if manual:special[name]=manual
    frozen=set(json.loads(b.read(T3))['unpacked_source_modules'])&mods
    anchor={k for k in mods if k not in frozen}|{'spanver.__main__','spanver.__init__','spanver.plugin64'}
    for values in unit.values():anchor.update(values)
    seed=anchor.copy()
    while True:
        nextseed=seed|{n for k in seed for n in prod[k]}
        if seed==nextseed:break
        seed=nextseed
    extra={paths[k]:old[paths[k]][0] for k in sorted(mods-seed)}
    return dict(regression=DIG,t3=b.shafile(T3),inputs=sorted(inputs),nodes=70,unit=unit,graph=prod,
                manual=special,protected=sorted(seed),optional=extra,possible=sum(extra.values()),all86=True)
if __name__=='__main__':
    stats=l.task_limits()
    l.setup()
    data,files,old=l.source()
    g=graph(files,old)
    b.write(HERE/'graph.json',b.receipt(g))
    print(len(g['inputs']),g['nodes'],g['possible'],g['optional'],g['manual'])
