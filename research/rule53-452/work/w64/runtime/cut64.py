"""Derive an internal compact E2 from a signed W3/V2 assembly. Long route stays fully external."""
from pathlib import Path
import ast,sys,textwrap,json,re
HOME=Path(__file__).resolve().parent
sys.path.insert(0,str(HOME))
from bundle64 import sha,shafile,wrapper,json_bytes
from compute64 import exact
import xnadapter64
PLAN='cc8fa313ff9657ff25b330a50c000eb92801960bffdb7d5097dfe6dd22548b1c'
def require():
    assert shafile(HOME/'plan-w4.md')==PLAN
    assert shafile(HOME/'xnpack64.py')=='d99cd7ed63441a9e6ddcb1d0d0c58db36e00c7c322c57b430a22b3727328dc18'
    assert shafile(HOME/'xnadapter64.py')=='54134efed4df7c3b5034016cf174db95965c5f0b9e0a1b6dad0020276cfa0b7d'
    assert shafile(HOME/'fastxm64.py')=='81b6ba3e52a4282add6bf4861ee1c66128dda0db00753c4e227996d8024067f6'
    xnadapter64.require()
UNITS=r'''    _unit_short={}
    _unit_initial={}
    for root,abbr,scale,category in _UNITS:
        _unit_short.setdefault(abbr,(scale,category))
        _unit_initial.setdefault(root[:3],[]).append((root,(scale,category)))
    def unit(s):
        hit=_unit_short.get(s)
        if hit is not None:return hit
        for root,value in _unit_initial.get(s[:3],()):
            if s.startswith(root) and s[len(root):] in UNIT_ENDINGS:return value
        return 0,''
    def month(s):return _month_table.get(s)

'''
def units(source):
    tree=ast.parse(source)
    block=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='_assemble_scope')
    loc={n.targets[0].id:ast.literal_eval(n.value) for n in block.body if isinstance(n,ast.Assign)
        and isinstance(n.targets[0],ast.Name) and n.targets[0].id in ('_UNITS','_MONTHS','_ABBR')}
    table=next(n for n in block.body if isinstance(n,ast.FunctionDef) and n.name=='_words_to_tables')
    ends=[ast.literal_eval(n.iter) for n in ast.walk(table) if isinstance(n,ast.For) and
        isinstance(n.target,ast.Name) and n.target.id=='end']
    assert len(ends)==2 and list(map(len,ends))==[8,23]
    months=dict(loc['_ABBR'])
    for j,key in enumerate(loc['_MONTHS'],1):
        for end in ends[0]:months.setdefault(key+end,j)
    old={}
    for key,abbr,scale,name in loc['_UNITS']:
        assert len(key)>=3
        old.setdefault(abbr,(scale,name))
        for end in ends[1]:old.setdefault(key+end,(scale,name))
    for z,value in old.items():
        choices=[(scale,name) for key,abbr,scale,name in loc['_UNITS'] if z==abbr or
            z.startswith(key) and z[len(key):] in ends[1]]
        assert choices and all(item==value for item in choices)
    code='    _month_table=dict('+repr(tuple(months.items()))+')\n'+UNITS.replace('UNIT_ENDINGS',repr(set_literal(ends[1])))
    code=code.replace('in '+repr(set_literal(ends[1])),'in {'+','.join(map(repr,set_literal(ends[1])))+'}')
    i=source.index('    def _words_to_tables():')
    j=source.index('    def quantity(text):',i)
    return source[:i]+code+source[j:],dict(months=len(months),month_sha=sha(json_bytes(months)),units=len(old),unit_sha=sha(json_bytes(old)))
