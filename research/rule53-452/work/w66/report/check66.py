"""Only historical C, no raw cases, no analysis of the frozen T."""
from pathlib import Path
import hashlib,sys,json
B=Path(__file__).resolve().parent
assert B==Path('F:/Smarty_Chumkov_work/work/w66/report')
def check(p,h):
    assert p.resolve()==p and p.stat().st_nlink==1 and hashlib.sha256(p.read_bytes()).hexdigest()==h
    return p
check(B/'ledger66.py','ba39a5784edbf0adb910844d386d919ccdce361587e0fa9e63d6f8a17073b21b')
sys.path.insert(0,str(B))
import ledger66 as view
assert Path(view.__file__)==B/'ledger66.py'
source=check(B.parents[1]/'w65/vessel/a1/complete.json','bc6c384e6d225209fce4acdf3fbfcaab6596170c021df60345a02b5c169518bc')
established=view.get(B.parent/'reference/C/complete.json',view.RC)
old=json.loads(source.read_bytes())['methods']
cases=[]
for s in view.SCHEMES:
    for name,code in [('rule53','ref61-rule53'),('rule53-vessel-2','rule53-vessel-2')]:
        block=old[name][s+'.C']
        assert view.hash_bytes(view.encode(block))==established['verified'][s][code]
        for k,report in view.expand(block):
            v=report['total']
            row=view.detail(v,report['pairs'],report)
            summary=list(view.targets(v,{}))
            assert len(summary)==14 and len(list(view.axes(v,{})))==6
            assert row['D']==sum(x['passed'] for x in summary if x['criterion'].startswith('D'))
            assert row['M']==sum(x['passed'] for x in summary if x['criterion'].startswith('M'))
            cases.append(row)
print('Historical calibration blocks',len(cases),'vectors',len(cases)*25,'thresholds',len(cases)*14)
