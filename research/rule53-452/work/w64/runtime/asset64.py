"""Shared immutable literal table. No call accepts user-supplied executable content."""
from pathlib import Path
import sys,ast,json,struct,zlib
HOME=Path(__file__).resolve().parent
sys.path.insert(0,str(HOME))
from bundle64 import sha,shafile,json_bytes
import dispatch64,p3adapter64
PLAN='062713bbabac3d154d3e1d146accbc2e2c25b8a4c6b7e93877ffad601bab9491'
ASSET='runtime64.z'
def require():
    assert shafile(HOME/'plan-p4.md')==PLAN
    assert shafile(HOME/'plan-dual-standard.md')=='99b2fc88db6b1e4fe6aec17856542a27a7b5ed03165faab1d2d3c1dceaee3b81'
    assert shafile(HOME/'p3adapter64.py')=='98b60beb240aeb1e14b64a9a397fd7d3f1b2d643945041ed95bdad34da310ef9'
    p3adapter64.require()

LOADER=r'''def _constants64():
    path=Path(__file__).with_name('runtime64.z')
    _stamp(path)
    raw=zlib.decompress(_verified(path,'@CHECK@'))
    stop=4+int.from_bytes(raw[:4],'little')
    values,keys,bind=json.loads(raw[4:stop])
    def frozen(row):
        return tuple(map(frozen,row)) if type(row) is list else row
    return tuple(map(frozen,values)),keys,bind,memoryview(raw)[stop:]
_L64,_keys64,_binds64,_words64=_constants64()
def _D64(index):return dict(_L64[index])
def _rt64_regex(signature=None):
    import sys,unicodedata
    if sys.implementation.name!='cpython':return re.compile
    try:
        import _sre
        current=(sys.implementation.name,sys.version_info[:3],sys.implementation.cache_tag,
            sys.platform,sys.byteorder,sys.maxsize.bit_length(),unicodedata.unidata_version,_sre.MAGIC,_sre.CODESIZE)
    except (ImportError,AttributeError):return re.compile
    if signature is not None and signature!=current:return re.compile
    signatures=@SIGNATURES@
    if current not in signatures:return re.compile
    second=current==signatures[1]
    lookup={(_L64[line[0]],line[1]):line for line in _keys64}
    def checked(pattern,flags=0):
        if type(pattern) is not str or not isinstance(flags,int):return re.compile(pattern,flags)
        row=lookup.get((pattern,int(flags)))
        if row is None:return re.compile(pattern,flags)
        _,_,f,g,names,index,start,n,m=row
        if second:start+=n;n=m
        code=list(_words64[start:start+n].cast('I'))
        return _sre.compile(pattern,f,code,g,dict(names),tuple(index))
    return checked
_rt64_compile=_rt64_regex()
'''
BIND=r'''    def _bind(idx,expression,flags=0):
        p,expected=_keys64[_binds64[idx]][:2]
        if flags!=expected or expression!=_L64[p]:raise RuntimeError('Ошибка таблицы регулярных выражений.')
        return _rt64_compile(expression,flags)
'''
def immutable(v):
    if type(v) is tuple:return all(map(immutable,v))
    return type(v) in (int,float,str,bool,type(None))
def frozen(v):
    return tuple(map(frozen,v)) if type(v) is list else v
class Restore(ast.NodeTransformer):
    def __init__(self,values):self.values=values
    def visit_Subscript(self,node):
        if isinstance(node.value,ast.Name) and node.value.id=='_L64' and isinstance(node.slice,ast.Constant):
            value=self.values[ast.literal_eval(node.slice)]
            return ast.parse(repr(value),mode='eval').body
        return self.generic_visit(node)
    def visit_Call(self,node):
        if isinstance(node.func,ast.Name) and node.func.id=='_D64':
            value=dict(self.values[ast.literal_eval(node.args[0])])
            return ast.parse(repr(value),mode='eval').body
        return self.generic_visit(node)
