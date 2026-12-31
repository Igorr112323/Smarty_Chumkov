"""Offline release-only verification and gate arithmetic. No new data roles here."""
from freeze65 import *
from fractions import Fraction as Exact
import re
F=U.parents[1]
OPEN=Q65/'open'
PIN='d9d07c89aa3f038d45a951d6b59aef74a96e13a68c8ecba4aa06347e76a365cc'
DEMO=('i8a','ac0527e52b10b9ca088a89a317042fffc708951a4c3f18a76f96a67fdc497cab')
def checked(path,h):
    assert path.resolve()==path and path.is_file() and not path.is_symlink() and sha(path)==h
    return read(path)
def verify_header(entry):
    base=checked(OPEN/'registration.json',PIN)
    assert base['plan']==sha(OPEN/'plan.md') and base['qualification']==REG65
    assert base['technical_only'] and not base['public_permission'] and not base['authorization']
    m=checked(OPEN/'fields/registration.json','dee6c8e9b9382b07c502f1e712746ea673f68ff53f19d532375de19a3fe60167')
    assert m['prior']==sha(OPEN/'entry.json') and m['plan']==sha(OPEN/'fields/plan.md')
    assert m['prior_child']==sha(U/'shipchild65.py') and m['historical_executor']==sha(V/'code/funcworker63.py')
    signed=checked(OPEN/'fields/entry.json',entry)
    assert signed['fields']==sha(OPEN/'fields/registration.json')
    assert signed['registration']==PIN and not signed['authorization']
    for n,h in dict(base['pins'],**signed['programs']).items():
        p=F/n
        assert p.resolve()==p and F in p.parents and sha(p)==h,n
    assert sha(Path(__file__))==signed['programs']['work/w65/bindpublic65b.py']
    assert sys.version.split()[0]=='3.12.14' and sys.dont_write_bytecode
    examined()
    return signed
def check_bound(key):
    rec=checked(Q65/'release.json',key)
    reg=checked(Q65/'entry.json',rec['entry'])
    assert rec['schema']=='release65-v1' and rec['program']==reg['program']==sha(Q65.parent/'freeze65.py')
    assert reg['registration']==rec['registration']==REG65
    assert digest_files(reg['programs'])==reg['programs']
    tag,pack,exe,e,transfer,t,synthetic,comp,ind=reg['args']
    box,r,proof=portable(tag,pack)
    assert rec['artifact']==pack and rec['independent']==ind and rec['closed']==comp
    assert r['zip']==rec['zip_sha256']==reg['zip'] and rec['receipt_sha256']==sha(box/'receipt.json')
    assert rec['folder']==box.relative_to(U).as_posix() and rec['recipe']==r['recipe']
    assert rec['method']=='rule53-vessel-2' and rec['deployed']==native(box,exe,e,r)
    assert rec['decision']==r['recipe']['history'] and rec['lock']==sha(U/'vessel/lock.json')
    assert rec['transfer']==t and rec['synthetic']==synthetic
    art=evidence(transfer,t,pack,synthetic,proof)
    assert rec['technical_comparisons']==art['comparisons']
    run=checked(U/'vessel/a1/complete.json',comp)
    assert run['selection']==rec['decision'] and run['train_only']
    assert checked(U/'deliveryaudit'/('vessel-a1-'+comp[:12]+'-pinned.json'),ind)['result']=='verified_aggregates'
    votes=grade(run['methods'])
    assert votes==rec['training_cutoffs'] and rec['training_criterion_met'] and len(votes)==4
    for name,g in votes.items():
        m,s=name.split('/');v=run['methods'][m][s+'.T']['total']
        assert len(v)==25 and v[8]+v[10]==213 and v[13]+v[15]==13338
        assert 500*v[8]>93*(2*v[8]+v[9]+v[10]) and 5*v[13]<=2*(v[13]+v[15])
        assert Exact(g['iou'])==Exact(2*v[8],2*v[8]+v[9]+v[10]) and g['meets']
    for k in ('external_permission','official_val','official_m7','held','ci','acceptance'):assert rec[k] is False
    return box,r,votes
def qualify(mode,entry,key):
    signed=verify_header(entry)
    if mode=='demo':
        assert key=='fiction'
        stage,_=pinned('shift')
        assert stage['fixed']==720
        tag,signature=DEMO
        where=U/'package/integrated'/tag
        r=checked(where/'complete.json',signature)['receipt']
        box=where/'copy-1'
        assert sha(box/'receipt.json')=='3e3637f10e368cd7ff7015c656a8bfc6ba62ea8e69d2343fbb43fbc94c538927' and r==read(box/'receipt.json')
        votes=None
    else:
        assert mode=='bind' and re.fullmatch('[a-f0-9]{64}',key)
        box,r,votes=check_bound(key)
    w,info=get_weights('full',{})
    base=verified.inputs(box,r['recipe'],w,info)
    assert r['recipe']['fold']=='full' and r['recipe']['model']=='7427c6aac0806cb620114cbe2f7f23b3c9789a91f73edb21dc06400bc32ff0e1'
    assert sha(box/'spanver-0.2.3+rule53.zip')==r['zip'] and sha(box/'members.json')==r['members']
    assert sha(box/'base/fast.json')==r['recipe']['fast']==base['fast']
    assert sha(box/'base/OOF-SHA256.txt')==base['manifest'] and sha(box/'expanded/SHA256SUMS.txt')==r['manifest']
    xyz=dict(utc=now(),entry=entry,registration=PIN,authorization=False,mode=mode,decision=key,
        folder=box.relative_to(U).as_posix(),votes=votes,python=ABI65,method=r['recipe']['method'],
        zip=r['zip'],receipt=sha(box/'receipt.json'),base=base,approved=r['approved'],program=sha(Path(__file__)))
    assert verify_header(entry)==signed
    p=OPEN/'fields'/(mode+'-package.json')
    print('Bound',mode,once(p,xyz),now(),flush=True)
if __name__=='__main__':qualify(*sys.argv[1:])
