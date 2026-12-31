"""L3.1 V2, optional derivative after lazy2build65.complete. Pure source edits only."""
from pathlib import Path
import ast,re,hashlib
SCRIPT=Path(__file__).resolve()
HERE=SCRIPT.parent
V1='f792c4ecabcedd225c29c32cf2c137a82a6e7f0c13a51d9e3229a0f6a92daa2e'
PLAN2='7653b72d27e6d8b0c944b775813d84c09d8a7d4ec96f3cc94d014bb47688d507'
if hashlib.sha256((HERE/'stage3.py').read_bytes()).hexdigest()!=V1:raise ValueError('V1 SHA')
if __package__:
    from . import stage3 as parent
else:
    import stage3 as parent
need=parent.need
need(Path(parent.__file__).resolve()==HERE/'stage3.py','V1 module path')
H=parent.H
EV,TERMS,FRAME,RULE=parent.EV,parent.TERMS,parent.FRAME,parent.RULE
SW='spanver/support_windows.py'
BODY='spanver/lean_body65.py'
CHANGED=(*parent.CHANGED,SW,BODY)
PRIOR=parent.PRIOR
PREFILTER=parent.PREFILTER
FIXED=parent.FIXED

def registered():
    base=parent.registered()
    need(H((HERE/'plan-v2.md').read_bytes())==PLAN2 and base['program']==V1,'V2 registration')
    return dict(base,version='L3.1-v2',plan_v2=PLAN2,prior_program=V1,program=H(SCRIPT.read_bytes()))

def branches(pattern):
    """Top-level choices of the exact twelve signed, well-formed expressions."""
    level=start=0
    escaped=group=False
    for j,ch in enumerate(pattern):
        if escaped:escaped=False;continue
        if ch=='\\':escaped=True;continue
        if group:
            if ch==']':group=False
            continue
        if ch=='[':group=True
        elif ch=='(':level+=1
        elif ch==')':level-=1
        elif ch=='|' and level==0:
            yield pattern[start:j]
            start=j+1
    need(not level and not group and not escaped,'signal syntax')
    yield pattern[start:]
def required(expr):
    if expr.startswith(r'\b(?:'):
        if expr.endswith(r')\b'):expr=expr[5:-3]
        elif expr.endswith(')'):expr=expr[5:-1]
        else:raise ValueError('signal grouping')
    start=r'^\s*(?:да|нет)[.,]|'
    if expr.startswith(start):expr='да|нет|'+expr[len(start):]
    literals=[]
    for part in branches(expr):
        match=re.match('[а-яё ]+',part)
        if not match:return ()
        # An optional terminal literal would not be necessary.
        if part[match.end():].startswith(('?','*','{')):return ()
        literals.append(match[0])
    return tuple(literals)
def patterns(text):
    node,=[n for n in ast.parse(text).body if isinstance(n,ast.Assign) and
           isinstance(n.targets[0],ast.Name) and n.targets[0].id=='_SIGNALS']
    old=ast.get_source_segment(text,node)
    marker='_SIGNALS = [re.compile(x,re.I) for x in '
    need(old.startswith(marker) and old.endswith(']]'),'signal source')
    expressions=old[len(marker):-1]
    original=ast.literal_eval(expressions)
    need(len(original)==12 and all(type(x) is str for x in original),'all expressions')
    necessary=tuple(required(x) for x in original)
    need([i for i,x in enumerate(necessary) if not x]==[7,8,9],'anchored branches')
    return old,expressions,necessary
def support(raw):
    text=raw.decode()
    old,expr,necessary=patterns(text)
    # Letters outside this finite set take the original unfiltered regex path.
    # A public _SIGNALS access still creates exactly one ordinary list of Patterns.
    table="_SOURCE65="+expr+"\n_PREFIX65="+repr(necessary)+"""
_SAFE65=frozenset(map(chr,range(128)))|frozenset(map(chr,range(1040,1104)))|frozenset('Ёё—–…«» ')
_SLOTS65=[None]*len(_SOURCE65)
def _pattern65(i,cache):
    rule=cache[i]
    if rule is None:
        cache[i]=rule=re.compile(_SOURCE65[i],re.I)
    return rule
def _scan65(s,cache):
    folded=s.casefold() if set(s)<=_SAFE65 else None
    values=[]
    for i,prefixes in enumerate(_PREFIX65):
        rule=cache[i]
        if rule is None:
            if folded is not None and prefixes and not any(x in folded for x in prefixes):
                values.append(0)
                continue
            rule=_pattern65(i,cache)
        values.append(int(bool(rule.search(s))))
    return values
def _signal_flags65(s):
    if '_SIGNALS' in globals():
        return [int(bool(rule.search(s))) for rule in _SIGNALS]
    return _scan65(s,_SLOTS65)
def __getattr__(key):
    if key=='_SIGNALS':
        rules=[_pattern65(i,_SLOTS65) for i in range(len(_SOURCE65))]
        return globals().setdefault(key,rules)
    raise AttributeError(key)
def __dir__():
    return sorted(set(globals())|{'_SIGNALS'})
"""
    new=parent.replace(text,'x += [int(bool(rule.search(s))) for rule in _SIGNALS]','x += _signal_flags65(s)')
    new=parent.replace(new,old,table)
    need(parent.literal(new,'_SOURCE65')==ast.literal_eval(expr),'signal literals')
    return new.encode()
def shape(raw):
    text=parent.replace(raw.decode(),'from .support_windows import _SIGNALS, divide, run',
                        'from .support_windows import _signal_flags65, divide, run')
    text=parent.replace(text,'f += [int(bool(rule.search(s))) for rule in _SIGNALS]','f += _signal_flags65(s)')
    return text.encode()
def aligned(raw):
    old='    from .compact_claims import align as shared_align'
    text=parent.replace(raw.decode(),old,'''    from .feat65 import _bound65, _Document
    if _bound65(answer,document) is not None:
        index=_Document(document)
        return index.size,list(index.words(answer,True))
'''+old)
    return text.encode()
def apply(files,meta):
    proof=registered()
    work,m=parent.apply(files,meta)
    evo=aligned(work[EV])
    sw=support(work[SW])
    body=shape(work[BODY])
    parent.interface(work[EV],evo,{'align'})
    parent.interface(work[BODY],body,{'shape'})
    parent.interface(work[SW],sw,{'Alignment'})
    for k,v in ((EV,evo),(SW,sw),(BODY,body)):
        ast.parse(v,filename=k,feature_version=(3,10))
        compile(v,k,'exec',dont_inherit=True,optimize=0)
    result={**work,EV:evo,SW:sw,BODY:body}
    need(set(result)==set(files) and {k for k in result if result[k]!=files[k]}==set(CHANGED),'V2 delta')
    need(all(result[k] is files[k] for k in files if k not in CHANGED),'other modules')
    model=parent.checked(files,meta)
    need(evo.count(model)==1 and model in evo.splitlines(),'retained constants')
    proof.update(adapter=H(files[RULE]),literal=H(model),prior=m['lean3']['changes'],
                 changes={k:dict(before=H(files[k]),after=H(result[k])) for k in CHANGED})
    return result,dict(meta,route=PRIOR+'+lean3b',lean3=proof)
