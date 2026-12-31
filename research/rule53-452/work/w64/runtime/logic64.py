"""Build-time derivation of one request-local XI route with equivalent decisions."""
from pathlib import Path
import sys
HOME=Path(__file__).resolve().parent
sys.path.insert(0,str(HOME))
from compute64 import exact
import ast,importlib.util,fusion64
from bundle64 import shafile,sha,json_bytes
PLAN='1e7b6eef7f4138021b3a19c022d0dae711fc21dfdc0dbfa472c2eba0dfe58434'
def require():
    assert shafile(HOME/'plan-logic.md')==PLAN

CACHE=r'''
    saved=ent._seg_request.set({})
    try:
        ev=statements(answer,doc)
        blocks=list(ent._lib_lean.prepare(answer,doc))
    finally:
        ent._seg_request.reset(saved)'''
DIRECT=r'''def effective64(a,pair,events,model):
    ent,_,_= _bindings64()
    b,words=pair
    m=ent._lib_resolve.data(events,b['bounds'])
    if m[2] or m[1] and m[3]:
        ch=ent._lib_ground.channels(b['lm'],model['theta'])
        return None,ent._lib_resolve.harmonize((),m,0),ch
    return part64(a,pair,events,model)

'''
FORM=r'''_digits64=re.compile(r'[0-9]+')
_plain64=re.compile(r'[А-Яа-яЁёA-Za-z0-9№ ]+[.!?]?')
_invalid64=re.compile(r'[0-9] +[0-9]|[0-9][А-Яа-яЁёA-Za-z]|[А-Яа-яЁёA-Za-z][0-9]')
def _form64(text,parts,result):
    if not _plain64.fullmatch(text) or _invalid64.search(text):return
    parsed,targets=result
    terms,nums,names,ops,signs,seq,pivots,cause=parsed
    if not nums or len(names)>1 or cause:return
    if f._CITATION.search(sc.quantity(text)):return
    raw=f._SYMS.findall(text.replace('ё','е').replace('Ё','Е'))
    lo=[x.lower() for x in raw]
    scales=[]
    for i,x in enumerate(lo):
        if x in f.NUMBER_WORDS_DIGITS or x in f._NUMBER_CASE or x in f._MULT or sc.month(x):return
        if x.isdecimal():
            scale=sc.unit(lo[i+1])[0] if i+1<len(lo) else 0
            if type(scale) is not int or scale<0:return
            scales.append(scale or 1)
    if len(scales)!=len(parts):return
    values=tuple('#'+str(int(u)*z) for u,z in zip(parts,scales))
    indices=tuple(i for i,r in enumerate(seq) if r.startswith('#'))
    if nums!=values or tuple(seq[i] for i in indices)!=values:return
    return result,tuple(scales),indices

def _directional64(text,cache,patterns):
    if len(text)>512 or not f._NUM_RE.search(text):return sc.directional(text,cache)
    pieces=tuple(_digits64.split(text))
    frozen=patterns.get(pieces)
    if frozen is False:return sc.directional(text,cache)
    parts=_digits64.findall(text)
    if any(len(x)>18 for x in parts):return sc.directional(text,cache)
    if frozen is not None:
        (parsed,targets),scales,indices=frozen
        values=tuple('#'+str(int(u)*z) for u,z in zip(parts,scales))
        seq=list(parsed[5])
        for i,x in zip(indices,values):seq[i]=x
        return ((parsed[0],values,*parsed[2:5],tuple(seq),*parsed[6:]),targets)
    result=sc.directional(text,cache)
    if len(patterns)<512:patterns[pieces]=_form64(text,parts,result) or False
    return result

'''
INIT=r'''        self.patterns={}
        self.words=set()
        self.nums=set()
        self.cache={}
        self.by={}
        self.docs=[]
        self.raw=[]
        self.literals=set()
        for l,r in sc.regions(text):
            clause=text[l:r+1]
            if clause in self.literals:continue
            j=len(self.raw)
            self.literals.add(clause)
            self.raw.append(clause)
            record=_directional64(clause,self.cache,self.patterns)
            self.docs.append(record if j<4096 else None)
            a=record[0]
            self.words.update(a[0])
            self.nums.update(a[1])
            for term in a[0]|set(a[1]):
                if term not in self.by:self.by[term]=[j]
                else:
                    row=self.by[term]
                    if row is None:continue
                    if len(row)<32:row.append(j)
                    else:self.by[term]=None'''

Z=r'''    ch=ent._lib_ground.channels(lm,model['theta'])
    bounds,broad,units=ent._lib_lean.design(a,b,ch,words)
    m=ent._lib_resolve.data(events,bounds)
    def direction(feats,channels):
        k=ent._lib_monotone.score(feats,'K')
        d=ent._lib_monotone.score(feats,'D')
        return .8*k+.12*((k+d)/2)+.08*ent._lib_scope.penalty(channels)
    wide=direction(broad,ch)
    local=tuple(direction(features,ch[l:r]) for features,(l,r,*_) in zip(units,bounds))
    base=ent._lib_resolve.modulation(local,bounds,wide,m[0])[3]
    explanation,listing,h=ent._lib_residual.style(a[bounds[0][2]:bounds[-1][3]+1])[:3]
    value=base+.04*listing+.035*explanation-.035*(h and not explanation)
    score=ratio(lm,model['conditional'])'''

def optimize(proof,mode):
    if mode=='N1':return proof
    if mode not in ('N2','N3'):raise ValueError(mode)
    s=exact(proof,'class Context(sc.Context):',FORM+'class Context(sc.Context):')
    s=exact(s,'        super().__init__(text)',INIT)
    s=exact(s,'pair=sc.directional(text,self.cache)','pair=_directional64(text,self.cache,self.patterns)')
    s=exact(s,'                priority=(v,score);verdict=tag;value=v',"""                priority=(v,score);verdict=tag;value=v
                if v==3 and score==(len(a[0]),0,len(a[2])) and a[1] and set(a[1])-self.nums:break""")
    return s

def bind(special,infer,mode):
    s=exact(special,"\n    ev=statements(answer,doc)\n    blocks=list(ent._lib_lean.prepare(answer,doc))",CACHE)
    if mode=='N3':
        i=s.index('    (bounds,delta,z,v,m),ch=q.inputs')
        j=s.index('    x=listing',i)
        s=s[:i]+Z+'\n'+s[j:]
        s=exact(s,'    g=z[1][3]-delta[3]','    g=value-.035*(c-s)')
        s=exact(s,'marks=blend(v[1],loc,.25)','marks=blend(local,loc,.25)')
    return s+'\n'+DIRECT+exact(infer,'margin,regions,ch=part64(answer,pair,events,model)','margin,regions,ch=effective64(answer,pair,events,model)')

TABLES=('_ROOTS','_MOD','_GUARD','_ORDER','_UNITS','_MULT','_MONTH','_CARD','_BOUND')
from special64 import SHORT
def immutable(v):
    if type(v) in (list,tuple):return tuple(immutable(x) for x in v)
    if type(v) not in (str,float,int,bool,type(None)):raise ValueError(type(v))
    return v
def fold(source,raw):
    loc=HOME.parent/'xi/xiportable/sem64.py'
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
