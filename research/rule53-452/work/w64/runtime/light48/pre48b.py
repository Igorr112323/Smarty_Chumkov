"""Exercise a subset of source files for integration before the final E2 overlay is known."""
from pathlib import Path
import json,sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import limits48 as s
from limits48 import e,b
import integrate48
def represented(usage,root):
    initial=s.baseline()
    hot=integrate48.linked(initial)
    names=(s.MODEL,s.TABLE,'spanver/share_calibration.json',*(k for k in initial[1]if k.endswith('.py')and k not in hot))
    data={**hot,**{k:initial[1][k]for k in names}}
    offers={}
    for kind in ('cache','source'):
        offers[kind]=HERE/root/kind
        for k,x in data.items():
            if k in s.audit.CACHES and kind=='source':continue
            e.write(root+kind+'/'+k,x)
    results={}
    for ver,cmd in b.CPYTHONS.items():
        digest=None
        results[ver]={}
        for label,kind,app in [('old','cache',e.ROOT/'app'),('new','cache',offers['cache']),('new','source',offers['source'])]:
            row=json.loads(s.worker([str(cmd),'-I','-B','-S','-X','utf8',str(HERE/'trace48a.py'),str(app),ver,kind,label],b''))
            e.write(root+label+'-'+kind+'-'+ver+'.json',b.receipt(row))
            if digest is None:digest=row['stable']
            assert digest==row['stable'],[i for i,(a,c)in enumerate(zip(digest,row['stable']))if a!=c]
            del row['stable']
            results[ver][label+'-'+kind]=row
            print(ver,kind,label,row['cases'],row['long'],row['compiler'],row['digest'][:16],flush=True)
    e.write(root+'result.json',b.receipt(dict(reports=results,job=usage(),program=b.shafile(HERE/'trace48a.py'))))
if __name__=='__main__':
    usage=s.task_limits()
    tag=sys.argv[1]
    assert __debug__ and tag.isalnum()
    root='preflight/'+tag+'/'
    assert not (HERE/root).exists()
    try:represented(usage,root)
    except Exception:
        import traceback
        e.write(root+'failure.txt',traceback.format_exc().encode('utf8'))
        raise