class Share(ast.NodeTransformer):
    def __init__(self):
        self.indices={}
        self.rows=[]
        self.changes=0
    def add(self,value):
        key=repr(value)
        if key not in self.indices:
            self.indices[key]=len(self.rows)
            self.rows.append(value)
        return self.indices[key]
    def visit(self,node):
        if isinstance(node,ast.JoinedStr) or isinstance(node,ast.Expr) and isinstance(node.value,ast.Constant):
            return node
        if (isinstance(node,ast.Tuple) and isinstance(node.ctx,ast.Load) or isinstance(node,ast.Dict) or
             isinstance(node,ast.Constant) and isinstance(node.value,str)):
            try:value=ast.literal_eval(node)
            except (ValueError,TypeError):return self.generic_visit(node)
            mutable=type(value) is dict
            literal=tuple(value.items()) if mutable else value
            if immutable(literal) and len(repr(value).encode('utf8'))>=32:
                revived=ast.parse(repr(value),mode='eval').body
                if ast.dump(revived)==ast.dump(node):
                    self.changes+=1
                    idx=self.add(literal)
                    expr=('_D64(%d)' if mutable else '_L64[%d]')%idx
                    return ast.copy_location(ast.parse(expr,mode='eval').body,node)
        return self.generic_visit(node)
def one_line(source,prefix):
    row,=[s for s in source.split('\n') if s.startswith(prefix)]
    return ast.literal_eval(row[len(prefix):])
def combine(source):
    require()
    left=one_line(source,'        table=')
    right=one_line(source,'    CONSTANTS=')
    assert len(left)==35 and len(right)==43
    reference={(p,f):(final,code,g,dict(names),tuple(look)) for p,f,final,code,g,names,look in left}
    keys=[]
    for expected,(p,final,code,g,names,look) in right:
        keys.append((p,expected))
        original=(final,code,g,dict(names),tuple(look))
        assert reference.setdefault(keys[-1],original)==original
    base=source[:source.index('def _rt64_regex(signature=None):')]
    main=source[source.index('_space64=_rt64_compile('):]
    i=main.index('    MAGIC=20171005',main.index('def _entry64():'))
    j=main.index('    def _assemble_ground():',i)
    main=main[:i]+'    import re,sys\n    from types import SimpleNamespace as _Namespace\n'+BIND+main[j:]
    target=ast.parse(main)
    digest=ast.dump(target)
    assert main.count('_L64')==1 and '_D64' not in main
    shared=Share()
    tree=shared.visit(target)
    ast.fix_missing_locations(tree)
    reduced=ast.unparse(tree)+'\n'
    restore=Restore(shared.rows).visit(ast.parse(reduced))
    assert ast.dump(restore)==digest
    patterns=sorted(reference)
    compiled=dispatch64.tables(patterns)
    versions=tuple(sig for sig,series in compiled)
    assert tuple(s[1] for s in versions)==((3,10,11),(3,12,14))
    blob=bytearray()
    headers=[]
    for row1,row2 in zip(*(series for sig,series in compiled),strict=True):
        assert row1[:3]+row1[4:]==row2[:3]+row2[4:]
        p,flags,final,seq,g,names,look=row1
        start=len(blob)
        sizes=[]
        for source_row in (row1,row2):
            sequence=source_row[3]
            encoded=struct.pack('<%dI'%len(sequence),*sequence)
            assert tuple(memoryview(encoded).cast('I'))==sequence
            blob.extend(encoded)
            sizes.append(len(encoded))
        assert reference[p,flags]==(final,bytes(blob[start:start+sizes[0]]),g,dict(names),tuple(look))
        headers.append([shared.add(p),flags,final,g,names,look,start,*sizes])
    binds=[patterns.index(k) for k in keys]
    front=json_bytes([shared.rows,headers,binds])
    raw=struct.pack('<I',len(front))+front+blob
    packed=zlib.compress(raw,9)
    recovered=zlib.decompress(packed)
    assert recovered==raw
    values,resolved,indices=json.loads(recovered[4:4+len(front)])
    assert list(map(frozen,values))==shared.rows and indices==binds
    for p,rows in enumerate(resolved):
        key,flags,final,g,names,look,start,n,m=rows
        assert (values[key],flags)==patterns[p]
        for v,chunk in enumerate((blob[start:start+n],blob[start+n:start+n+m])):
            row=compiled[v][1][p]
            assert (values[key],flags,final,tuple(memoryview(chunk).cast('I')),g,
                tuple(tuple(x) for x in names),tuple(look))==row
    loader=LOADER.replace('@CHECK@',sha(packed)).replace('@SIGNATURES@',repr(versions))
    new=base+loader+reduced
    compile(new,'spanver/product.py','exec')
    return new.encode('utf8'),packed,dict(source=sha(source.encode('utf8')),references=shared.changes,
        unique=len(shared.rows),table=sha(front),bytes=len(packed),payload=sha(packed),
        restored_ast=sha(digest.encode('utf8')),keys=len(headers),original=[len(left),len(right)],
        signatures=versions,words=len(blob)//4,word_sha=sha(bytes(blob)),bound=binds,
        literal_sha=sha(json_bytes(values)),deflate=True)
