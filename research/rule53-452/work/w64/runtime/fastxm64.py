"""Shared plan 16 reductions for the pre-approved XM inference path."""
from pathlib import Path
import sys,ast,struct,textwrap
HOME=Path(__file__).resolve().parent
sys.path.insert(0,str(HOME))
from bundle64 import sha,shafile,json_bytes
from compute64 import exact
import xmadapter64 as xm
PLAN='e3c945aa247d3f530da5c92896458421df0ff05508aff5944fbd849b09f6f8a1'
def require():
    assert shafile(HOME/'plan-fastxm.md')==PLAN
    assert shafile(HOME/'xmadapter64.py')=='54317437146386e1a39a2cb918f178adbd9d0caadf3d1078c7e155c7f0a47a44'
    xm.require()

SAFE=r'''def _safe64(lo):
    for z in lo:
        if z in _GUARD or z in _ORDER or z in _BOUND:return False
        if z[-1:].isdecimal() and (not z.isdecimal() or len(z)>24):return False
    return True
'''

def semguard(raw):
    tree=ast.parse(raw.decode('utf8'))
    class Guard(ast.NodeTransformer):
        edits=0
        def visit_Expr(self,node):
            if isinstance(node.value,ast.Call) and ast.unparse(node.value.func)=='_parse':
                if ast.unparse(node.value)!='_parse(row, cache)':raise ValueError('Unexpected parse call')
                self.edits+=1
                return ast.If(test=ast.parse('not _safe64(row[1])',mode='eval').body,body=[node],orelse=[])
            return node
    guard=Guard()
    i=next(i for i,n in enumerate(tree.body) if isinstance(n,ast.FunctionDef) and n.name=='_evaluate')
    guard.visit(tree.body[i])
    assert guard.edits==2
    tree.body.insert(i,ast.parse(SAFE).body[0])
    ast.fix_missing_locations(tree)
    code=ast.unparse(tree)+'\n'
    compile(code,'sem64.py','exec')
    return code.encode('utf8')

PROJECT=r'''def resolve64(a,d):
    doc=base._HDR.sub('\n',d)
    if a.strip() in doc:return ((),None) if a else (None,[])
    src=Context(doc)
    events=[]
    forced=[]
    pending=[]
    previous=False
    complete=True
    memo={}
    for l,r in sc.regions(a):
        text=a[l:r+1]
        key=(text,previous)
        if key in memo:tag,v=memo[key]
        elif text in src.literals or f.neutral(text):tag,v='=',4
        else:
            item=_directional64(text,src.cache,src.patterns)[0]
            covered=len(item[0]&src.words)
            missing=len(item[0])-covered
            if set(item[1])-src.nums and (covered>=2 and missing<=1 or covered and not missing):
                pending.append((len(events),key,l,r))
                events.append(None)
                forced.append((l,r))
                previous=False
                continue
            tag,v=src.match(text,previous)
            memo[key]=tag,v
        events.append((l,r,tag,v))
        previous=tag=='='
        if not previous:
            if tag and v>=2:forced.append((l,r))
            else:complete=False
    if complete and events:return tuple(forced),None
    for index,key,l,r in pending:
        if key not in memo:memo[key]=src.match(*key)
        events[index]=(l,r,*memo[key])
    return None,events
statements.resolve64=resolve64
'''
PREP=r'''        blocks=list(ent._lib_lean.prepare(answer,doc))
        if len(blocks)==1:
            resolved,ev=statements.resolve64(answer,doc)
            if resolved is not None:return dict(resolved=resolved,lm=blocks[0][0]['lm']),op
        else:ev=statements(answer,doc)'''
INFER=r'''    if isinstance(blocks,dict):
        ent,_,_=_bindings64()
        channels=tuple(ent._lib_ground.channels(blocks['lm'],model['theta']))
        return sem_apply(blocks['resolved'],op),(),channels
    if blocks is None:'''

def optimize(tree,detail,projected):
    require()
    tree=dict(tree)
    s=tree['spanver/plugin64.py'].decode('utf8')
    s=exact(s,'_EARLY=True','_EARLY=False')
    if projected:
        line='    return ent,statements,agree'
        s=exact(s,line,textwrap.indent(PROJECT,'    ')+line)
        s=exact(s,'        ev=statements(answer,doc)\n        blocks=list(ent._lib_lean.prepare(answer,doc))',PREP)
        s=exact(s,'    if blocks is None:',INFER)
        tree['spanver/sem64.py']=semguard(tree['spanver/sem64.py'])
    compile(s,'plugin64.py','exec')
    tree['spanver/plugin64.py']=s.encode('utf8')
    return tree,dict(detail,sources={k:sha(b) for k,b in tree.items()},clipped_bound=False,
        projected=projected,semantic_parse_guard=projected,fast_plan=PLAN)

RT='        table='
E2='    CONSTANTS='
def compact(source,internal):
    """Replace only verified numeric SRE vectors. No deserialization of non-literal expressions."""
    receipt={}
    assert sys.platform=='win32' and sys.byteorder=='little' and sys.maxsize.bit_length()==63
    for key,prefix in [('runtime',RT)]+([('e2',E2)] if internal else []):
        lines=[s for s in source.split('\n') if s.startswith(prefix)]
        if len(lines)!=1:raise ValueError('Unexpected literal table count')
        rows=ast.literal_eval(lines[0][len(prefix):])
        before=sha(json_bytes(rows))
        hashes=[]
        def pack(seq):
            if not seq or not all(type(k) is int and 0<=k<2**32 for k in seq):raise ValueError('Unexpected SRE words')
            b=struct.pack('<%dI'%len(seq),*seq)
            assert tuple(memoryview(b).cast('I'))==tuple(seq)
            hashes.append(sha(b))
            return b
        if key=='runtime':
            changed=tuple((p,f,f2,pack(seq),g,names,look) for p,f,f2,seq,g,names,look in rows)
        else:
            changed=tuple((exp,(p,f,pack(seq),g,dict(names),tuple(look))) for exp,(p,f,seq,g,names,look) in rows)
        line=prefix+repr(changed)
        receipt[key]=dict(rows=len(rows),table_sha=before,sha256_uint32le=hashes,literal_sha=sha(line.encode('utf8')))
        source=exact(source,lines[0]+'\n',line+'\n')
    source=exact(source,'_sre.compile(pattern,final_flags,list(code),groups,dict(names),lookup)',
                   "_sre.compile(pattern,final_flags,list(memoryview(code).cast('I')),groups,dict(names),lookup)")
    if internal:
        source=exact(source,"if sys.implementation.name=='cpython' and sys.version_info[:3]==(3,10,11):",
            "if sys.implementation.name=='cpython' and sys.version_info[:3]==(3,10,11) and sys.platform=='win32' and sys.byteorder=='little' and sys.maxsize.bit_length()==63:")
        source=exact(source,'_sre.compile(*items[:5],tuple(items[-1]))',
            "_sre.compile(items[0],items[1],list(memoryview(items[2]).cast('I')),items[3],dict(items[4]),tuple(items[5]))")
    return source,receipt
