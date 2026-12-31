"""Exact XP projection factoring for validated short requests."""
from pathlib import Path
import sys,ast,re,zlib,json
HOME=Path(__file__).resolve().parent
sys.path.insert(0,str(HOME))
from bundle64 import shafile,sha,read
import asset64
PLAN='f87b8c2819ab493ff8d51daa55d69005a86caf7d6b867ff2f517bb2a1ff532f1'
FORM='047d669d7773b2d6fb15ce86163e26aeaeea26d7316eef53bf740986b961f811'
ZIP='225eaa8b265388dc30168b27315e6080def6d7f7d4557796ad83545def4fb4a0'
TABLE='45de0ff7243e566fe37888d50ed930e71d3a5843125eb9f33007ef45d8c0eec3'
def require():
    asset64.require()
    assert shafile(HOME/'plan-p5.md')==PLAN
    assert shafile(HOME/'asset64.py')=='3e09b629a746845d4b04c09b2405f2b9a4775a398dee32abb4b7fdba43536b7e'
    assert shafile(HOME/'p4pack64.py')=='638073547bffe9b38eed23229260be37ec8fbbb84fbfb752cd01c48f1be831b8'
def exact(s,a,b):
    if s.count(a)!=1:raise ValueError(('Expected one source fragment',a[:80],s.count(a)))
    return s.replace(a,b)
def routines(scope):return {n.name:n for n in scope.body if isinstance(n,ast.FunctionDef)}
def targets(scope):
    return {n.targets[0].id:n for n in scope.body if isinstance(n,ast.Assign) and len(n.targets)==1 and isinstance(n.targets[0],ast.Name)}
def freeze(values,source):
    def recursive(node):
        return tuple(map(recursive,node)) if type(node) is list else node
    prior=tuple(map(recursive,values))
    direct=[]
    pairs=[]
    mixed=[]
    for i,row in enumerate(values):
        if type(row) is not list:continue
        if all(type(item) is not list for item in row):
            direct.append(i)
            values[i]=tuple(row)
        elif all(type(child) is list and all(type(item) is not list for item in child) for child in row):
            pairs.append(i)
            values[i]=tuple(map(tuple,row))
        else:
            mixed.append(i)
            values[i]=recursive(row)
    assert repr(tuple(values))==repr(prior)
    code=("    for i in "+repr(tuple(direct))+":values[i]=tuple(values[i])\n"
          "    for i in "+repr(tuple(pairs))+":values[i]=tuple(map(tuple,values[i]))\n"
          "    for i in "+repr(tuple(mixed))+":values[i]=frozen(values[i])\n"
          "    return tuple(values),keys,bind,memoryview(raw)[stop:]")
    result=exact(source,'    return tuple(map(frozen,values)),keys,bind,memoryview(raw)[stop:]',code)
    return result,[len(direct),len(pairs),len(mixed)]
def common(text,keys,bind):
    top=ast.parse(text)
    outer=routines(top)['_entry64']
    inner=routines(outer)['_assemble_ground']
    a,b=targets(top),targets(inner)
    assert not set(targets(outer))&{'_TOK','_DEC','_HDR','_PUN','_STOP','stem','_norm'}
    old=routines(inner)['_norm']
    assert ast.dump(old)==ast.dump(routines(top)['_norm'])
    assert {node.id for node in ast.walk(old) if isinstance(node,ast.Name) and node.id.startswith('_')}=={'_PUN','_DEC','_STOP'}
    result=[old]
    for name in ('_STOP','_PUN'):
        assert ast.dump(a[name])==ast.dump(b[name])
        result.append(b[name])
    for name in ('_TOK','_DEC','_HDR'):
        left=a[name].value
        right=b[name].value
        assert left.func.id=='_rt64_compile' and right.func.id=='_bind'
        assert not left.keywords and not right.keywords
        assert len(left.args)==1 and len(right.args)==2
        assert ast.dump(left.args[0])==ast.dump(right.args[1])
        assert keys[bind[right.args[0].value]][1]==0
        result.append(b[name])
    assert len([n for n in top.body if ast.unparse(n)=='from .module import stem'])==1
    imports=[n for n in inner.body if isinstance(n,(ast.Import,ast.ImportFrom))]
    assert list(map(ast.unparse,imports))==['import math','import re','import zlib','from spanver.module import stem']
    # Module import stem is stable within a process. It and its definition are
    # deliberately retained. Imports below become dead after factoring.
    for node in imports:
        if ast.unparse(node) in ('import re','import math','import zlib'):
            result.append(node)
    assert all(not any(isinstance(z,ast.Name) and z.id in ('zlib','math','re') for z in ast.walk(x))
               for x in inner.body if x not in result)
    proof=sha(ast.dump(old).encode())
    lines=text.splitlines(keepends=True)
    for node in sorted(result,key=lambda z:z.lineno,reverse=True):
        del lines[node.lineno-1:node.end_lineno]
    return ''.join(lines),proof
