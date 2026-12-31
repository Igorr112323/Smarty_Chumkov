"""Preliminary, reversible XGJ-799 parameter extraction. No predictions or dataset access."""
from pathlib import Path
import sys,os
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'qualification'))
from qpaths64 import *
import qfold33 as parent
FIXED={
 "transport799/plan.md": "9b75ce6ddff3acc6ff29fe81db07277cd711861b76c1cc5eecba34a97cc169e5",
 "transport799/registration.json": "895a03b03c2778d708e7e0d736b6c4d6c228e016a13f5a9fbc6f7e40c10d2faf",
 "qualification/qfold33.py": "1c021c8f1c0ac8e0f6a7c72cdba2eb433a23e5256742c30ccafcea5c8726ff7b",
 "qualification/port33/projections.json": "891300bb586ee4ab71c00edbac950cf4c9706e2a0f04ace12bf45844c34ef385",
 "xgj/fitxgj.py": "d897d1eb2a7efe2031b95b2ac199216d556e9519a2cf5db47d0a8b8c0d80dff2",
 "xgj/checkxgj.py": "496ca0fd1cc84d2307688cf294fd5b07cff0c035e2a87ee1025d43b3ef38f3a5",
 "xgj/observe.py": "3036354b4aea00fb1a5f7a51264ee11cf14356543497cef7298d9b0a70132d41",
 "xgj/xgj64.py": "c909ead128fee325988e0a5d218dce4284187687ec33bcacc810a44ab4d11611",
 "xgj/models/full.json": "eade9006b776cf79166ac628b38094ae12893de008c52dc06826edd30d3b7ad6",
 "xgj/models/XGJ-799.json": "c939c0be958239af07027a1ee05df6621a06a25ec84ca74b78cc1ecdb99e47c5",
 "xgj/start.json": "ac351dd41962e0d0a86d488cf73fbe84b123ab3105ec71f9cd8049d21ba6f52a",
 "xgj/lock.json": "945502e4bc046a69eeeb1788c0bd8fa39f3c244686eb8b25b7d7c0f79502031e",
 "xgj/training.json": "f3ccbca2f401028725b0bdb3c0c5714673d8baeb2b4a72721a27ce07d67150b3",
 "xgj/isolation.json": "131520b0baab50db07beb08ee3c173fe22dc85f163ffb0e627947aa302ca5039",
 "xgj/auxiliary.json": "91ad556a5fde818efaee7ee76898c305af3c6fcce83d837ccbe5f70db1887bda",
 "xgj/results.json": "b166c6846f13b3722c8672524cf2e92b0d0c0ce2f6aad71793c3ffe1e894e3f8",
 "xgj/full.json": "7a1e8d222da3a87e8987a66ee9f68a3736f46127dcf5ec9920709fa99041b32f",
 "xgj/menu.json": "5f4e991da49ba58af1fcdd0e3cf7fdcf99eec0a9b884ebbb527a1a7d38be1c5e",
 "xgj/registration.json": "4e0fb56b02e866cbcb1a476d92f64dc1608f91a1a1ef67c76ce2fe5607f00bff",
 "xgj/core/spanver/coding64.py": "398801419d29c4ad25a3f475c6e74c4c5f7ea0e8cdeab4359156c850d520f091",
 "xgj/core/spanver/cost64.py": "d19441c78c6d23c0e061271f53bfcb316df704b7ad6cc09c17bf9b4d06ab3b28",
 "xgj/core/spanver/dual64.py": "c376d4da8f78875ded3b9834613e3cc31bf631b2f280258872cce3d4bc5e4175",
 "xgj/core/spanver/entry63.py": "df8664e0a535644f78a84ef103f3b9bc32e7fbe43d77676cd0d84d50a1159f10",
 "xgj/core/spanver/locate.py": "77dfef4cf288de2f91c9ad3cc3b46121af4f86250753a235f7df728ea0d77df6",
 "xgj/core/spanver/module.py": "ae0d12f80a2d6aaef2d7000a11d6b3a7e06b009123cf6e91956b3f1c7366857c",
 "xgj/core/spanver/motifs64.py": "28a7aba1b97f32d150401ce85f65f6c397d7676a782d70c665c3257b1a5066d2",
 "xgj/core/spanver/proof64.py": "824db043f64c50e2279589048603d261c490cfdf6fd653404c9fb3ac26cd206e",
 "xgj/core/spanver/sem64.py": "561e6d5dffc3c0f56bbad70c8adca43ae469f6a8f2c0e99e4089d809afb2a24b",
 "xgj/core/spanver/types.py": "abdc68e07cbc79a2f524bf6f9142bae15544a6d43c57a8549145662e5e4b0c0a",
 "xgj/core/spanver/xga64.py": "06c2746f52aeaf9f76f4377edef66f44bbb1e154d2f85917f50ca70db1d435b6",
 "xgj/core/spanver/xgd64.py": "22a45d85537816d3d305756664d807716d5d86b3272fad9fb2fabf1f6082776f",
 "xgj/core/spanver/xgj64.py": "c909ead128fee325988e0a5d218dce4284187687ec33bcacc810a44ab4d11611",
 "xgj/core/spanver/xm64.py": "1d070124297f760457dcdb43ba091dafa55bd62439791dcc3e823903731b850c",
 "xgj/core/spanver/xp64.py": "6b5dfc690aa8092633663f721729749b18d1dd1966e16733773ceea3e95fa4df",
 "xgj/core/spanver/xx64.py": "dfe0071c8d33ba317acaa3131f626a0bbff817c605bf35a16e1d1f1965c28b90",
 "xgj/core/spanver/xz64.py": "7a99076894ec0d186b4ab3c953446d665eb7eee358ce5683912bdd2090b6ae85",
 "xgj/core/spanver/__init__.py": "e364931a8afff672985ee99f795e6d8b20ff33c55d71d757ec211ec6689b3c19"
}
TAG='XGJ-799'
RECIPE=[1,2,1,1,2,0]
FAM=W/'xgj'
assert HERE==W/'transport799' and __debug__
bytehash=parent.bytehash
def check_pins():
    parent.check_pins()
    for n,h in FIXED.items():assert sha(safe_file(W/n))==h,n
    assert read(HERE/'registration.json')['plan']==FIXED['transport799/plan.md']
    lock=read(FAM/'lock.json')
    assert lock['chosen']['M']==799 and lock['training']==FIXED['xgj/training.json']
    assert lock['start']==FIXED['xgj/start.json'] and read(FAM/'menu.json')['menu'][799]==RECIPE
    assert read(FAM/'full.json')['models'][TAG]==FIXED['xgj/models/XGJ-799.json']
    assert read(FAM/'results.json')['lock']==FIXED['xgj/lock.json']
    for path,h in read(FAM/'start.json')['inputs'].items():assert sha(safe_file(W/path))==h
