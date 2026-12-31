"""Check the XGN result schema with the actual review readers, without a review round."""
from pathlib import Path
import os,sys,collections
D=Path(__file__).resolve().parent;W=D.parent
assert __debug__ and sys.dont_write_bytecode and Path.cwd()==D and D==Path('F:/Smarty_Chumkov_work/work/w64/xgn')
assert Path(os.environ['TMP']).resolve().is_relative_to(D)
def offline(event,args):
    if event in ('socket.connect','socket.bind','socket.getaddrinfo','os.system'):raise PermissionError('XGN comparison offline')
    if event=='open' and not isinstance(args[0],int) and args[2]&(os.O_WRONLY|os.O_RDWR|os.O_TRUNC|os.O_CREAT|os.O_APPEND):
        p=Path(os.fsdecode(args[0])).resolve()
        if os.fsdecode(args[0]).casefold()!=os.devnull.casefold() and not p.is_relative_to(D):raise PermissionError('XGN scope')
sys.addaudithook(offline)

import hashlib,json
PIN={"../review/allnext64.py":"1e22ffb0ad004b7d3524c8a1c574ce98ca510a154b7f26f57f80ef5f98e718cd","../review/standing64.py":"1181c972ab6c38b0fe71a8a7297aeb3908d167122aeb8b6b1bba78d0f1f70580","../review/all64.py":"d9a38ca3225f5230f24df19527b7e780f79ff3926ac267b9eb7343cb2c57a57c","../review/interval64.py":"0f1eab35e74db85027a82f0da222a989bd768fa8df497edc271934fa9cd00293","../edits/admit.py":"2ac3c38b0c62fe0183db0eef0806dfead6188044db2e251a5d7173b0cb86510e"}
def checksum(p):return hashlib.sha256((D/p).read_bytes()).hexdigest()
for p,h in PIN.items():assert checksum(p)==h
assert checksum('start.json')=='53a8e9e4a92e7ca185fa955c63fa706f53b3d8076589be30e2bf4cdc9cb3d004'
sys.path[:0]=[str(W/'review'),str(W/'edits'),str(W)]
import allnext64 as allnext,standing64 as standing,admit
from flow64 import read,digest,sha,write_json
for module,where in [(allnext,'review/allnext64.py'),(standing,'review/standing64.py'),(admit,'edits/admit.py')]:
    assert Path(module.__file__).resolve()==W/where
def main():
    family=D.name
    assert family=='xgn' and family.isalpha() and family.startswith('x')
    lock=read(D/'lock.json')
    keys={str(i) for i in lock['frozen']}|{'nested_M','nested_S'}
    ids={str(i) for i in lock['eligible']}
    assert ids==set(map(str,allnext.eligible(family)))
    coded={};n=0;clips=0
    for name,kind,coordinates,statistics in allnext.variants(family):
        assert name.startswith('XGN-') and name[4:] in keys
        assert kind==('fixed' if name[4:] in ids else 'nested' if name[4:].startswith('nested_') else 'diagnostic')
        coded[name]=dict(kind=kind,scopes=statistics)
        for scope,values in coordinates.items():
            assert scope in ('gkf.C','gkf.T','v7.C','v7.T') and len(values)==551
            assert digest(values)==statistics[scope]['coords'] and len(statistics[scope]['folds'])==5
            for spans in values:
                n+=1
                for k,(x,y) in enumerate(spans):
                    assert isinstance(x,int) and isinstance(y,int) and 0<=x<=y
                    if k:assert spans[k-1][1]<x
                    clips+=1
    assert len(coded)==len(keys)
    package=standing.checked(family,coded)
    assert set(package['models'])=={'XGN-'+j for j in ids}
    assert package['matched_per_version']==n
    # Only the input contract of admission is checked. Do not generate admission files here.
    names=('results.json','local/coords.json','complete.json','training.json','lock.json')
    checks={p:admit.sha(D/p) for p in names}
    assert checks['local/coords.json']==admit.read(D/'results.json')['local_coords']
    tiers=collections.Counter(meta['kind'] for meta in coded.values())
    proof=dict(source=sha(Path(__file__)),readers=PIN,standing=package,admission_input=checks,
              imported_readers=True,admission_ran=False,review_ran=False,methods=tiers,intervals=clips,entries=n,
              summary=checksum('summary.json'),thresholds=checksum('thresholds.csv'),status=checksum('STATUS.md'))
    print('Review schema',dict(tiers),n,write_json(D/'integration.json',proof))
if __name__=='__main__':main()
