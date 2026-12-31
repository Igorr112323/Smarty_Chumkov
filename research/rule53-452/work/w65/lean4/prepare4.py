"""L4.1. Authenticate, compare import closures and materialize two local source trees, without a ZIP."""
from pathlib import Path
import ast,copy,importlib.util,sys,zlib
sys.path.insert(0,str(Path.cwd()))
import guard4 as g
g.trusted(g.HERE/'stage4.py','9eaa1fe227f277082bccaa386670e2812a8cfa868c7c22252365f9f7287dcb2d')
import stage4 as stage
files,meta=g.current()
snapshot=files.copy(),copy.deepcopy(meta)
out,record=stage.apply(files,meta)
proof=record['lean4']
g.need(stage.apply(files,meta)==(out,record) and (files,meta)==snapshot,'no mutation, deterministic')
g.need(record['route']==meta['route']+'+lean4' and {k for k in record if k not in meta}=={'lean4'},'route')
g.need(all(meta[k]==record[k] for k in meta if k!='route'),'previous metadata')
g.need(set(files)==set(out) and set(proof['changes'])==set(stage.CHANGED),'inventory')
for k in files:
    if k in stage.CHANGED:
        g.need(proof['changes'][k]==dict(before=g.H(files[k]),after=g.H(out[k])),'member '+k)
    else:g.need(files[k] is out[k],'untouched '+k)
def reject():
    results=[]
    def blocked(name,f,m):
        try:stage.apply(f,m)
        except ValueError:results.append(name)
        else:raise ValueError('accepted '+name)
    blocked('order',out,record)
    for k in ('route','lean_program','lean_version','method','runtime_cache','fast'):
        blocked(k,files,dict(meta,**{k:'mismatch'}))
    for key in (*stage.L3,'adapter','literal'):
        m=copy.deepcopy(meta)
        m['lean3'][key]='invalid'
        blocked('parent '+key,files,m)
    for k in sorted(set(stage.CHANGED)|set(stage.FIXED)|set(stage.L3_FIXED)|{stage.RULE,'spanver/share_calibration.json'}):
        f,m=files.copy(),copy.deepcopy(meta)
        f[k]+=b'\n'
        if k in m['lean3']['changes']:m['lean3']['changes'][k]['after']=g.H(f[k])
        blocked('source '+k,f,m)
    return results
def extras():
    header="""from functools import lru_cache
NAME = 'rule53-control-1'
PARAM = (0,)
@lru_cache(maxsize=1)
def _context():
    return ()
def transform(spans,answer,document,*,after=None):
"""
    suffix="""    from .evidence34 import _FAST_PARAMS
    from . import example as post
    result=post.restore(spans,answer,document,PARAM,fast=(_FAST_PARAMS,_context))
    return result if after is None else after(result,answer,document)
"""
    reports={}
    for tag,start in [('context',''),('semantic','    reply=_direct(spans,answer,document)\n    if reply is not None:return reply\n')]:
        raw=(header+start+suffix).encode()
        ast.parse(raw)
        f,m=files.copy(),copy.deepcopy(meta)
        f[stage.RULE]=raw
        m['lean']['adapter']=m['lean3']['adapter']=g.H(raw)
        m['method']='rule53-control-1'
        checked,info=stage.apply(f,m)
        g.need(checked[stage.RULE] is raw and info['lean4']['adapter']==g.H(raw) and
               info['lean4']['changes']==proof['changes'],'adapter')
        reports[tag]=g.H(raw)
    return reports

def links(src):
    """Inspect the reachable package units without loading any module. CP310 ABI, no archive."""
    import dis,types,importlib.util
    need=g.need
    names={}
    for k in src:
        if not (k.startswith('spanver/') and k.endswith('.py')):continue
        name=k[:-3].replace('/','.').removesuffix('.__init__')
        need(name not in names,'unit')
        names[name]=k
    def nested(program):
        yield program
        for t in program.co_consts:
            if isinstance(t,types.CodeType):yield from nested(t)
    todo={'spanver.cli'}
    graph={}
    while todo:
        name=todo.pop()
        k=names[name]
        owner=name if k.endswith('/__init__.py') else name.rpartition('.')[0]
        deps=set()
        def collect(path):
            while path:
                if path in names:deps.add(path)
                path=path.rpartition('.')[0]
        collect(owner)
        for code in nested(compile(src[k],k,'exec',dont_inherit=True,optimize=0)):
            ops=[op for op in dis.get_instructions(code) if op.opname!='EXTENDED_ARG']
            for j,op in enumerate(ops):
                if op.opname!='IMPORT_NAME':continue
                need(j>=2 and ops[j-1].opname==ops[j-2].opname=='LOAD_CONST','IMPORT_NAME')
                level,items=ops[j-2].argval,ops[j-1].argval
                dest=importlib.util.resolve_name('.'*level+op.argval,owner) if level else op.argval
                if dest!='spanver' and not dest.startswith('spanver.'):continue
                need(dest in names,'import source '+dest)
                collect(dest)
                for child in items or ():
                    if child!='*':collect(dest+'.'+child)
        deps.discard(name)
        graph[name]=sorted(deps)
        todo.update(deps-set(graph))
    return graph

