"""Active XGI-4215 projection and immutable registered source pins."""
from pathlib import Path
import sys,json
HERE=Path(__file__).resolve().parent
HOME=HERE.parent
W=HOME.parent
L33=HOME/'light33'
sys.path[:0]=[str(HERE),str(L33),str(HOME)]
import adapter as old
from project33 import b,codec64,exact_json,one,section,xp,EDITS,EDITS_SHA,TEST_SHA,sha
PLAN='d08786484e448a24f2879b15539f5ff9bdf46b89d43a317890129f4761d99e16'
assert __debug__ and b.shafile(HERE/'plan.md')==PLAN
PARENT={'plan.md':'283898d638bc49c6dc859b8ddc771bbf131eafc402ba36ca096718b8f3bcea1f',
    'plan-operations.md':'afdd270eb0b9c35eca4a003a9c108f4cb5e9da02a4f4c850d3e47f799053fef3',
    'adapter.py':'56e27acc747fbf9dfae83be4c829a7f540b1121bb560128ee870e2b7733c3b57',
    'build.py':'9a3c4f96a309c8784144b2af2f01029750b45a334eed34a4a1cc9adb65bc440a',
    **old.DEPS}
NAME={'L39':'XGI-4215'}
MODULE={'L39':'xgi64'}
RECIPE={'L39':[1,3,2,2,2,2,2]}
CORE={'L39':W/'xgi/core/spanver'}
FULL={'L39':W/'xgi/models/XGI-4215.json'}
FULL_SHA={'L39':'f11707c656acdff6353a45c155aedc7fcd063dde4f86114d0cee910c02fccc9d'}
ACTIVE_SHA={'L39':'3bd3315b877e113b49c424edb075eaf30bd5bde74b9e6dc833df4ceaa5a851ea'}
ACTIVE_NO_LF={'L39':'e1c87c8a9a0e312195ee3a3309a7c5e9e820139e157c66fd6ba1be4533e2621f'}
SRC={'L39':{**old.SRC['L34'],'xgi64.py':'fc1e784f156456e9456b7ef3862c94073b823fa42e31eed57b872a8f6bb95d93',
              'cuts64.py':'e09a23f4755d8b2bc826b4d097835a2bb20c553f97a4b97f28f1c6e0835cc97f'}}
TRANSFER=W/'xgi'
RECEIPTS={'xgi4215.py':'93969935262cbd027359ce195fe92edf2a197419b0eed097be3e26e1bbdbaf66',
    'projection-XGI-4215.json':'c37c2cfc819d6d5fc92adbcea65957ca74c90a7e955cd3a83927c824fe6cdc2c'}
SELECT=tuple(range(22))+tuple(range(40,87))
SILENT=tuple(range(22,40))+tuple(range(87,111))
def check():
    assert all(b.shafile(L33/k)==v for k,v in PARENT.items())
    old.require()
    assert all(b.shafile(TRANSFER/k)==v for k,v in RECEIPTS.items())
    for mode in NAME:
        assert b.shafile(FULL[mode])==FULL_SHA[mode]
        assert {p.name:b.shafile(p)for p in CORE[mode].glob('*.py')}==SRC[mode]
def project(mode,source):
    if mode not in NAME or type(source)is not dict or exact_json(source.get('recipe'))!=exact_json(RECIPE[mode]):
        raise ValueError('Expected XGI-4215 recipe')
    import math
    if 'joint' not in source:raise ValueError('Expected unprojected XGI model')
    parent={k:v for k,v in source.items() if k!='joint'}
    prefix=dict(parent,recipe=old.RECIPE['L33'])
    base,note=old.project('L33',prefix)
    if set(source['joint'])!={str(i) for i in range(6)}:raise ValueError('Missing XGI heads')
    head=source['joint']['3']
    if not (len(head)==3 and all(len(r)==111 and all(type(v)in(int,float) and math.isfinite(v) for v in r) for r in head)):
        raise ValueError('Bad joint head')
    if any(head[0][i]!=0 for i in SILENT):raise ValueError('Nonzero inactive center')
    kept=[[row[j]for j in SELECT]for row in head]
    rank,heads=base['locator'][1]
    mu,scale,plus,minus=base['xz'][1]
    drop=[mu,scale,minus[0]]
    upper={k:v for k,v in base.items() if k not in ('locator','xz')}
    active=dict(sorted(dict(upper,recipe=source['recipe'],drop=drop,keep=kept,xx=[rank,heads[1]]).items()))
    note.update(full=sha(source),active=sha(active),recipe=source['recipe'],head=NAME[mode],xgd_parent=sha(prefix))
    note['retained'].pop('xz.1')
    note['retained'].update(recipe=sha(source['recipe']),drop=sha(drop),keep=sha(kept),xx=sha(active['xx']))
    note['omitted'].update({'joint.'+k:sha(v) for k,v in source['joint'].items() if k!='3'})
    note['omitted'].update({'joint.3.silent':sha([[r[i]for i in SILENT]for r in head]),
        'xz.1.plus':sha(plus),'xz.1.minus[1:]':sha(minus[1:])})
    return active,note
def active(mode):
    data=b.read(FULL[mode])
    full=json.loads(data)
    assert exact_json(full)==data and b.sha(data)==FULL_SHA[mode]
    out,note=project(mode,full)
    assert note['full']==FULL_SHA[mode] and note['active']==ACTIVE_SHA[mode]
    assert b.sha(b.json_bytes(out)[:-1])==ACTIVE_NO_LF[mode]
    assert note['xgd_parent']==old.FULL_SHA['L33']
    plain={k:v for k,v in out.items() if k!='recipe'}
    assert exact_json(plain)==b.read(TRANSFER/'projection-XGI-4215.json')
    assert b.sha(exact_json(plain)[:-1])=='4d078858bc279027ab96cc7a37bd0dd648954190b34bddee47538648e6e28cb0'
    assert len(exact_json(out))==45122
    return out,note
if __name__=='__main__':
    from budget128 import task_limits
    usage=task_limits()
    check()
    for mode in NAME:
        model,record=active(mode)
        print(mode,record['active'],record['common_xp_active'],len(exact_json(model)))
    print(usage())
