"""Semantics-preserving specialization for the action-only API. Build-time helpers are not shipped."""
from pathlib import Path
import ast,hashlib,importlib.util,json,sys
HOME=Path(__file__).resolve().parent
sys.path.insert(0,str(HOME))
from compute64 import exact
import fusion64
from bundle64 import sha,shafile,json_bytes
PLAN='4a8b73b521ca2165b8525f32bbdac58eb103d77ebca433c573b06e91a31a5309'
TABLES=('_ROOTS','_MOD','_GUARD','_ORDER','_UNITS','_MULT','_MONTH','_CARD','_BOUND')
SHORT=r'''    can_clear=True
    delayed=[]
    best=None
    def supported(claim,text,positions):
        conflict=None
        for pos in positions:
            sentence,record0=raw[pos]
            if pos not in parsed:
                try:parsed[pos]=_parse(record0,cache)
                except _Unknown:parsed[pos]=None
            signal=_compare(claim,parsed[pos])
            if signal==0:return 0
            if signal or signal is None and _cropped(sentence,text):conflict=1
        return conflict
    for lo,hi,text in parts:
        if text in labels:continue
        row=_wordlist(text)
        if '?' in row[1] or _NEUTRAL.match(text):
            can_clear=False
            continue
        a=_parse(row,cache)
        if a is None:
            can_clear=False
            continue
        if best is not None and hi-lo<=best[1]-best[0]:continue
        choices=sorted((len(by[k]),k) for k in _terms(row[1],cache) if by.get(k))
        counts={}
        for _,term in choices[:7]:
            for candidate in by[term]:counts[candidate]=counts.get(candidate,0)+1
        ids=sorted(counts,key=lambda v:(-counts[v],v))
        if not ids:
            can_clear=False
            continue
        if len(ids)>7 and counts[ids[6]]==counts[ids[7]]:
            if can_clear:delayed.append((a,text,ids[:7]))
            continue
        found=supported(a,text,ids[:7])
        if found==0:continue
        can_clear=False
        if found:best=lo,hi
    if best is not None:return ('add',best[0],best[1])
    if not can_clear:return _NO
    for claim,text,ids in delayed:
        if supported(claim,text,ids)!=0:return _NO
    return _CLEAR

def inspect64(doc: str, answer: str):
    if not isinstance(doc,str) or not isinstance(answer,str):return _NO
    try:return _evaluate(doc,answer)
    except _Unknown:return _NO
'''
def immutable(v):
    if type(v) in (list,tuple):return tuple(immutable(x) for x in v)
    if type(v) not in (str,float,int,bool,type(None)):raise ValueError(type(v))
    return v
def fold(source,raw):
    loc=HOME.parent/'xd/transport/spanver/sem64.py'
    assert shafile(loc)==sha(raw)==fusion64.SOURCES['sem64.py']
    spec=importlib.util.spec_from_file_location('_static_semantics_tables',loc)
    module=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    values={}
    signatures={}
    for key in TABLES:
        obj=getattr(module,key)
        assert type(obj) is dict and all(type(k) is str for k in obj)
        rows=tuple((k,immutable(v)) for k,v in obj.items())
        assert json_bytes(obj)==json_bytes(dict(rows))
        values[key]=rows
        signatures[key]=sha(json_bytes(rows))
    tree=ast.parse(source)
    keep=[]
    for node in tree.body:
        if isinstance(node,ast.FunctionDef) and node.name in ('_family','_put','_units'):continue
        if isinstance(node,ast.For):
            if not isinstance(node.target,ast.Name) or node.target.id!='_table':raise ValueError('Unexpected setup loop')
            continue
        if isinstance(node,ast.Expr) and isinstance(node.value,ast.Call):
            if ast.unparse(node.value.func) not in ('_family','_put','_units','_CARD.update'):raise ValueError('Unexpected setup call')
            continue
        if isinstance(node,ast.Assign) and len(node.targets)==1 and isinstance(node.targets[0],ast.Name):
            k=node.targets[0].id
            if k in values:
                node.value=ast.parse('dict('+repr(values[k])+')',mode='eval').body
        keep.append(node)
    tree.body=keep
    ast.fix_missing_locations(tree)
    return ast.unparse(tree)+'\n',signatures

def semantic(raw,freeze=False):
    assert sha(raw)==fusion64.SOURCES['sem64.py']
    text=raw.decode('utf8')
    a=text.index('def _evaluate(doc,answer):')
    b=text.index('    positives=negatives=bits=0',a)
    source=text[:a]+text[a:b].replace('return _MISS','return _NO')+SHORT
    signatures={}
    if freeze:source,signatures=fold(source,raw)
    compile(source,'sem64.py','exec')
    return source.encode('utf8'),signatures

FIRST=r'''
def _first_tree64(ensemble,x):
    if len(ensemble)==4:
        base,starts,rows,stride=ensemble
        out=base[0]
        for first in starts:
            j=first
            node=rows[j]
            while node[0]>=0:
                j=j+1 if x[node[0]]<=node[1] else first+node[2]
                node=rows[j]
            out+=node[1]
    else:
        base,trees=ensemble
        out=base[0]
        for tree in trees:
            j=0
            node=tree[j]
            while node[0]>=0:
                j=j+1 if x[node[0]]<=node[1] else node[2]
                node=tree[j]
            out+=node[1]
    return out/1000000.

def _c_active64(item,heads,index):
    if index not in (0,1,2):return _c_scores(item,heads)
    x,actions,*_=item
    response=(_first_tree64(heads['response'],x),0.,0.)
    conditional=[_tree(heads['action'],u[2]) for u in actions]
    return direct64(item,response,conditional)
'''
def attach(raw):
    s=raw.decode('utf8')
    s=exact(s,"        self.ng3=set()","        self.ng3=None\n        self.fragments=set()")
    s=exact(s,"if len(word)>4:self.ng3.update(word[j:j+3] for j in range(min(64,len(word)-2)))","if len(word)>4:self.fragments.add(word)")
    s=exact(s,"                    length=min(64,len(w)-2)","""                    if self.ng3 is None:
                        self.ng3=set()
                        for token in self.fragments:
                            self.ng3.update(token[j:j+3] for j in range(min(64,len(token)-2)))
                    length=min(64,len(w)-2)""")
    s=exact(s,"            self.facts.append((frozenset(packet[1]),frozenset(packet[2]),len(packet[0])))",
      "            self.facts.append((frozenset(packet[1]),frozenset(packet[2]),len(packet[0])))\n        return items")
    s=exact(s,'        witness.add(loc,units,cache)','        items=witness.add(loc,units,cache)')
    s=exact(s,'''        for _,_,raw in loc:
            item=cache.get(raw)
            h=item[2] if item is not None else _norm(raw,cache)[2]''','''        for item in items:
            h=item[2]''')
    s=exact(s,'_c_choose64(_c_scores(get(True),heads),recipe)','_c_choose64(_c_active64(get(True),heads,recipe[0]),recipe)')
    s+='\n'+FIRST
    compile(s,'specialized.py','exec')
    return s.encode('utf8')
