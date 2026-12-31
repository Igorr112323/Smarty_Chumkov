"""Share the verified short path primitives with the original Q decoder.
Build-time only. Emits a normal Python module. See plan.md and audit51.py.
"""
import ast
import hashlib
from collections import OrderedDict

PIN = 'df8664e0a535644f78a84ef103f3b9bc32e7fbe43d77676cd0d84d50a1159f10'
EXTRA = {
    'ground':'_CLEAN _NEG _REF _SCOPE _averaged _cues _doc _fixed _static decide forest linear matrix predict prepare risks',
    'monotone':'decide design local logistic predict project',
    'density':'KEYS adjustments data decide measures',
    'lean':'data',
    'russian':'',
    'facts':'Index inspect refine',
    'resolve':'decide features statements test_one',
    'residual':'BRANCH branches correct decide infer representation',
    'scope':'_ABBR _MONTHS decide features harmonize inputs mix statements',
    'reach':'blend decide inputs rates',
}
Q = dict(density='adjustments measures', lean='data', facts='refine',
         scope='statements', reach=EXTRA['reach'])
HEAD = '''"""Q-18651 inference. Primitives shared with the local verified engine."""
from types import SimpleNamespace as _Namespace
from .product import _entry64
_common51 = _entry64()
_seg_request = _common51._seg_request
_shape_cache = _common51._shape_cache
_mask = _common51._mask
'''
BIND = '''
def _bind(index, pattern, flags=0):
    import re
    return re.compile(pattern, flags)
'''

def assigned(n):
    if isinstance(n, (ast.FunctionDef,ast.ClassDef)):
        return {n.name}
    if isinstance(n, ast.Assign):
        return {m.id for m in ast.walk(n.targets[0]) if isinstance(m,ast.Name)}
    if isinstance(n,(ast.Import,ast.ImportFrom)):
        return {a.asname or a.name for a in n.names}
    if not isinstance(n,(ast.Expr,ast.Return)):
        raise ValueError(type(n))
    return set()

def necessary(fn, common, required):
    remaining = [(node,assigned(node)) for node in fn.body]
    needed = set(required)
    included = set()
    while True:
        prev = set(needed)
        for stmt,ids in reversed(remaining):
            if (ids-common) & needed and stmt not in included:
                included.add(stmt)
                needed.update(n.id for n in ast.walk(stmt)
                              if isinstance(n,ast.Name) and isinstance(n.ctx,ast.Load))
        if needed == prev:
            break
    return [node for node,_ in remaining if node in included], needed & common

def make(entry, mode):
    if type(entry) is not bytes or hashlib.sha256(entry).hexdigest()!=PIN:
        raise ValueError('The input must be L47 entry63.py')
    if mode not in ('full','route'):
        raise ValueError(mode)
    text = entry.decode('utf-8')
    src = text.splitlines()
    lib = OrderedDict((a.name[10:],a) for a in ast.parse(text).body
                      if isinstance(a,ast.FunctionDef) and a.name.startswith('_assemble_'))
    if list(lib)!=list(EXTRA):
        raise ValueError('Factory order')
    chunks = [HEAD]
    if mode=='full':
        chunks.append(BIND)
    data = {}
    for name,fn in lib.items():
        n = '_lib_'+name
        exported = [q.arg for q in fn.body[-1].value.keywords]
        common = set(exported)-set(EXTRA[name].split())
        required = set((EXTRA if mode=='full' else Q).get(name,'').split())
        extras = [key for key in exported if key in required]
        parts,imports = necessary(fn,common,required)
        if set(extras)!=required or not required<=set().union(*(assigned(a) for a in parts)):
            raise ValueError(name)
        data[name] = dict(shared=sorted(common),bound=sorted(imports),retained=extras,
                          missing=sorted(set(exported)-common-required),
                          sections=[(g.lineno,g.end_lineno) for g in parts])
        chunks.extend(['','def '+fn.name+'():'])
        if not extras:
            chunks.append('    return _common51.'+n)
        else:
            chunks.append('    _c51 = _common51.'+n)
            chunks.extend('    '+key+' = _c51.'+key for key in sorted(imports))
            for node in parts:
                lo = min([node.lineno]+[d.lineno for d in getattr(node,'decorator_list',[])])
                chunks.extend(src[lo-1:node.end_lineno])
            chunks.append('    return _Namespace(**vars(_c51), '+', '.join(
                v+'='+v for v in extras)+')')
        chunks.append(n+' = '+fn.name+'()')
    tail = text[text.index('"""Local inference.'):text.index('from contextvars import ContextVar')]
    if mode=='route':
        tail = tail[:tail.index("    if op == 'A':")]+'''    if op in ('A','B'):
        raise ValueError('Q decoder only')
    lean = _lib_lean
    for b, w in lean.prepare(a, d):
        yield (b, w, None)

'''+tail[tail.index('def _render'):]
    chunks.extend(['',tail.rstrip(),''])
    artifact = '\n'.join(chunks).encode('utf-8')
    compile(artifact,'entry63.py','exec',dont_inherit=True)
    return artifact,data

def transform(entry: bytes, mode: str) -> bytes:
    return make(entry,mode)[0]
