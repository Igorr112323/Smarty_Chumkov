"""L3.1 V1. Deterministic source transform after lazy2build65.complete. No product imports."""
from pathlib import Path
import ast
import hashlib
import json
import math

SCRIPT=Path(__file__).resolve()
HERE=SCRIPT.parent
PLAN='9ad2b174dd5ebc1d696762b4f24dee9108d73819d2de54f62a53f9ed5c9ba2b8'
REG='9a6286320643ad7b7464dfa998a5735bb502551eb3411135afc40966993b22cb'
V1='9f9841dc6dc7a9411a4046430037b373ad37afd536ab4e1e0d2ffb29fc947da9'
PARENT='98cedabc2a7cae9cb3dfafed74f3195e61d2899448ccd58d786cf6088d0871b5'
REG2='72102f0ec54f3c4b9fb9a6344b6ea17e043a9a6ec432bc09eba1c9f910c84b3a'
L2='f14ef18a2ea48d916997167801542326f5e468b8fd7f3f6c44969f01104555ea'
TEMPLATE='46b46ab5b9de9ae6815028deb257d30be0ce5df4a073e6d75c9b985df2de111c'
FIXED={
  "product": "b2afef2a7b0124e33308b4f66efb97698091600e9fa693e88d59b9032c4e839e",
  "lean_terms65": "a1f8076b69e972c68eb3f2e710907427e74ebe83332394f80d21e049b9f6af9b",
  "lean_body65": "adaa7a5cdac319ac1d8980afcc5169c22ad14e9f3027df760fde19486583ec2c",
  "lean_fit65": "859dec10670e7ae2b0f86f58103395a5a25c2a1628dab92f45fa97fbb23b2d56",
  "module": "ae0d12f80a2d6aaef2d7000a11d6b3a7e06b009123cf6e91956b3f1c7366857c",
  "__init__": "3cd883111e2a335f61f7376c75f80ab76fdd4f85a060aec482e27c454daa03f8",
  "feat65": "fc817f04cb9d8df294cedd243aef282e6c9481d57722371741610d60f90bc1fa",
  "answer_risk": "a15945e1a4b6012eaec9663a6330f2855f961b97cc3b330100eb1b6aa3b481d9",
  "support_windows": "32c9b4a8a98ec793c9b7720b11c3fc96c8e54b653551cb4e53164c05d6f5c315",
  "claim_inference": "8a043372ec43ab4870f99e2278a0340968621dec84e00127f49699f118e7de19",
  "compact_claims": "31663f6ca8681d75e3853b02d005838ba30589fcec8b8647300841113074bed2",
  "share_calibration": "1ef8775b90ec9070702e34e29ab7fc68437823f049b19e525cb5d65154c4da1b"
}
EV='spanver/evidence34.py'
TERMS='spanver/lean_terms65.py'
FRAME='spanver/feat65.py'
RULE='spanver/rule53.py'
CHANGED=(EV,TERMS,FRAME)
PRIOR='index+request+lazy1+lean2'
PREFILTER='не[т длв]|отс|[уУ]то'
def H(raw):return hashlib.sha256(raw).hexdigest()
def js(value):
    return json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def need(ok,msg):
    if not ok:raise ValueError('stage3 '+msg)
def registered():
    for name,d in [('plan.md',PLAN),('registration.json',REG),('plan-v1.md',V1)]:
        need(H((HERE/name).read_bytes())==d,'registration '+name)
    return dict(version='L3.1-v1',program=H(SCRIPT.read_bytes()),plan=PLAN,registration=REG,
                plan_v1=V1,l2_program=PARENT,l2_registration=REG2,l2=L2,template=TEMPLATE)
def literal(raw,key):
    entries=[n.value for n in ast.parse(raw).body if isinstance(n,ast.Assign) and len(n.targets)==1
             and isinstance(n.targets[0],ast.Name) and n.targets[0].id==key]
    need(len(entries)==1,'unique assignment '+key)
    return ast.literal_eval(entries[0])
