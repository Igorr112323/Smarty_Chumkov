"""L2.1 — source-to-source split after lazy65.apply; controller only, no application imports.

Use apply(files,meta) and pass both returned values to the existing packager.
All model literals, product.verify, the adapter and pre-clock modules stay in place.
"""
from pathlib import Path
import ast
import hashlib
import json
import math

HERE=Path(__file__).resolve().parent
SOURCE=Path(__file__).resolve()
SUPPLEMENT='ba228ea772717f22fec068a70963d74032f51a7622bead5c07adaf8c09f165b1'
REG_CAL='f43e284abd61a5cbad4099d72513cc30aa50a3037e7c40ae3e41ab4e8696722a'
CURVE='spanver/share_calibration.json'
PLAN='c94a9430149ed33012f69049d49590145fc8b6d2cb78f2842e14f85e8200218b'
REG='ede49d0af6e42c3bef0ab136f8bf1ae5d92e42dd2549491694b60f62a45e6e6e'
L1='6093cc62c8e23731a6ae9848acd5b0427691edfce37761d30f47de64f0cfd29a'
FAST_TEMPLATE='31327dadd1d34353558662430cbd89efd6a12adf7ef679bb188c490c9d9dac06'
EV='spanver/evidence34.py'
CAL='spanver/share_calibration.py'
ADAPTER='spanver/rule53.py'
FEATURE='spanver/feat65.py'
ADDITIONS=('spanver/lean_terms65.py','spanver/lean_body65.py','spanver/lean_fit65.py')
FIXED={
  CURVE:'865679b355195426643a8158e924076a28a68992e9b8acc2851b14e43b73d9e9',
  "spanver/product.py": "b2afef2a7b0124e33308b4f66efb97698091600e9fa693e88d59b9032c4e839e",
  "spanver/feat65.py": "fc817f04cb9d8df294cedd243aef282e6c9481d57722371741610d60f90bc1fa",
  "spanver/share_calibration.py": "f3f0a10c4590eed0ec1a1f84b8985eeb8dc3c884ac5776119d7f0a46c8b53111",
  "spanver/answer_risk.py": "a15945e1a4b6012eaec9663a6330f2855f961b97cc3b330100eb1b6aa3b481d9",
  "spanver/module.py": "ae0d12f80a2d6aaef2d7000a11d6b3a7e06b009123cf6e91956b3f1c7366857c",
  "spanver/__init__.py": "3cd883111e2a335f61f7376c75f80ab76fdd4f85a060aec482e27c454daa03f8",
  "spanver/claim_inference.py": "8a043372ec43ab4870f99e2278a0340968621dec84e00127f49699f118e7de19",
  "spanver/support_windows.py": "32c9b4a8a98ec793c9b7720b11c3fc96c8e54b653551cb4e53164c05d6f5c315",
  "spanver/compact_claims.py": "31663f6ca8681d75e3853b02d005838ba30589fcec8b8647300841113074bed2"
}
TERMS=('NOTICE','DIGIT','replace_one','_QUANTITIES','_LINKS','_QUALIFIED','same_quantity')
BODY=('META','TURN','NEG','ngrams','shape','forest','style','adjust','estimate','decode','long_spans',
      'fast_vector','fast_features','fast_scores','aligned_spans')
FIT=('fit','model_signal')
def h(raw):
    return hashlib.sha256(raw).hexdigest()