def graph():
    g.need(sys.version_info[:2]==(3,10),'CP310 graph')
    a,b=links(files),links(out)
    g.need(set(a)==set(b) and len(b)==75,'unchanged CLI graph')
    required={'spanver','spanver.api','spanver.cli','spanver.product','spanver.module','spanver.web','spanver.rule53',
        'spanver.feat65','spanver.evidence34','spanver.answer_risk','spanver.share_calibration',
        'spanver.model_features','spanver.model_score','spanver.ranker','spanver.update'}
    g.need(required<=set(b),'native minimum')
    g.need(g.canonical(a)=='9d5523de26120bc817b98645bbf24c75d60cedf92df6a9db8d551b5b552dfb18','original V2 graph')
    return dict(before=g.canonical(a),after=g.canonical(b),names=g.canonical(sorted(b)),count=len(b),
        changed={k:dict(before=a[k],after=b[k]) for k in sorted(b) if a[k]!=b[k]})
def load_order():
    seen={}
    def visit(name,stack):
        g.need(name not in stack,'eager cycle '+name)
        if name in seen:return
        path=name.replace('.','/')+'.py'
        if path not in out:path=path[:-3]+'/__init__.py'
        g.need(path in out,'eager source')
        owner=name if path.endswith('/__init__.py') else name.rpartition('.')[0]
        deps=[]
        for x in ast.parse(out[path]).body:
            if isinstance(x,ast.ImportFrom):
                target=importlib.util.resolve_name('.'*x.level+(x.module or ''),owner)
                if target.startswith('spanver.'):deps.append(target)
                if target=='spanver':deps.extend('spanver.'+k.name for k in x.names)
            if isinstance(x,ast.Import):
                deps.extend(k.name for k in x.names if k.name.startswith('spanver.'))
        for child in deps:visit(child,stack+[name])
        seen[name]=deps
    for item in ('product','evidence34','feat65','answer_risk','share_calibration','rule53','compact_claims','module'):
        visit('spanver.'+item,[])
    return seen
def listing(src):return ''.join(g.H(v)+'  '+k+'\n' for k,v in sorted(src.items())).encode()
def estimate():
    l2,_=g.verified()
    keys=sorted({k for k in files if files[k]!=out[k] or files[k]!=l2[k]})
    main=[]
    for version in (l2,files,out):main.append([version[k] for k in keys]+[listing(version)])
    def total(src,level):
        n=0
        for raw in src:
            comp=zlib.compressobj(level,zlib.DEFLATED,-15)
            n+=len(comp.compress(raw)+comp.flush())
        return n
    estimate={}
    for level in (6,9):
        pre,base,new=[total(s,level) for s in main]
        estimate[str(level)]=dict(L3_to_L4=new-base,L2_to_L4=new-pre)
        g.need(new-base<4096,'compressed change')
    return dict(growth=estimate,zlib=zlib.ZLIB_RUNTIME_VERSION,
        plain=sum(len(out[k])-len(files[k]) for k in files),members=len(files)+1)
def materialize(dirname,src):
    root=g.TMP/dirname
    g.need(dirname in ('v2','a') and root.resolve()==root and root.parent==g.TMP and not root.exists(),'new tree')
    root.mkdir()
    for k,v in sorted(src.items()):
        path=root/k
        g.need(path.resolve()==path and (path.is_relative_to(root/'spanver') or k=='README.txt'),'safe path')
        path.parent.mkdir(exist_ok=True,parents=True)
        with path.open('xb') as f:f.write(v)
        g.trusted(path,g.H(v))
    return g.canonical({k:g.H(b) for k,b in src.items()})
def prepare():
    item=dict(stage=proof,source=g.PIN[g.SRC+'/members.json'],static_adapters=extras(),reject=reject(),
           graph=graph(),loader=load_order(),size=estimate(),before=meta['route'],after=record['route'],
           archive=False,execution=False,timing=False)
    for key in ('v2','a','receipt.json'):
        g.need(not (g.TMP/key).exists(),'fresh destination')
    item['members']={'v2':materialize('v2',files),'a':materialize('a',out)}
    raw=g.js(item)+b'\n'
    with (g.TMP/'receipt.json').open('xb') as f:f.write(raw)
    g.trusted(g.TMP/'receipt.json',g.H(raw))
    return dict(sha256=g.H(raw),receipt=item)
if __name__=='__main__':print(g.js(prepare()).decode())