def checked(files,m):
    need(m.get('route')==PRIOR and 'lean3' not in m,'input order')
    need(m.get('lean_program')==PARENT and m.get('lean_version')==REG2,'complete')
    lean=m.get('lean',{})
    need(lean.get('code')==L2,'core')
    for name,d in FIXED.items():
        k='spanver/'+name+'.py'
        need(k in files and H(files[k])==d,'fixed '+k)
    for k in (EV,TERMS,'spanver/lean_fit65.py','spanver/lean_body65.py','spanver/share_calibration.py'):
        need(k in files and H(files[k])==lean.get('changes',{}).get(k,{}).get('after'),'L2 member '+k)
    need(RULE in files and H(files[RULE])==lean.get('adapter') and
         literal(files[RULE],'NAME')==m.get('method'),'rule adapter')
    need('spanver/share_calibration.json' in files and
         H(files['spanver/share_calibration.json'])==lean.get('curve')==
         '865679b355195426643a8158e924076a28a68992e9b8acc2851b14e43b73d9e9','curve')
    raw=files[EV]
    weights=literal(raw,'_FAST_PARAMS')
    need(type(weights) is tuple and all(type(row) is tuple for row in weights) and
         tuple(map(len,weights))==(52,52,52,47) and
         all(type(x) in (float,int) and math.isfinite(x) for row in weights for x in row),'parameter structure')
    line=b'_FAST_PARAMS = '+repr(weights).encode('ascii')
    need(line in raw.splitlines() and raw.count(line)==1 and H(line)==lean.get('literal')
         and H(js(weights))==m.get('fast'),'signed model')
    need(H(raw.replace(line,b'_FAST_PARAMS = ()'))==TEMPLATE,'L2 evidence template')
    return line
def replace(s,old,new):
    need(s.count(old)==1,'single source marker '+old[:30])
    return s.replace(old,new)
def divide(s,marker):
    need(s.count(marker)==1,'unique split '+marker[:30])
    return s.split(marker)
def change_frame(raw):
    s=raw.decode()
    s=replace(s,'("answer", "document", "aligned", "fast")','("answer", "document", "aligned", "fast", "terms65")')
    s=replace(s,'self.aligned = self.fast = None','self.terms65 = self.aligned = self.fast = None')
    s=replace(s,'frame.aligned = frame.fast = frame.answer = frame.document = None',
                'frame.terms65 = frame.aligned = frame.fast = frame.answer = frame.document = None')
    return s.encode()
def source_terms(term):
    pre,rest=divide(term,'def replace_one(')
    implementation,tail=divide(rest,'_QUANTITIES = ')
    implementation='def replace_one('+implementation
    more,loop=divide(tail,'def _continue_direct65(answer, document):\n')
    initial,loop=divide(loop,'    actual = ')
    actual,loop=divide(loop,'    parts = claims(answer)\n    spans = []\n')
    masked,loop=divide(loop,'    frames = {}\n')
    prepare,loop=divide(loop,'    exact = 0\n')
    find,loop=divide(loop,'        numbers = [')
    deferred,finish=divide(loop,'    if copied+exact==len(parts) and parts:\n')
    # "continue" in the final part of an iteration now returns to the surrounding loop.
    deferred=replace(deferred,'                continue\n','                return\n')
    cold=pre+'def replace_one(s, sentences):\n    '+repr(ast.get_docstring(ast.parse(implementation).body[0],clean=False))+'''
    from .evidence34 import replace_one as impl
    return impl(s, sentences)
_QUANTITIES = '''+more+'''def _continue_direct65(answer, document):
    from .evidence34 import _continue_direct65 as impl
    return impl(answer, document)
def _residual65(document,parts,copied,spans):
    actual = '''+actual+masked+'''    def process(a,b,s):
        numbers = ['''+deferred+'''    return process
'''
    # All seven alternatives of the signed NOTICE have one of these necessary prefixes.
    # This guard only excludes definite misses. The original regex resolves all positives.
    find=replace(find,'        if s in document or NOTICE.search(s):\n            continue\n',
        '        if s in document:continue\n'
        '        if re.search('+repr(PREFILTER)+',s,re.I):\n'
        '            from .lean_terms65 import NOTICE\n'
        '            if NOTICE.search(s):continue\n')
    hot=implementation+'''def _phrases65(answer, document):
    from .feat65 import _bound65
    frame=_bound65(answer,document)
    if frame is not None and frame.terms65 is not None:
        return frame.terms65
    parts = claims(answer)
    frames = {}
'''+prepare+'''    values=parts,frames,copied
    if frame is not None:frame.terms65=values
    return values
def _continue_direct65(answer, document):
'''+initial+'''    parts,frames,copied=_phrases65(answer,document)
    spans = []
    late = None
    exact = 0
'''+find+'''        if late is None:
            from .lean_terms65 import _residual65
            late=_residual65(document,parts,copied,spans)
        late(a,b,s)
    if copied+exact==len(parts) and parts:
'''+finish
    return hot,cold
