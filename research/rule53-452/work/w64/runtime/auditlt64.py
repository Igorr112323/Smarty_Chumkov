"""Reachability and integrity audit for the optional training package only."""
from pathlib import Path
import ast,sys,re
HOME=Path(__file__).resolve().parent
sys.path.insert(0,str(HOME))
from bundle64 import sha,shafile,SOURCE,json_bytes
LT=tuple('spanver/lt/'+s+'.py' for s in ('__init__','base','compat','evaluator','trainer','transformer'))
def audit(files,root=SOURCE):
    if sorted(k for k in files if k.startswith('spanver/lt/'))!=sorted(LT):
        raise ValueError('Unexpected optional package contents')
    removed={n:sha(files[n]) for n in LT}
    if any(shafile(root/n)!=h for n,h in removed.items()):raise ValueError('Historical source is unavailable')
    edges={}
    review=[]
    for n,raw in sorted(files.items()):
        if not n.endswith('.py') or n in removed:continue
        names=set()
        for node in ast.walk(ast.parse(raw)):
            if isinstance(node,ast.Import):
                names.update(a.name for a in node.names)
            elif isinstance(node,ast.ImportFrom):
                module=('spanver.' if node.level else '')+(node.module or '')
                names.add(module)
                names.update((module.rstrip('.')+'.'+a.name).strip('.') for a in node.names)
            elif isinstance(node,ast.Call):
                f=node.func
                name=f.id if isinstance(f,ast.Name) else f.attr if isinstance(f,ast.Attribute) else ''
                if name in ('__import__','import_module','spec_from_file_location','exec_module'):
                    raise ValueError(('Dynamic module lookup',n,node.lineno))
                if name in ('exec','run_module','run_path'):
                    review.append([n,node.lineno,name])
                    if n not in ('spanver/exact_forests.py','spanver/update.py'):
                        raise ValueError(('Unreviewed execution path',n,node.lineno))
                    if not shafile(root/n)==sha(raw):raise ValueError('Changed legacy source')
            elif isinstance(node,ast.Constant) and type(node.value) is str:
                if re.search(r'(?:spanver[./\\]lt\b|[./\\]lt[./\\])',node.value):
                    raise ValueError(('Explicit optional-package path',n,node.lineno))
        for key in names:
            if re.match(r'^(?:spanver\.)?lt(?:\.|$)',key):
                raise ValueError(('Active dependency',n,key))
        edges[n]=sorted(names)
    for anchor in ('__main__','api','cli','product','model_features','model_score','web','module','plugin64','ranker','evaluate'):
        if 'spanver/'+anchor+'.py' not in edges:raise ValueError('Missing required module '+anchor)
    return dict(removed=removed,graph=edges,graph_sha=sha(json_bytes(edges)),isolated=True,review=review)