def js(obj):
    return json.dumps(obj,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def need(ok,msg):
    if not ok:raise ValueError('lean65: '+msg)
def registered():
    need(h((HERE/'plan.md').read_bytes())==PLAN and h((HERE/'registration.json').read_bytes())==REG,'registration')
    need(h((HERE/'plan-cal.md').read_bytes())==SUPPLEMENT and
         h((HERE/'registration-cal.json').read_bytes())==REG_CAL,'calibration registration')
    return dict(code=h(SOURCE.read_bytes()),registration=REG,plan=PLAN,plan_cal=SUPPLEMENT,
                registration_cal=REG_CAL,curve=FIXED[CURVE])
def assigned(node):
    if isinstance(node,ast.FunctionDef):return node.name
    if isinstance(node,ast.Assign) and len(node.targets)==1 and isinstance(node.targets[0],ast.Name):
        return node.targets[0].id
    return None
def literal(source,name):
    matches=[n for n in ast.parse(source).body if assigned(n)==name]
    need(len(matches)==1 and isinstance(matches[0],ast.Assign),'one assignment '+name)
    return ast.literal_eval(matches[0].value)
def check_fast(raw,expected):
    values=literal(raw,'_FAST_PARAMS')
    need(type(values) is tuple and all(type(v) is tuple for v in values)
         and tuple(map(len,values))==(52,52,52,47),'parameter shapes')
    need(all(type(x) in (int,float) and math.isfinite(x) for row in values for x in row),'parameter type')
    need(h(js(values))==expected,'fast digest')
    line=b'_FAST_PARAMS = '+repr(values).encode('ascii')
    need(raw.count(line)==1 and line in raw.splitlines(),'exact unmodified parameter literal')
    need(h(raw.replace(line,b'_FAST_PARAMS = ()'))==FAST_TEMPLATE,'L1 source excluding parameter literal')
    return line
def records(raw):
    text=raw.decode('utf8')
    rows=text.splitlines(keepends=True)
    for n in ast.parse(text).body:
        start=min([n.lineno]+[a.lineno for a in getattr(n,'decorator_list',())])
        chunk=''.join(rows[start-1:n.end_lineno]).rstrip('\n')
        need(n.col_offset==0,'top-level node')
        yield assigned(n),n,chunk
def forward(name,node,source,target):
    # Every forwarded definition is positional-or-keyword and undecorated.
    a=node.args
    need(not node.decorator_list and not (a.posonlyargs or a.vararg or a.kwonlyargs or a.kwarg),'signature '+name)
    signature=source.split('\n',1)[0]
    need(signature.startswith('def '+name+'(') and signature.endswith(':'),'one-line signature '+name)
    doc=ast.get_docstring(node,clean=False)
    args=','.join(x.arg for x in a.args)
    return '\n'.join([signature]+(['    '+repr(doc)] if doc is not None else [])+[
        '    from .'+target+' import '+name+' as _impl65',
        '    return _impl65('+args+')'])
def encoded(chunks):
    return ('\n'.join(chunks)+'\n').encode('utf8')
def evidence(raw):
    hot=[]
    terms=['"""Literal mismatch continuation. No parameter or result cache."""',
        'import re','from collections import Counter','from .evidence34 import _WORD,claims,roots,span,stem']
    body=['"""Deferred scoring paths, with the original support_windows import in shape."""',
        'import re,math','from collections import Counter',
        'from .evidence34 import _WORD,_HEADER,STOPWORDS,predict_type,stem,claims,roots,span,align,direct',
        'from .lean_terms65 import NOTICE,DIGIT']
    seen=[]
    exports=[]
    for name,node,src in records(raw):
        if isinstance(node,(ast.Import,ast.ImportFrom)):
            exports.extend(x.asname or x.name for x in node.names)
            if src in ('import json','import zlib'):continue
        if name is not None:exports.append(name)
        if name in TERMS or name in BODY:
            deferred,target=(terms,'lean_terms65') if name in TERMS else (body,'lean_body65')
            seen.append(name)
            deferred.append(src)
            if isinstance(node,ast.FunctionDef):
                hot.append(forward(name,node,src,target))
        elif name=='load':
            pivot='    data = json.loads(zlib.decompress(Path(path).read_bytes()))'
            need(src.count(pivot)==1,'load uses only local decoding')
            hot.append(src.replace(pivot,'    import json,zlib\n'+pivot))
        elif name=='direct':
            pivot='    if same_quantity(answer,document):'
            need(src.count(pivot)==1,'direct continuation')
            before,rest=src.split(pivot)
            terms.append('def _continue_direct65(answer, document):\n'+pivot+rest)
            hot.append(before+'    from .lean_terms65 import _continue_direct65\n'
                              '    return _continue_direct65(answer, document)')
        elif name=='__getattr__':
            stop='    raise AttributeError(name)'
            need(src.endswith(stop),'support_windows fallback')
            hot.append(src[:-len(stop)]+'''    if name=='json':
        import json
        return json
    if name=='zlib':
        import zlib
        return zlib
    if name in ('NOTICE','DIGIT','_QUANTITIES','_LINKS','_QUALIFIED'):
        from . import lean_terms65
        return getattr(lean_terms65,name)
    if name in ('META','TURN','NEG'):
        from . import lean_body65
        return getattr(lean_body65,name)
    raise AttributeError(name)''')
        else:
            hot.append(src)
    need(sorted(seen)==sorted(TERMS+BODY),'all moved definitions')
    hot.append('__all__ = '+repr(tuple(k for k in exports if not k.startswith('_'))))
    hot.append("def __dir__():\n    return sorted(set(globals()) | {'json','zlib','NOTICE','DIGIT','_QUANTITIES','_LINKS','_QUALIFIED','META','TURN','NEG'})")
    return encoded(hot),encoded(terms),encoded(body)
ORIGINAL="json.loads(FILE.read_text(encoding='utf-8'))"
DISPATCH='_payload65()'
def calibration(raw,curve):
    need(h(curve)==FIXED[CURVE],'calibration bytes')
    parsed=json.loads(curve.decode('utf8'))
    literal_source=repr(parsed)
    need(repr(ast.literal_eval(literal_source))==literal_source and
         js(ast.literal_eval(literal_source))==js(parsed),'exact calibration literal')
    hot=[]
    other=['"""Optional fit and experimental helper functions from share_calibration."""']
    seen=[]
    exports=[]
    for name,node,src in records(raw):
        if isinstance(node,(ast.Import,ast.ImportFrom)):
            exports.extend(x.asname or x.name for x in node.names)
            if src=='import json':continue
        if name is not None:exports.append(name)
        if name in FIT:
            other.append(src)
            seen.append(name)
            hot.append(forward(name,node,src,'lean_fit65'))
        elif name in ('predict','validation_accepted','estimate'):
            need(src.count(ORIGINAL)==1,'single curve load '+name)
            hot.append(src.replace(ORIGINAL,DISPATCH))
        else:
            hot.append(src)
    need(tuple(seen)==FIT,'optional helpers')
    hot.extend([
        '__all__ = '+repr(tuple(k for k in exports if not k.startswith('_'))),
        "def __dir__():\n    return sorted(set(globals()) | {'json'})",
        """def __getattr__(name):
    if name=='json':
        import json
        return json
    raise AttributeError(name)""",
        'def _payload65():',
        '    raw = FILE.read_bytes()',
        '    if raw == '+repr(curve)+':',
        '        return '+literal_source,
        '    import io,json',
        "    with io.TextIOWrapper(io.BytesIO(raw), encoding='utf-8') as source:",
        '        return json.loads(source.read())'])
    return encoded(hot),encoded(other)
def check_equivalence(original,main,targets):
    """Exact moved bodies and names, unchanged public signatures, and rejoined direct."""
    named=lambda src:{k:n for k,n,_ in records(src) if k}
    old=named(original)
    now=named(main)
    moved={k:n for filename in targets for k,n in named(filename).items()}
    dump=ast.dump
    for k,prior in old.items():
        if k=='__getattr__':continue
        if isinstance(prior,ast.FunctionDef):
            need(k in now and dump(prior.args)==dump(now[k].args),'retained interface '+k)
            need(ast.get_docstring(prior,clean=False)==ast.get_docstring(now[k],clean=False),'docstring '+k)
        if k=='direct':
            fn=now[k]
            need(len(fn.body)>=3 and isinstance(fn.body[-2],ast.ImportFrom)
                 and fn.body[-2].module=='lean_terms65' and fn.body[-2].level==1
                 and ast.unparse(fn.body[-1])=='return _continue_direct65(answer, document)','direct dispatch')
            fn.body=fn.body[:-2]+moved['_continue_direct65'].body
            need(dump(fn)==dump(prior),'direct source identity')
        elif k=='load':
            fn=now[k]
            need(ast.dump(fn.body[0])==dump(ast.parse('import json,zlib').body[0]),'deferred load imports')
            fn.body=fn.body[1:]
            need(dump(fn)==dump(prior),'load identity')
        elif k in ('predict','validation_accepted','estimate') and 'validation_accepted' in old:
            entry=next(src for name,_,src in records(main) if name==k)
            need(entry.count(DISPATCH)==1 and
                 dump(ast.parse(entry.replace(DISPATCH,ORIGINAL)).body[0])==dump(prior),'curve call '+k)
        elif k in moved:
            need(dump(moved[k])==dump(prior),'moved definition '+k)
        else:
            need(k in now and dump(now[k])==dump(prior),'retained definition '+k)
def apply(files,meta):
    """Return a fresh mapping. Caller regenerates SHA256SUMS.txt and the external inventory."""
    proof=registered()
    need(meta.get('route')=='index+request+lazy1' and 'lean' not in meta,'order after L1')
    lazy=meta.get('lazy',{})
    need(lazy.get('code')==L1,'expected lazy65 transform')
    for k,expected in FIXED.items():
        need(k in files and h(files[k])==expected,'source '+k)
    need(not set(files).intersection(ADDITIONS),'additional name exists')
    for k in (EV,FEATURE):
        need(lazy['changes'][k]['after']==h(files[k]),'L1 digest '+k)
    if ADAPTER in lazy['changes']:
        need(lazy['changes'][ADAPTER]['after']==h(files[ADAPTER]),'L1 adapter hash')
    need(literal(files[ADAPTER],'NAME')==meta['method'],'name')
    old=files[EV]
    line=check_fast(old,meta['fast'])
    ev,terms,body=evidence(old)
    cal,fit=calibration(files[CAL],files[CURVE])
    need(ev.count(line)==1 and line in ev.splitlines() and literal(ev,'_FAST_PARAMS')==literal(old,'_FAST_PARAMS'),'weight preservation')
    check_equivalence(old,ev,[terms,body])
    check_equivalence(files[CAL],cal,[fit])
    changes={EV:ev,CAL:cal,ADDITIONS[0]:terms,ADDITIONS[1]:body,ADDITIONS[2]:fit}
    for name,data in changes.items():
        ast.parse(data,filename=name,feature_version=(3,10))
        compile(data,name,'exec',dont_inherit=True,optimize=0)
    result={**files,**changes}
    need(all(result[k] is files[k] for k in files if k not in (EV,CAL)),'unrelated member')
    proof.update(template=FAST_TEMPLATE,literal=h(line),adapter=h(files[ADAPTER]),parent=L1,
         changes={n:dict(before=h(files[n]) if n in files else None,after=h(b)) for n,b in changes.items()})
    return result,dict(meta,route=meta['route']+'+lean2',lean=proof)
