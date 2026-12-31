"""Numerical integration test on XGL only. No corpus and no new ranking."""
from pathlib import Path
import os,sys
A=Path(__file__).resolve().parent
D=A.parent;W=D.parent
assert D==Path('F:/Smarty_Chumkov_work/work/w64/xgl') and sys.dont_write_bytecode and __debug__
assert Path(os.environ['WORK64'])==W
sys.path[:0]=[str(W/'review'),str(W)]
from flow64 import sha,read,digest,write_json
import allnext64 as reader,standing64 as order
def run():
    signatures={'review/allnext64.py':'1e22ffb0ad004b7d3524c8a1c574ce98ca510a154b7f26f57f80ef5f98e718cd',
                'review/standing64.py':'1181c972ab6c38b0fe71a8a7297aeb3908d167122aeb8b6b1bba78d0f1f70580'}
    for f,h in signatures.items():assert sha(W/f)==h==read(D/'start.json')['inputs'][f]
    assert read(D/'audit/verified.json')['receipts']['complete']==sha(D/'complete.json')
    views={};checked=0;measurements=0
    for name,tier,coords,metrics in reader.variants('xgl'):
        assert name not in views
        for key,items in coords.items():
            assert digest(items)==metrics[key]['coords'] and len(items)==551
            checked+=len(items)
            for v in metrics[key]['folds']+[metrics[key]['total']]:
                reader.checks(v)
                measurements+=1
        views[name]=dict(kind=tier,scopes=metrics)
    fields=order.checked('xgl',views)
    assert set(fields['models'])=={n for n,t in views.items() if t['kind']=='fixed'}
    counts={kind:sum(v['kind']==kind for v in views.values()) for kind in ('fixed','nested','diagnostic')}
    assert counts['nested']==2 and fields['matched_per_version']==checked
    result=dict(readers=signatures,complete=sha(D/'complete.json'),independent=sha(D/'audit/verified.json'),
                checked=checked,aggregates=measurements,support=fields,kinds=counts)
    h=write_json(A/'review.json',result)
    print('XGL registered reviewer compatibility',checked,measurements,counts,h)
if __name__=='__main__':run()
