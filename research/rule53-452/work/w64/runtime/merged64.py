"""Static composition. Only the individually verified E2 source is eligible."""
from pathlib import Path
import sys,json,re,textwrap,ast
HOME=Path(__file__).resolve().parent
sys.path.insert(0,str(HOME))
from bundle64 import sha,shafile,wrapper
from compute64 import exact
import logic64,special64,fusion64
PLAN='e115236fb54ccd611f60b92424fff311c6771d8bf437c199acf698c5d17eb95e'
def require():
    assert shafile(HOME/'plan-merged.md')==PLAN
    logic64.require()

DELAY=r'''        if best is not None and hi-lo<=best[1]-best[0]:
            _parse(row,cache)
            continue
        choices=sorted((len(by[k]),k) for k in _terms(row[1],cache) if by.get(k))
        counts={}
        for _,term in choices[:7]:
            for candidate in by[term]:counts[candidate]=counts.get(candidate,0)+1
        ids=sorted(counts,key=lambda v:(-counts[v],v))
        if not ids:
            can_clear=False
            delayed.append((row,text,()))
            continue
        if len(ids)>7 and counts[ids[6]]==counts[ids[7]]:
            delayed.append((row,text,ids[:7]))
            continue
        a=_parse(row,cache)
        if a is None:
            can_clear=False
            continue
        found=supported(a,text,ids[:7])
        if found==0:continue
        can_clear=False
        if found:best=lo,hi
    if best is not None:
        for row,text,ids in delayed:_parse(row,cache)
        return ('add',best[0],best[1])
    if not can_clear:return _NO
    for row,text,ids in delayed:
        claim=_parse(row,cache)
        if claim is None or supported(claim,text,ids)!=0:return _NO
    return _CLEAR
'''
def semantic(raw):
    assert sha(raw)==fusion64.SOURCES['sem64.py']
    src=raw.decode('utf8')
    i=src.index('def _evaluate(doc,answer):')
    j=src.index('    positives=negatives=bits=0',i)
    a=special64.SHORT.index('        a=_parse(row,cache)')
    b=special64.SHORT.index('def inspect64(',a)
    reduced=src[:i]+src[i:j].replace('return _MISS','return _NO')+special64.SHORT[:a]+DELAY+'\n'+special64.SHORT[b:]
    source,signatures=logic64.fold(reduced,raw)
    compile(source,'sem64.py','exec')
    return source.encode('utf8'),signatures

FLAGS=r'''        self.side={}
        self.flag_cache={}
    def flags64(self,text):
        sig=ent._mask(text)
        known=self.flag_cache.get(sig)
        if known is not None:return (known[0],('',text),*known[2:])
        result=flags(text)
        if not result[1][0] and len(self.flag_cache)<1024:self.flag_cache[sig]=result
        return result'''
UPPER=r'''            b=candidate[0]
            if a[0] and a[0]==b[0] and a[1] and b[1] and not set(a[1])<=set(b[1]):
                tag,v,score='',0,(len(a[0]),0,len(a[2]&b[2]))
            else:
                tag,v,score=sc.upper(pair,candidate)'''
def optimize(proof):
    s=logic64.optimize(proof,'N3')
    s=exact(s,'        self.side={}',FLAGS)
    s=exact(s,'info=flags(self.raw[j])','info=self.flags64(self.raw[j])')
    s=exact(s,'        x=flags(text)','        x=self.flags64(text)')
    return exact(s,'            tag,v,score=sc.upper(pair,candidate)',UPPER)

STEM="""        rv = rv.removesuffix('и')
        result = prefix + rv
        start=len(result)-4 if result.endswith('ость') else len(result)-3 if result.endswith('ост') else -1
        if start>=r2_start:
            result=result[:start]
        if result.endswith('ейше'):result=result[:-4]
        elif result.endswith('ейш'):result=result[:-3]
        if result.endswith('нн'):result=result[:-1]
        return result.removesuffix('ь')
"""
NAMES=('_lib_ground','_lib_monotone','_lib_density','_lib_lean','_lib_russian','_lib_facts',
       '_lib_resolve','_lib_residual','_lib_scope','_lib_reach','_mask','_seg_request','_shape_cache',
       'token_risk','tokens','analyze','_render')
def merged(source,entry):
    if sha(entry)!=wrapper.E2_SOURCE:raise ValueError('Not the verified E2 source')
    before=entry.decode('utf8')
    tree=ast.parse(before)
    assert not any(isinstance(n,(ast.Global,ast.Nonlocal)) for n in tree.body)
    for node in ast.walk(tree):
        if isinstance(node,ast.Name):assert node.id not in ('globals','eval','exec','__file__','__name__')
    raw=exact(before,"if not re.fullmatch('[а-я]+', word):",
        "if not word or not all('а'<=letter<='я' for letter in word):")
    i=raw.index("        rv = re.sub('и$', '', rv)")
    j=raw.index('    return _Namespace(VOWELS=',i)
    raw=raw[:i]+STEM+raw[j:]
    s=exact(source,'from . import entry63 as ent','ent = _entry64()')
    s=exact(s,'from .entry63 import analyze','analyze = _entry64().analyze')
    for k,v in (('facts','f'),('scope','sc'),('ground','base'),('resolve','res'),('reach','q')):
        s=exact(s,'from .entry63 import _lib_'+k+' as '+v,v+' = ent._lib_'+k)
    if 'from .entry63 import' in s or 'import entry63 as' in s:raise ValueError('Unexpected E2 import')
    s+='\n@lru_cache(maxsize=1)\ndef _entry64():\n'
    s+=textwrap.indent(raw,'    ')+'\n'
    s+='    return _Namespace('+','.join(k+'='+k for k in NAMES)+')\n'
    compile(s,'spanver/product.py','exec')
    return s,dict(reference=sha(entry),static_code=sha(raw.encode('utf8')),changed=['russian_stem'],
        symbols=NAMES,first_call='request',complete_long=True,api_source_retained=True)