def transform(raw,term):
    s=raw.decode()
    text=term.decode()
    helper,cold=source_terms(text)
    left,suffix=divide(s,'def replace_one(')
    _,right=divide(suffix,'def same_quantity(')
    s=left+helper+'def same_quantity('+right
    s=replace(s,'    from .lean_terms65 import _continue_direct65\n','')
    # Only evaluate the same cheap, original preconditions before opening lean_terms65.
    guard=next(t for t in text.splitlines() if t.startswith('    if len(answer)>200 or len(document)>420 or not DIGIT.search(answer):'))
    digit=next(t for t in text.splitlines() if t.startswith('DIGIT = re.compile('))
    regex=digit[len('DIGIT = re.compile('):-1]
    s=replace(s,'    from .lean_terms65 import same_quantity as _impl65',
              guard.replace('DIGIT.search(answer)','re.search('+regex+',answer)')+'\n'
              '        return False\n    from .lean_terms65 import same_quantity as _impl65')
    pattern=next(t for t in s.splitlines() if t.startswith('CLAIM = re.compile('))
    s=replace(s,pattern,'@lru_cache(maxsize=1)\ndef _claim65():\n    return '+pattern[8:])
    s=replace(s,'for m in CLAIM.finditer(answer):','for m in _claim65().finditer(answer):')
    s=replace(s,'def __getattr__(name):',"def __getattr__(name):\n    if name=='CLAIM':return _claim65()")
    s=replace(s,"set(globals()) | {'json'","set(globals()) | {'CLAIM','json'")
    return s.encode(),cold.encode()
def definitions(raw):
    return {n.name:n for n in ast.parse(raw).body if isinstance(n,(ast.FunctionDef,ast.ClassDef))}
def interface(old,new,changed):
    before=definitions(old)
    now=definitions(new)
    for name,fn in before.items():
        need(name in now,'definition '+name)
        if isinstance(fn,ast.FunctionDef):
            need(ast.dump(fn.args)==ast.dump(now[name].args) and
                 ast.get_docstring(fn,clean=False)==ast.get_docstring(now[name],clean=False),
                 'interface '+name)
        if name not in changed:need(ast.dump(fn)==ast.dump(now[name]),'function '+name)
def apply(files,meta):
    proof=registered()
    line=checked(files,meta)
    ev,term=transform(files[EV],files[TERMS])
    frame=change_frame(files[FRAME])
    need(ev.count(line)==1 and line in ev.splitlines() and
         literal(ev,'_FAST_PARAMS')==literal(files[EV],'_FAST_PARAMS'),'parameter preservation')
    interface(files[EV],ev,{'claims','replace_one','same_quantity','direct','__getattr__','__dir__'})
    interface(files[TERMS],term,{'replace_one','_continue_direct65'})
    interface(files[FRAME],frame,{'_Frame65','alignment_scope'})
    need(ast.dump(definitions(ev)['replace_one'])==ast.dump(definitions(files[TERMS])['replace_one']),'literal substitution')
    replacement={EV:ev,TERMS:term,FRAME:frame}
    for k,v in replacement.items():
        ast.parse(v,filename=k,feature_version=(3,10))
        compile(v,k,'exec',dont_inherit=True,optimize=0)
    out={**files,**replacement}
    need(set(out)==set(files) and {k for k in out if out[k]!=files[k]}==set(CHANGED),'delta')
    proof.update(adapter=H(out[RULE]),literal=H(line),changes={
        k:dict(before=H(files[k]),after=H(out[k])) for k in CHANGED})
    return out,dict(meta,route=PRIOR+'+lean3',lean3=proof)
