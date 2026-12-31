"""L47 to S51. Structural proof before running inference. No corpus input."""
import ast,copy,os,sys,hashlib,json,re,zlib,zipfile,inspect,types
from pathlib import Path

H=Path(__file__).resolve().parent
W=H.parents[1]
A=W/'runtime/light47/retry/L47/plugin/XGP-196/L47/standard/app'
Z=A.parent/'spanver-0.4.1.zip'
D=A/'spanver'
assert H==Path(os.environ['WORK64'])/'runtime/share51' and H.drive=='F:' and H.resolve()==H
assert sys.flags.no_site and sys.flags.isolated and sys.dont_write_bytecode and __debug__
sys.path[:0]=[str(H),str(A)]
import share51

def sha(b):return hashlib.sha256(b).hexdigest()
def sh(p):return sha(p.read_bytes())
def tree(node):return ast.dump(node,include_attributes=False)
def defs(n):return {q.name:q for q in n.body if isinstance(q,(ast.FunctionDef,ast.ClassDef))}
def keys(fn):return [q.arg for q in fn.body[-1].value.keywords]
def doc(s):return ast.parse(s.read_bytes())

def check():
    files={
      'plan.md':'d39aff6650116ad3ac4a4e4471746475e6c829adae191da6b65ba1cfa1f3ecb3',
      'registration.json':'62a63f5f09ac32a82f56da87d2378b8c191abe4afd28835018df7bfeeae370d7',
      'share51.py':'bd0681acb176d167ae2dafd06ac3c804004d1e8ec3402b52c5ad0dcee577dae0'}
    assert {k:sh(H/k) for k in files}==files
    assert sh(Z)=='da6ca4edafdcfb65a63e3aa4e7e582a2000851978a3dd2565b2eb0bceff8fd1e'
    with zipfile.ZipFile(Z) as zip:
        assert len(zip.namelist())==len(set(zip.namelist()))==86
        for name in zip.namelist():assert (A/name).read_bytes()==zip.read(name)
    assert sh(D/'product.py')=='d544cfe2495e30fcdf5f37f96306511f890f971879d8954cda072e8f194073aa'
    assert sh(D/'runtime64.z')=='3b91cce93d020c5c55510dede62d5f9f12448db7563493bb1ad6b9bd78b180c2'
    assert sh(D/'entry63.py')==share51.PIN
    return files

def load(src):
    import spanver
    obj=types.ModuleType('spanver.entry63')
    obj.__file__=str(D/'entry63.py')
    obj.__package__='spanver'
    sys.modules[obj.__name__]=obj
    spanver.entry63=obj
    # Test harness only. Artifacts use regular Python imports.
    exec(compile(src,obj.__file__,'exec',dont_inherit=True),obj.__dict__)
    return obj

def same(x,y):
    if type(x)!=type(y):return False
    if isinstance(x,dict):return list(x)==list(y) and all(same(x[k],y[k]) for k in x)
    if isinstance(x,(list,tuple)):return len(x)==len(y) and all(same(a,b) for a,b in zip(x,y))
    if isinstance(x,re.Pattern):return x.flags==y.flags and x.pattern==y.pattern
    if isinstance(x,float):return x.hex()==y.hex()
    return x==y

class Normalize(ast.NodeTransformer):
    def __init__(self,p):self.p=p
    def visit_Subscript(self,node):
        if isinstance(node.value,ast.Name) and node.value.id=='_L64':
            return ast.parse(repr(self.p._L64[node.slice.value]),mode='eval').body
        return self.generic_visit(node)
    def visit_Call(self,node):
        if isinstance(node.func,ast.Name) and node.func.id=='_D64':
            return ast.parse(repr(self.p._D64(node.args[0].value)),mode='eval').body
        return self.generic_visit(node)
    def visit_Expr(self,node):
        if isinstance(node.value,ast.Constant) and isinstance(node.value.value,str):
            node.value.value=' '.join(node.value.value.split())
        return self.generic_visit(node)

def inspect_source():
    inputs=check()
    from spanver import product as p
    assert Path(p.__file__).resolve()==D/'product.py'
    e=doc(D/'entry63.py')
    prod=defs(doc(D/'product.py'))
    common=defs(prod['_entry64'])
    base=defs(e)
    src=(D/'entry63.py').read_bytes()
    old=load(src)
    norm=lambda g:tree(Normalize(p).visit(copy.deepcopy(g)))
    matching={};differences={};unused=[]
    for name,label in share51.EXTRA.items():
        factory='_assemble_'+name
        fn=base[factory]
        f2=common[factory]
        extras=set(label.split())
        assert set(keys(fn))-extras==set(keys(f2)) and not extras & set(keys(f2))
        matching[name]=[]
        for nm,x in defs(fn).items():
            if nm in extras:continue
            y=defs(f2).get(nm,prod.get(nm))
            if y is None:
                assert nm=='_words_to_tables'
                unused.append(nm)
            elif norm(x)==norm(y):
                matching[name].append(nm)
            else:
                differences[name+'.'+nm]=(x.lineno,y.lineno,sha(norm(x).encode()),sha(norm(y).encode()))
    assert sorted(differences)==['russian.russian_stem','scope.unit'] and unused==['_words_to_tables']
    assert norm(base['_mask'])==norm(common['_mask'])
    audit={}
    for mode,pin in [('full','0d7592e8587bf032b47f17b1ce4da6df03067d9269f3daa6ba0c8214482d0bca'),
                     ('route','c2b2ce825f7b6ede45d985b590afea7701fc7600e05ca14dd356ed516cdd3609')]:
        new,parts=share51.make(src,mode)
        assert sha(new)==pin and share51.transform(src,mode)==new
        m=load(new)
        assert m._common51 is p._entry64()
        assert old.NAMES==m.NAMES and len(m.NAMES)==5
        t=ast.parse(new)
        assert not any(isinstance(stmt,ast.Call) and isinstance(stmt.func,ast.Name) and
                       stmt.func.id in ('exec','eval','compile') for stmt in ast.walk(t))
        for name,y in defs(t).items():
            if name.startswith('_assemble_') or name=='_bind':continue
            if name=='_feed' and mode=='route':continue
            assert tree(y)==tree(base[name]),name
        for name,info in parts.items():
            a=vars(getattr(old,'_lib_'+name))
            b=vars(getattr(m,'_lib_'+name))
            known=vars(getattr(p._entry64(),'_lib_'+name))
            assert set(known)==set(info['shared'])
            assert all(known[k] is b[k] for k in known)
            assert set(b)==set(a)-set(info['missing'])
            if mode=='full':assert set(a)==set(b)
            odef=defs(base['_assemble_'+name])
            for key,fn in defs(defs(t)['_assemble_'+name]).items():
                assert tree(fn)==tree(odef[key]),key
            count=0
            for k,original in a.items():
                if k not in b:continue
                if inspect.isfunction(original) or inspect.isclass(original):
                    assert type(original)==type(b[k]),(name,k)
                    assert inspect.signature(original)==inspect.signature(b[k]),(name,k)
                else:
                    assert same(original,b[k]),(name,k,type(original).__name__,type(b[k]).__name__)
                    count+=1
            info['constants']=count
        audit[mode]=dict(sections=parts,sha256=pin,bytes=len(new),deflate=len(zlib.compress(new,9))-6)
    print(json.dumps(dict(inputs=inputs,match=matching,manual=differences,unused=unused,modes=audit),
                     sort_keys=True))
if __name__=='__main__':inspect_source()
