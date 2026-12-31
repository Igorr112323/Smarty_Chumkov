"""Serialize the fixed expectations without importing any evaluated code."""
from pathlib import Path
import ast
import os
import hashlib
import json
import sys
ROOT=Path(__file__).resolve().parent
assert ROOT == Path('F:/Smarty_Chumkov_work/work/w65/facts/r3')
assert Path(os.environ['TEMP']).resolve() == ROOT/'scratch'
assert sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode and sys.flags.utf8_mode and not sys.flags.optimize
assert sys.version.split()[0] in ('3.10.11','3.12.14')
def fixed(path,checksum):
    b=(ROOT.parent/path).read_bytes()
    assert hashlib.sha256(b).hexdigest()==checksum
    return b
src=fixed('examples.py','f9a08966e8f251560f01d69a78398b711ce3688465e7798086667a3ea567732a')
aux=fixed('r2/extra.py','c64163e8b49cfe56e0b25a47c5af08bc11edab63dd66f9b17ae630e5f9bbc7e5')
fixed('check.py','673d9d85adb514451c1c1bf20b047dd6be8aac6ecb51c94f6466e88c036f1117')
legacy={'__name__':'legacy_authored'}
exec(compile(src,'examples.py','exec'),legacy)
parse=legacy['parse']
single,=[n for n in ast.parse(aux).body if isinstance(n,ast.FunctionDef) and n.name=='examples']
exec(compile(ast.Module(body=[single],type_ignores=[]),'r2/extra.py','exec'),legacy)
groups={'original':[],'additional':[],'new':[],'conflict':[]}
for name,marked,doc,unsure in legacy['cases']():
    ans,expected=parse(marked)
    groups['original'].append((name,ans,doc,None if unsure else expected))
for fixture in legacy['examples']():
    groups['additional'].append(fixture)
assert list(map(len,groups.values()))[:2]==[461,232]
sys.path.insert(0,str(ROOT))
import newcases as ex
for name,ans,doc,want in ex.rows():
    if want=='parse':
        ans,want=parse(ans)
        assert want
    groups['new'].append((name,ans,doc,want))
for fixture in ex.conflicts():
    groups['conflict'].append(fixture)
for suite,rows in groups.items():
    print(suite,len(rows))
    for key,a,d,w in rows:
        if suite=='conflict':
            assert type(w) is bool
        elif w is not None:
            assert type(w) is tuple
            prev=-1
            for l,r,t in w:
                assert prev<l<=r<len(a) and a[l:r+1].strip()==a[l:r+1]
                prev=r
assert not any('facts65' in m for m in sys.modules)
raw=json.dumps(groups,ensure_ascii=False,separators=(',',':')).encode('utf8')+b'\n'
with (ROOT/'oracle.json').open('xb')as f:
    f.write(raw)
print('oracle',len(raw),hashlib.sha256(raw).hexdigest())
