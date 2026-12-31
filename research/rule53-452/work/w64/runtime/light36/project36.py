"""Active XGE-15 projection and immutable registered source pins."""
from pathlib import Path
import sys,json
HERE=Path(__file__).resolve().parent
HOME=HERE.parent
W=HOME.parent
L33=HOME/'light33'
sys.path[:0]=[str(HERE),str(L33),str(HOME)]
import adapter as old
from project33 import b,codec64,exact_json,one,section,xp,EDITS,EDITS_SHA,TEST_SHA,sha
PLAN='5a43f88291b7d1fff4aa418b79ad6657a95034efbb8485e9ce1a1db79a9943ef'
assert __debug__ and b.shafile(HERE/'plan.md')==PLAN
PARENT={'plan.md':'283898d638bc49c6dc859b8ddc771bbf131eafc402ba36ca096718b8f3bcea1f',
    'plan-operations.md':'afdd270eb0b9c35eca4a003a9c108f4cb5e9da02a4f4c850d3e47f799053fef3',
    'adapter.py':'56e27acc747fbf9dfae83be4c829a7f540b1121bb560128ee870e2b7733c3b57',
    'build.py':'9a3c4f96a309c8784144b2af2f01029750b45a334eed34a4a1cc9adb65bc440a',
    **old.DEPS}
NAME={'L36':'XGE-15'}
MODULE={'L36':'xge64'}
RECIPE={'L36':[2,-1,0,0,0]}
CORE={'L36':W/'xge/core/spanver'}
FULL={'L36':W/'xge/models/XGE-15.json'}
FULL_SHA={'L36':'fb9f3847b621bb2ad312af5659b9147e52bb0a11b975ee7a87cbb84ed776fd8a'}
ACTIVE_SHA={'L36':'8e5af322749fb37e18f1bc9a547864425fcbbd78b6cbef0e976fca3f7c93a7a8'}
ACTIVE_NO_LF={'L36':'883df2e3daf529b2754c6ec272aedf0e07f47e772c5d3dccfdef7e911bb1eb94'}
SRC={'L36':{**old.SRC['L33'],'xge64.py':'2d8cf57c07935b662213e106287a8e3e9b0210318b8c2762746bf142a2b81830',
             'xgb64.py':'f25d7d691ce6ead0ff4b84bc48c7e9e24bc200ead8962603d7fe1b5d311e1485'}}
def check():
    assert all(b.shafile(L33/k)==v for k,v in PARENT.items())
    old.require()
    for mode in NAME:
        assert b.shafile(FULL[mode])==FULL_SHA[mode]
        assert {p.name:b.shafile(p)for p in CORE[mode].glob('*.py')}==SRC[mode]
def project(mode,source):
    if mode not in NAME or type(source)is not dict or exact_json(source.get('recipe'))!=exact_json(RECIPE[mode]):
        raise ValueError('Expected XGE-15 recipe')
    if 'benefit' not in source:raise ValueError('Expected unprojected XGE model')
    prefix=dict({k:v for k,v in source.items()if k!='benefit'},recipe=old.RECIPE['L33'])
    active,note=old.project('L33',prefix)
    active['recipe']=source['recipe']
    note.update(full=sha(source),active=sha(active),recipe=source['recipe'],head=NAME[mode],xgd_parent=sha(prefix))
    note['omitted']['benefit']=sha(source['benefit'])
    note['retained']['recipe']=sha(source['recipe'])
    return active,note
def active(mode):
    data=b.read(FULL[mode])
    full=json.loads(data)
    assert exact_json(full)==data and b.sha(data)==FULL_SHA[mode]
    out,note=project(mode,full)
    assert note['full']==FULL_SHA[mode] and note['active']==ACTIVE_SHA[mode]
    assert b.sha(b.json_bytes(out)[:-1])==ACTIVE_NO_LF[mode]
    assert note['xgd_parent']==old.FULL_SHA['L33']
    assert exact_json(out)==exact_json(dict(old.active('L33')[0],recipe=RECIPE[mode]))
    return out,note
if __name__=='__main__':
    from budget128 import task_limits
    usage=task_limits()
    check()
    for mode in NAME:
        model,record=active(mode)
        print(mode,record['active'],record['common_xp_active'],len(exact_json(model)))
    print(usage())
