"""Pure consolidation before speed runs. All inputs from existing local receipts."""
import json,hashlib,sys,re
from pathlib import Path
p=Path(__file__).resolve().parent
assert p==Path('F:/Smarty_Chumkov_work/work/w66/report') and __debug__ and sys.flags.no_site and sys.flags.isolated
def digest(f):return hashlib.sha256(f.read_bytes()).hexdigest()
n,sig,*codes=sys.argv[1:]
source=p/('qualify'+n+'.py')
assert digest(source)=={'66':'adbe8ba609217c02b5858ce440a2cb23825784d1f8e5227912ec30614db396d6',
'452':'fde1033b38596b91c471e528135996b5e07a2537d62061ef3c66275ee072be56'}[n]
d={'__file__':str(source),'__name__':'qualified'}
exec(compile(source.read_bytes(),str(source),'exec'),d)
q,r,native,paths=d['release'](sig,'ok')
assert paths.pop('timing').endswith('complete.json') and len(paths)==13
dig=dict(zip(paths,[sig,q['complete'],q['proof'],*codes],strict=True))
doc={k:d['obj'](d['A']/v,dig[k])for k,v in paths.items()}
assert q==doc['approval'] and native==doc['native']
pkg=d['package'](doc,dig,paths)
flags=d['rehearsed'](dig,doc,paths)
cal=d['mixture'](doc['mixtures'])
assert len(pkg['clients'])==11 and len(flags['author_counts'])==60 and len(cal)==24
print(q['method'],'checked',len(pkg['checks']))
for test in pkg['checks']:print(test['item'],test['ok'],test['detail'])