def set_literal(values):return tuple(dict.fromkeys(values))
DOC=r'''            labels = {}
            by = {}
            for (_, _, s) in clauses:
                if s in labels:continue
                record = _wordlist(s) if len(s)>96 else None
                if '?' in s or _NEUTRAL.match(s):continue
                labels[s]=len(raw)
                raw.append((s,record))
            if not raw:return _NO
            if all(item[2] in labels for item in parts):return _CLEAR
            candidates64={}
            for j,(s,record) in enumerate(raw):
                if record is None:
                    record=_wordlist(s)
                    raw[j]=(s,record)
                for key in _terms(record[1],cache):
                    if key not in by:by[key]=[j]
                    elif by[key] is not None:
                        if len(by[key])>=32:by[key]=None
                        else:by[key].append(j)
'''
IDS=r'''                signature64=frozenset(k for k in _terms(row[1],cache) if by.get(k))
                info64=candidates64.get(signature64)
                if info64 is None:
                    choices=sorted((len(by[k]),k) for k in signature64)
                    counts={}
                    for _,term in choices[:7]:
                        for candidate in by[term]:counts[candidate]=counts.get(candidate,0)+1
                    ids=sorted(counts,key=lambda v:(-counts[v],v))
                    candidates64[signature64]=ids,counts
                else:ids,counts=info64
'''
def semantic(s):
    s=exact(s,'if not _ENUM.fullmatch(piece):',"if piece[0] not in '#0123456789-*•' or not _ENUM.fullmatch(piece):")
    s=exact(s,"out.add('#' + z.translate(_BLANKS))","out.add('#' + (z if z.isdecimal() else z.translate(_BLANKS)))")
    i=s.index('            labels = {}',s.index('        def _evaluate(doc, answer):'))
    j=s.index('            can_clear = True',i)
    s=s[:i]+DOC+s[j:]
    i=s.index('                choices = sorted(((len(by[k]), k)',i)
    j=s.index('                if not ids:',i)
    return s[:i]+IDS+s[j:]

def alias_map(items,plugin=False):
    result={}
    for n in items:
        if not isinstance(n,ast.Assign) or len(n.targets)!=1 or not isinstance(n.targets[0],ast.Name):continue
        target=n.targets[0].id
        v=n.value
        if plugin:
            if not (isinstance(v,ast.Attribute) and isinstance(v.value,ast.Name) and v.value.id=='ent'):continue
            name=v.attr
        else:
            if not isinstance(v,ast.Name):continue
            name=v.id
        if name.startswith('_lib_'):result[target]=name
    return result

def calls(item,aliases,plugin=False):
    """Conservative qualified references. Assembly does not dispatch on strings."""
    for n in ast.walk(item):
        if isinstance(n,ast.Call) and isinstance(n.func,ast.Name):
            if n.func.id in ('getattr','vars','eval','exec','globals'):raise ValueError('Dynamic access forbidden')
        if not isinstance(n,ast.Attribute):continue
        host=n.value
        if isinstance(host,ast.Name):
            lib=aliases.get(host.id,host.id)
            if lib.startswith('_lib_'):yield lib,n.attr
        elif plugin and isinstance(host,ast.Attribute) and isinstance(host.value,ast.Name) and host.value.id=='ent' and host.attr.startswith('_lib_'):
            yield host.attr,n.attr
def names(node):
    if isinstance(node,(ast.FunctionDef,ast.ClassDef)):return {node.name}
    if isinstance(node,ast.Assign):
        return {n.id for k in node.targets for n in ast.walk(k) if isinstance(n,ast.Name) and isinstance(n.ctx,ast.Store)}
    return set()
def digest_code(f):
    parsed=ast.parse(ast.unparse(f)).body[0]
    if ast.get_docstring(parsed) is not None:parsed.body.pop(0)
    return sha(ast.dump(parsed).encode('utf8'))

