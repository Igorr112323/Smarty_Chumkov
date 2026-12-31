"""L4.1 A. Merge existing definitions at build time, with ordinary direct Python re-exports."""
import ast,hashlib,json,math
from pathlib import Path

SCRIPT=Path(__file__).resolve()
HERE=SCRIPT.parent
PLAN='b77bec15e972329d119b42ecd791e24ae6d533c03790c7a6e45c1144e7c740bb'
REG='240a28537d2a922c8b9eb9d3a8ecbc7c1ebe3cf34d71ebe12d18dff1dd19efbb'
L3={
  "version": "L3.1-v2",
  "program": "1eb5ae9bf4dd4518a4026a35e051c9eab2d114a361ebd6f318a536a279fb63d4",
  "plan": "9ad2b174dd5ebc1d696762b4f24dee9108d73819d2de54f62a53f9ed5c9ba2b8",
  "registration": "9a6286320643ad7b7464dfa998a5735bb502551eb3411135afc40966993b22cb",
  "plan_v1": "9f9841dc6dc7a9411a4046430037b373ad37afd536ab4e1e0d2ffb29fc947da9",
  "l2_program": "98cedabc2a7cae9cb3dfafed74f3195e61d2899448ccd58d786cf6088d0871b5",
  "l2_registration": "72102f0ec54f3c4b9fb9a6344b6ea17e043a9a6ec432bc09eba1c9f910c84b3a",
  "l2": "f14ef18a2ea48d916997167801542326f5e468b8fd7f3f6c44969f01104555ea",
  "template": "46b46ab5b9de9ae6815028deb257d30be0ce5df4a073e6d75c9b985df2de111c",
  "plan_v2": "7653b72d27e6d8b0c944b775813d84c09d8a7d4ec96f3cc94d014bb47688d507",
  "prior_program": "f792c4ecabcedd225c29c32cf2c137a82a6e7f0c13a51d9e3229a0f6a92daa2e"
}
TEMPLATE='3428bd76100ba1dc937786b8327665924c2a23553ce4ee495c9ebb73c1185cce'
CACHE='2c7be0a0d3cc83c74f851d720227e96feba2311d84514487944652e9a00b618b'
PRIOR='index+request+lazy1+lean2+lean3b'
EV='spanver/evidence34.py'
FT='spanver/feat65.py'
RISK='spanver/answer_risk.py'
PRODUCT='spanver/product.py'
RULE='spanver/rule53.py'
CHANGED=(EV,FT,RISK,PRODUCT)
L3_FIXED={
  "spanver/lean_terms65.py": "5c258d989b6064dab29012e2e64d4e33fd31f5db4958c4126924c415f2b6f385",
  "spanver/feat65.py": "a98132236980a6f441a3549ab592762cb89793d0edc58be1adc0331772ee2690",
  "spanver/support_windows.py": "22138b0b962a00d7d4325e24397427fdfc2e6cc068555e9c601121210ecd1327",
  "spanver/lean_body65.py": "209660e7cf23c1c0307cde48a594e9010a24a3419379ffe4f19cb7722b8a2b74"
}
FIXED={
  "spanver/answer_risk.py": "a15945e1a4b6012eaec9663a6330f2855f961b97cc3b330100eb1b6aa3b481d9",
  "spanver/product.py": "b2afef2a7b0124e33308b4f66efb97698091600e9fa693e88d59b9032c4e839e",
  "spanver/share_calibration.py": "1ef8775b90ec9070702e34e29ab7fc68437823f049b19e525cb5d65154c4da1b",
  "spanver/__init__.py": "3cd883111e2a335f61f7376c75f80ab76fdd4f85a060aec482e27c454daa03f8",
  "spanver/module.py": "ae0d12f80a2d6aaef2d7000a11d6b3a7e06b009123cf6e91956b3f1c7366857c",
  "spanver/compact_claims.py": "31663f6ca8681d75e3853b02d005838ba30589fcec8b8647300841113074bed2"
}

def H(raw):return hashlib.sha256(raw).hexdigest()
def need(ok,what):
    if not ok:raise ValueError('L4.1 '+what)
