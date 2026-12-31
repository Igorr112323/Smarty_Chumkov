"""Compare the two R45 XGO-5 archives and the technology and release A-fold runs.
Read-only. Never opens examples, validation or protected objects.
"""
from qpaths64 import *
import sealinputs64 as inp
import seal64
import release_evidence45 as ev

def check(tag,sha256):
    assert tag=='officialgo01' and re.fullmatch('[0-9a-f]{64}',sha256)
    assert sha(D/'seal64.py')=='ba162ff1fdeaca73b505779a74e1989efb6a4eb1d8fb3da3f2e6f4bc5f6c7ff3'
    assert sha(D/'portable'/tag/'complete.json')==sha256
    s={'generation':'R45','portable':tag,'fold_summary':sha256,
       'zip':'XGO-5-zip-01','zip_summary':'a58da585ed48180c453b0df6e8e00e4a4fa37ac98ae9ef276733ff38da06ac47'}
    p={}
    n='XGO-5'
    initial=inp.portable(p,n,'comparison','techgo03',True)
    active=inp.portable(p,n,'comparison',tag,False)
    folder,archive=ev.zip_stage(p,active,s)
    assert active['zip_sha256']=='2555fc48e18b71ab819da3d9bb6162b829fa06a3e46830d820f359a05e4d9ade'
    assert active['release_technical']==initial['zip_sha256']
    seal64.soundness(p,n,active,s)
    inp.recheck(p)
    print(json.dumps(dict(proof=digest(p),files=len(p),deployment=False,source=s,
                      release={k:v for k,v in active.items() if k!='fold_weights'}),sort_keys=True))
if __name__=='__main__':check(*sys.argv[1:])
