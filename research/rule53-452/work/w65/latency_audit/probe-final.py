from pathlib import Path
from hashlib import sha256
import sys, json, zlib, math, types
assert sys.flags.isolated and sys.flags.dont_write_bytecode and sys.flags.no_site
here=Path.cwd()
assert here==Path('F:/Smarty_Chumkov_work/work/w65/latency_audit')
def data(tag,h):
    b=(here/tag/'values.zlib').read_bytes()
    assert sha256(b).hexdigest()==h
    return json.loads(zlib.decompress(b))['diagnostic']
old=data('abi310a','55ab11c5544f7108eadbf1313786c1ee8ca3a209e7d1d1e135a98350219abdde')
new=data('abi312a','b4e067bae5003a73b358754be227aa5e8ec6e7a52ca3fc8cc28d1308b1b7aac0')
assert sha256((here/'check.py').read_bytes()).hexdigest()=='5a99248d772660ffdc786fd0e81d2cb419325a11d2edcdf666996eb265f7063d'
import ast,random
tree=ast.parse((here/'check.py').read_bytes())
unit=ast.Module(body=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='pairset'],type_ignores=[])
exec(compile(unit,'pairset.py','exec'))
src=here/'cp310a/src'
assert sha256((src/'spanver/literal.py').read_bytes()).hexdigest()=='4bc5cfd73cee27f218570c9e115e6f5eaa24f57727fb8d1ab0d2371d95d3e8ab'
sys.path.insert(0,str(src))
from spanver import literal
assert len(literal.fast_vector([0]*100))==39
tail=[n for n in ast.walk(ast.parse((src/'spanver/literal.py').read_bytes())) if isinstance(n,ast.Call) and ast.unparse(n.func)=='vec.extend']
assert len(tail)==1 and ast.unparse(tail[0].args[0].elts[41-39])=='math.log1p(group[77])'
inputs=[]
for (a,d),x,y in zip(pairset(),old,new):
    assert x[1]==y[1]
    js=[j for j,(m,n) in enumerate(zip(x[0],y[0])) if m!=n]
    if not js: continue
    assert js==[41]
    g=literal.shape(a,d)[0]
    inputs.append(g[77].hex())
    assert math.log1p(g[77])==(x if sys.version_info.minor==10 else y)[0][41]
assert len(inputs)==16
print(sys.version_info[:3],len(inputs),sha256(repr(inputs).encode()).hexdigest())