def js(o):return json.dumps(o,ensure_ascii=False,separators=(',',':'),sort_keys=True,allow_nan=False).encode()
def registered():
    need(H((HERE/'plan.md').read_bytes())==PLAN and H((HERE/'registration.json').read_bytes())==REG,'registration')
    return dict(version='L4.1-a',program=H(SCRIPT.read_bytes()),plan=PLAN,registration=REG,
                parent=L3['program'],template=TEMPLATE,runtime_cache=CACHE)
def literal(raw,name):
    nodes=[n.value for n in ast.parse(raw).body if isinstance(n,ast.Assign) and len(n.targets)==1 and
           isinstance(n.targets[0],ast.Name) and n.targets[0].id==name]
    need(len(nodes)==1,'one literal '+name)
    return ast.literal_eval(nodes[0])
def checked(files,m):
    need(m.get('route')==PRIOR and 'lean4' not in m,'after L3.V2 only')
    core=m.get('lean3',{})
    need(all(core.get(k)==v for k,v in L3.items()),'signed L3.V2')
    need(m.get('runtime_cache')==CACHE and m.get('lean_program')==L3['l2_program']
         and m.get('lean_version')==L3['l2_registration'],'prior versions')
    need(set(core.get('changes',{}))==set(L3_FIXED)|{EV},'scope of L3')
    for k,v in core['changes'].items():
        need(k in files and H(files[k])==v.get('after'),'signed member '+k)
    for k,d in {**FIXED,**L3_FIXED}.items():
        need(k in files and H(files[k])==d,'untouched source '+k)
    parent=m.get('lean',{})
    need(parent.get('code')==L3['l2'] and
         core['changes'][EV]['before']==parent['changes'][EV]['after'],'L2-L3 link')
    need('spanver/share_calibration.json' in files and
         H(files['spanver/share_calibration.json'])==parent.get('curve')==
         '865679b355195426643a8158e924076a28a68992e9b8acc2851b14e43b73d9e9','calibration')
    need(RULE in files and H(files[RULE])==core.get('adapter')==parent.get('adapter') and
         literal(files[RULE],'NAME')==m.get('method'),'untouched adapter')
    raw=files[EV]
    params=literal(raw,'_FAST_PARAMS')
    need(type(params) is tuple and all(type(row) is tuple for row in params)
        and tuple(map(len,params))==(52,52,52,47)
        and all(type(v) in (float,int) and math.isfinite(v) for row in params for v in row),'numeric layout')
    line=b'_FAST_PARAMS = '+repr(params).encode('ascii')
    need(raw.count(line)==1 and line in raw.splitlines() and H(line)==core.get('literal')==parent.get('literal')
         and H(js(params))==m.get('fast'),'numeric binding')
    need(H(raw.replace(line,b'_FAST_PARAMS = ()'))==TEMPLATE,'evidence template')
    return line

def replace(s,old,new):
    need(s.count(old)==1,'exact source '+old[:38])
    return s.replace(old,new)
def members(s):
    return {n.name:n for n in ast.parse(s).body if isinstance(n,(ast.FunctionDef,ast.ClassDef))}
def names(s):
    result=[]
    for n in ast.parse(s).body:
        if isinstance(n,(ast.Import,ast.ImportFrom)):
            result.extend(k.asname or k.name for k in n.names)
        elif isinstance(n,(ast.FunctionDef,ast.ClassDef)):
            result.append(n.name)
        elif isinstance(n,ast.Assign):
            need(len(n.targets)==1 and isinstance(n.targets[0],ast.Name),'assignment')
            result.append(n.targets[0].id)
        else:
            need(isinstance(n,ast.Expr) and isinstance(n.value,ast.Constant) and
                 isinstance(n.value.value,str),'module declaration')
    need(len(result)==len(set(result)),'unique module names')
    return result
def split_header(s):
    first=ast.parse(s).body[0]
    doc=ast.get_source_segment(s,first)
    need(s.startswith(doc) and isinstance(first,ast.Expr) and isinstance(first.value,ast.Constant)
         and isinstance(first.value.value,str),'module documentation')
    return doc,s[len(doc):].lstrip('\n')