ORIGINAL="""                blocks = list(ent._lib_lean.prepare(answer, doc))
                if len(blocks) == 1:
                    (resolved, ev) = statements.resolve64(answer, doc)
                    if resolved is not None:
                        return (dict(resolved=resolved, lm=blocks[0][0]['lm']), op)
                else:
                    ev = statements(answer, doc)
"""
STAGED="""                if _request64.get() and type(answer) is str and type(doc) is str and 0 < len(answer.split(None,256)) <= 256:
                    resolved, ev = statements.resolve64(answer, doc)
                    if resolved is not None:
                        return (dict(resolved=resolved), op)
                    blocks = list(ent._lib_lean.prepare(answer, doc))
                else:
                    blocks = list(ent._lib_lean.prepare(answer, doc))
                    if len(blocks) == 1:
                        resolved, ev = statements.resolve64(answer, doc)
                        if resolved is not None:
                            return (dict(resolved=resolved, lm=blocks[0][0]['lm']), op)
                    else:
                        ev = statements(answer, doc)
"""
def projection(source):
    source=exact(source,ORIGINAL,STAGED)
    old="""                (ent, _, _) = _bindings64()
                channels = tuple(ent._lib_ground.channels(blocks['lm'], model['theta']))
"""
    new="""                if 'lm' in blocks:
                    (ent, _, _) = _bindings64()
                    channels = tuple(ent._lib_ground.channels(blocks['lm'], model['theta']))
                else:
                    channels = tuple(row[2] for row in token_rows64(answer, doc, model['theta']))
"""
    source=exact(source,old,new)
    f=routines(ast.parse(source))['_checked_rows64']
    assert len(f.body)==1 and isinstance(f.body[0],ast.For)
    validator=f.body[0].body[0]
    assert isinstance(validator,ast.If) and len(validator.body)==1 and isinstance(validator.body[0],ast.Raise)
    body=ast.unparse(validator).replace('\n','\n            ')
    cached="""    current=_request64.get()
    saved=current[3] if current and a is current[0] and type(vectors) is tuple else None
    if saved is not None and len(saved)==len(vectors) and all(row[2] is v for row,v in zip(saved,vectors)):
        for row in saved:
            values=row[2]
            @CHECK@
            yield row
        return
""".replace('@CHECK@',body)
    pivot='def _checked_rows64(a, vectors):\n'
    source=exact(source,pivot,pivot+cached)
    new=routines(ast.parse(source))['_checked_rows64']
    assert ast.dump(new.body[2].body[0].body[1])==ast.dump(validator)
    assert ast.dump(new.body[-1])==ast.dump(f.body[0])
    return source
def transform(source,asset,example):
    require()
    if example:assert sha(source)==FORM
    assert sha(asset)==TABLE
    raw=zlib.decompress(asset)
    values,keys,bind=json.loads(raw[4:4+int.from_bytes(raw[:4],'little')])
    text=source.decode('utf8')
    if not example:
        expected=read(HOME/'p4-artifacts/XP-2982/P4/standard/app/spanver/product.py')
        assert sha(expected)==FORM
        pivot='def _constants64():'
        assert expected.decode('utf8').split(pivot)[1]==text.split(pivot)[1]
    filtered,detail=freeze(values,text)
    combined,proof=common(filtered,keys,bind)
    reduced=projection(combined)
    ast.parse(reduced)
    compile(reduced,'spanver/product.py','exec',dont_inherit=True,optimize=0)
    return reduced.encode('utf8'),dict(source=sha(source),reference=FORM,signature=proof,freeze=detail,
        max_projection_tokens=256,inside_request=True,checked_rows=True,table=sha(asset))
