"""Resolve ordinary relative imports while retaining source-package semantics."""
from pathlib import Path
import ast,sys
HOME=Path(__file__).resolve().parent
sys.path.insert(0,str(HOME))
import link64
from link64 import Unsupported,FORBIDDEN,re

class Package(link64.ast.NodeTransformer):
    """Static assembly always generates spanver.product, where __package__ is nonempty."""
    def visit_If(self,node):
        if isinstance(node.test,ast.Name) and node.test.id=='__package__':
            if not node.body or not all(isinstance(n,ast.ImportFrom) and n.level==1 for n in node.body):
                raise Unsupported('Package branch must import declared relative modules')
            if not all(isinstance(n,(ast.Import,ast.ImportFrom)) for n in node.orelse):
                raise Unsupported('Alternative package branch is not import-only')
            return node.body
        return self.generic_visit(node)

class Links(link64.Links):
    def visit_ImportFrom(self,node):
        if node.level==1 and node.module=='entry63':
            if any(x.name=='*' for x in node.names):raise Unsupported('Wildcard import')
            return node
        if node.level==1 and node.module is None and any(x.name=='entry63' for x in node.names):
            out=[]
            for alias in node.names:
                single=ast.ImportFrom(module=None,names=[alias],level=1)
                if alias.name=='entry63':out.append(single)
                else:out.extend(super().visit_ImportFrom(single))
            return out
        return super().visit_ImportFrom(node)

def parse_module(src,known):
    module=Package().visit(ast.parse(src))
    for node in ast.walk(module):
        if isinstance(node,(ast.Global,ast.Nonlocal,ast.AsyncFunctionDef,ast.AsyncWith,ast.AsyncFor)):
            raise Unsupported('Dynamic or async module state')
        if isinstance(node,ast.Name) and node.id in FORBIDDEN:
            raise Unsupported('Dynamic module lookup '+node.id)
        if isinstance(node,ast.Attribute) and node.attr in ('__dict__','__globals__','__code__'):
            raise Unsupported('Introspective operation')
        if isinstance(node,ast.Name) and node.id.startswith('_rt64_'):
            raise Unsupported('Reserved static prefix')
        if isinstance(node,(ast.FunctionDef,ast.ClassDef)) and node.name.startswith('_rt64_'):
            raise Unsupported('Reserved static prefix')
    links=Links(known)
    rewritten=links.visit(module)
    ast.fix_missing_locations(rewritten)
    return rewritten,links.deps,links.annotations

def records(sources):
    modules={}
    for path,content in sorted(sources.items()):
        match=re.fullmatch(r'spanver/([A-Za-z_][A-Za-z0-9_]*)\.py',path)
        if not match:raise Unsupported('Modules must be flat Python files')
        modules[match.group(1)]=content
    if 'plugin64' not in modules:raise Unsupported('Missing plugin64')
    history={}
    visiting=set()
    def add(key):
        if key in history:return
        if key in visiting:raise Unsupported('Cyclic module dependency: '+key)
        visiting.add(key)
        tree,deps,annotations=parse_module(modules[key],modules)
        for dep in deps:add(dep)
        history[key]=(tree,deps,annotations)
        visiting.remove(key)
    add('plugin64')
    if set(history)!=set(modules):raise Unsupported('Unused input modules: '+repr(sorted(set(modules)-set(history))))
    if len({d[2] for d in history.values()})>1:raise Unsupported('Mixed future annotation modes')
    return history


def e2_dependency(sources):
    """Record an explicit dependency even if a plugin calls it only on exceptional inputs."""
    for code in sources.values():
        for n in ast.walk(Package().visit(ast.parse(code))):
            if (isinstance(n,ast.ImportFrom) and n.level==1 and
                (n.module=='entry63' or (n.module is None and any(x.name=='entry63' for x in n.names)))):
                return True
    return False