def public(s,target):
    doc,_=split_header(s)
    body=doc+'\nfrom .'+target+' import (\n    '+', '.join(names(s))+'\n)\n'
    need(names(body)==names(s) and ast.get_docstring(ast.parse(s))==ast.get_docstring(ast.parse(body)),
         're-export list')
    return body
def exact_functions(before,after,except_names=()):
    a,b=members(before),members(after)
    for name,node in a.items():
        need(name in b,'missing '+name)
        if name not in except_names:
            need(ast.dump(b[name])==ast.dump(node),'AST '+name)
        else:
            need(ast.dump(node.args)==ast.dump(b[name].args) and
                 ast.get_docstring(node,clean=False)==ast.get_docstring(b[name],clean=False),
                 'call signature '+name)
def merge_features(ev,ft):
    shared={'re','stem','_HEADER','_WORD'}
    need(set(names(ft))&set(names(ev))==shared,'feature globals')
    # These four names are already the same objects, signed above.
    _,body=split_header(ft)
    for original in ('import re\n','from .module import stem\n','from .evidence34 import _HEADER, _WORD\n'):
        body=replace(body,original,'')
    pre=replace(ev,'    from .feat65 import _bound65, _Document\n','')
    pre=replace(pre,'    from .feat65 import _bound65\n','')
    need('from .feat65' not in pre and 'from .evidence34' not in body,'no circular module load')
    joined=pre.rstrip()+'\n\n'+body
    exact_functions(ev,joined,('align','_phrases65'))
    exact_functions(ft,joined)
    need(set(names(joined))==set(names(ev))|set(names(ft)),'all feature symbols')
    need(literal(joined,'__all__')==literal(ev,'__all__'),'public evidence API')
    return joined,public(ft,'evidence34')
def merge_risk(product,risk):
    _,body=split_header(risk)
    need(names(risk)==['attach'] and 'from .answer_risk import attach\n' in product,'only the public attach')
    linked=replace(product,'from .answer_risk import attach\n',body.rstrip()+'\n')
    linked=replace(linked,'        from .feat65 import alignment_scope,summary\n',
                          '        from .evidence34 import alignment_scope,summary\n')
    exact_functions(risk,linked)
    exact_functions(product,linked,('verify',))
    old=members(product)['verify']
    new=members(linked)['verify']
    ports=[n for n in ast.walk(new) if isinstance(n,ast.ImportFrom) and n.level==1
           and n.module=='evidence34' and [k.name for k in n.names]==['alignment_scope','summary']]
    need(len(ports)==1,'feature import')
    ports[0].module='feat65'
    need(ast.dump(new)==ast.dump(old),'unchanged verify except static import address')
    need(set(names(product))==set(names(linked)),'product names')
    return linked,public(risk,'product')
def apply(files,meta):
    """Take the unsealed output of L3.V2, return a fresh mapping before manifest generation."""
    proof=registered()
    line=checked(files,meta)
    ev,ft=merge_features(files[EV].decode(),files[FT].decode())
    product,risk=merge_risk(files[PRODUCT].decode(),files[RISK].decode())
    staged={EV:ev.encode(),FT:ft.encode(),PRODUCT:product.encode(),RISK:risk.encode()}
    need(staged[EV].count(line)==1 and line in staged[EV].splitlines(),'preserve literal location')
    need(literal(staged[EV],'_FAST_PARAMS')==literal(files[EV],'_FAST_PARAMS'),'parameter identity')
    need(literal(product,'LIMIT')==2000000 and literal(product,'BACKENDS')==('compact','model','lexical'),'product')
    for path,source in staged.items():
        ast.parse(source,filename=path,feature_version=(3,10))
        compile(source,path,'exec',dont_inherit=True,optimize=0)
    merged={**files,**staged}
    need(set(merged)==set(files) and {k for k in files if merged[k]!=files[k]}==set(CHANGED),'delta')
    need(all(merged[k] is files[k] for k in files if k not in staged),'all other members identical')
    proof.update(adapter=H(files[RULE]),literal=H(line),
        changes={k:dict(before=H(files[k]),after=H(merged[k]))for k in CHANGED})
    return merged,dict(meta,route=PRIOR+'+lean4',lean4=proof)