def select(code,prefix):
    tree=ast.parse(code)
    short={n.name.replace('_assemble_','_lib_',1):n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name.startswith('_assemble_')}
    plugin=ast.parse(textwrap.dedent(prefix[prefix.index('    def _rt64_factory_1():'):prefix.index("    _rt64_modules['plugin64']=")]))
    aliases=alias_map(ast.walk(plugin),True)
    assert aliases=={'f':'_lib_facts','sc':'_lib_scope','base':'_lib_ground','res':'_lib_resolve','q':'_lib_reach'}
    roots=set(calls(plugin,aliases,True))
    roots.add(('_lib_russian','russian_stem'))
    needed={lib:set() for lib in short}
    exports={}
    for lib,node in short.items():
        ret=node.body[-1]
        assert isinstance(ret,ast.Return) and ret.value.func.id=='_Namespace'
        exports[lib]={k.arg for k in ret.value.keywords if isinstance(k.value,ast.Name) and k.value.id==k.arg}
        assert len(exports[lib])==len(ret.value.keywords)
    for lib,n in roots:
        assert n in exports[lib],(lib,n)
        needed[lib].add(n)
    local={lib:alias_map(node.body) for lib,node in short.items()}
    while True:
        prior=sum(map(len,needed.values()))
        for lib,node in short.items():
            for item in node.body[:-1]:
                labels=names(item)
                if labels and not labels&needed[lib]:continue
                for a in ast.walk(item):
                    if isinstance(a,ast.Name) and isinstance(a.ctx,ast.Load):needed[lib].add(a.id)
                for dep,target in calls(item,local[lib]):
                    if target not in exports[dep]:raise ValueError((lib,dep,target))
                    needed[dep].add(target)
        if prior==sum(map(len,needed.values())):break
    outside={n.name:n for n in ast.parse(prefix).body if isinstance(n,ast.FunctionDef)}
    parts=[]
    detail={}
    shared={}
    for lib,node in short.items():
        keep=[]
        dropped=[]
        for item in node.body[:-1]:
            labels=names(item)
            if labels and not labels&needed[lib]:
                dropped.extend(sorted(labels))
                continue
            if lib=='_lib_ground' and isinstance(item,ast.FunctionDef) and item.name in ('channels','_next_counts'):
                # Both bodies are pure, calling math.log, exp, sqrt and builtins only.
                before=digest_code(item)
                if digest_code(outside[item.name])==before:
                    shared[item.name]=before
                    continue
            keep.append(item)
        ret=node.body[-1]
        ret.value.keywords=[k for k in ret.value.keywords if k.arg in needed[lib]]
        keep.append(ret)
        node.body=keep
        ast.fix_missing_locations(node)
        derived=ast.unparse(node)
        parts.extend((derived,lib+'='+node.name+'()'))
        detail[lib]=dict(exports=[k.arg for k in ret.value.keywords],omitted=sorted(dropped),sha=sha(derived.encode('utf8')))
    start=code.index('def _assemble_ground():')
    end=code.index('from contextvars import ContextVar')
    tail=code[end:code.rindex('return _Namespace(')]
    symbols=(*short,'_seg_request','_shape_cache','_mask')
    reduced=code[:start]+'\n\n'.join(parts)+'\n'+tail+'return _Namespace('+','.join(k+'='+k for k in symbols)+')\n'
    return reduced,dict(shared=shared,roots=sorted(roots),selected=detail,symbols=symbols)
def derive(source,linked):
    require()
    assert linked['merged']['reference']==wrapper.E2_SOURCE
    marker='@lru_cache(maxsize=1)\ndef _entry64():\n'
    assert source.count(marker)==1
    before,big=source.split(marker)
    before=exact(before,'analyze = _entry64().analyze','from .entry63 import analyze')
    before=semantic(before)
    clean,measure=units(textwrap.dedent(big))
    cut,closure=select(clean,before)
    source=before+marker+textwrap.indent(cut,'    ')
    assert source.count('from .entry63 import analyze')==1
    compile(source,'spanver/product.py','exec')
    detail=dict(plan=PLAN,long_source=wrapper.E2_SOURCE,specialized_sha=sha(cut.encode('utf8')),
        previous_bytes=len(big.encode('utf8')),selected_bytes=len(textwrap.indent(cut,'    ').encode('utf8')),
        dictionaries=measure,closure=closure,semantic=['literal','candidate_cache','decimal','enumeration'])
    return source,dict(linked,selection=detail)