def project(source,tag):
    assert source['recipe']==RECIPE
    orig,received=parent.trained('xgj',tag)
    assert bytehash(source)==bytehash(dict(orig,recipe=RECIPE))
    prior,proof=parent.trained('xgd',tag)
    assert received['details']['sha_xz']==proof['sha256'] and received['n']==proof['n']
    assert proof['fit_rows']==received['fit_rows']
    assert set(orig)==set(prior)|{'tables','letters'}
    assert bytehash({k:v for k,v in orig.items() if k not in ('letters','tables')})==proof['sha256']
    assert len(orig['tables'])==2 and all(len(v)==4096 for v in orig['tables'])
    for values,a,b in zip(orig['tables'],[0,-64],[31,64],strict=True):
        assert all(type(t)is int and a<=t<=b for t in values)
    assert len(orig['letters'])==3
    for (mu,scale,coefs),width in zip(orig['letters'],[16,16,32],strict=True):
        assert len(coefs)==3 and all(len(u)==width and all(type(t)is int for t in u) for u in (mu,scale,*coefs))
    recipe=parent.RECIPES['XGD-523']
    base,skip=parent.projected(dict(prior,recipe=recipe),'XGD-523',tag)
    skip.update({'letters.'+str(i):digest(t) for i,t in enumerate(orig['letters'][:2])})
    a,b,rows=orig['letters'][2]
    skip.update({'letters.2.J':digest(rows[2])})
    active=dict(base,recipe=RECIPE,tables=orig['tables'],letters=[a,b,rows[:2]])
    assert bytehash(dict({k:v for k,v in active.items() if k not in ('letters','tables')},recipe=recipe))==bytehash(base)
    x,y,p=active['letters']
    restore=dict(prior,tables=active['tables'],letters=orig['letters'][:2]+[[x,y,[*p,rows[2]]]],recipe=active['recipe'])
    assert bytehash(restore)==bytehash(source)
    return active,skip
def main():
    assert sys.argv[1:]==['project']
    check_pins()
    rows={}
    for tag in [None]+[s+str(k) for s in ('v7','gkf') for k in range(5)]:
        key=tag or 'full'
        p=FAM/'models'/((tag or TAG)+'.json')
        orig=read(p)
        if tag:orig['recipe']=RECIPE
        active,omit=project(orig,tag)
        dest=HERE/'active'/(key+'.json')
        h=write_json(dest,active)
        assert h==bytehash(active)
        rows[key]=dict(source=sha(p),full=bytehash(orig),active=h,no_lf=digest(active),parent=sha(W/'xgd/models'/(key+'.json')),
             tables=digest(active['tables']),letters=digest(active['letters']),omitted=omit,bytes=dest.stat().st_size,packed=len(zlib.compress(dest.read_bytes(),9)))
    assert len(rows)==11 and len({v['letters'] for v in rows.values()})==11
    out=write_json(HERE/'projections.json',dict(pins=FIXED,script=sha(Path(__file__)),source=TAG,rows=rows,protocol_version='1.0.0'))
    print('XGJ reversible projections',len(rows),out)
    print({k:v for k,v in rows['full'].items() if k!='omitted'})
if __name__=='__main__':main()
