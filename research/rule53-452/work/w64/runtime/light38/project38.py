"""Active XGJ-799 projection and immutable registered source pins."""
from pathlib import Path
import sys,json
HERE=Path(__file__).resolve().parent
HOME=HERE.parent
W=HOME.parent
L33=HOME/'light33'
sys.path[:0]=[str(HERE),str(L33),str(HOME)]
import adapter as old
from project33 import b,codec64,exact_json,one,section,xp,EDITS,EDITS_SHA,TEST_SHA,sha
PLAN='74dc9f51950a97c79a208ea7a43d1a657ba46643e91b9af876573fa1fb599075'
assert __debug__ and b.shafile(HERE/'plan.md')==PLAN
PARENT={'plan.md':'283898d638bc49c6dc859b8ddc771bbf131eafc402ba36ca096718b8f3bcea1f',
    'plan-operations.md':'afdd270eb0b9c35eca4a003a9c108f4cb5e9da02a4f4c850d3e47f799053fef3',
    'adapter.py':'56e27acc747fbf9dfae83be4c829a7f540b1121bb560128ee870e2b7733c3b57',
    'build.py':'9a3c4f96a309c8784144b2af2f01029750b45a334eed34a4a1cc9adb65bc440a',
    **old.DEPS}
NAME={'L38':'XGJ-799'}
MODULE={'L38':'xgj64'}
RECIPE={'L38':[1,2,1,1,2,0]}
CORE={'L38':W/'xgj/core/spanver'}
FULL={'L38':W/'xgj/models/XGJ-799.json'}
FULL_SHA={'L38':'c939c0be958239af07027a1ee05df6621a06a25ec84ca74b78cc1ecdb99e47c5'}
ACTIVE_SHA={'L38':'6557db8ad0f577cdf5012206c545bb727a2f21ccb764f4992c8e951de3fd4ae3'}
ACTIVE_NO_LF={'L38':'d33b605e8d3f7535dcf374b8aa5c71fd03b44f3d63218b3300914d197f685637'}
SRC={'L38':{**old.SRC['L33'],'xgj64.py':'c909ead128fee325988e0a5d218dce4284187687ec33bcacc810a44ab4d11611'}}
TRANSFER=W/'transport799'
RECEIPTS={
    'plan.md':'9b75ce6ddff3acc6ff29fe81db07277cd711861b76c1cc5eecba34a97cc169e5',
    'projection.py':'c3e3c2d18cfe3f52909ce4721e0ec7249efcb8adca2d9b9a9e98cb4f670a8fb5',
    'projections.json':'96aa6565e8507fb1fd940b35b18547c3887b02977d2802134959363b27cbb654',
    'active/full.json':ACTIVE_SHA['L38'],
    'short799.py':'84d671362958dbec08d3c717da2b34751307ab0440eaa863ec2834de5c1a7a5d',
    'verify799.py':'572845db5611f9c174e783cf7df299374bbebc7ed4a6a6ad4da50b1e26dad5b9',
    'artificial.json':'47ee5730204ea893870d2b181474f2404c42d7f91728f002dfd981eda7b0efbb'}
def check():
    assert all(b.shafile(L33/k)==v for k,v in PARENT.items())
    old.require()
    assert all(b.shafile(TRANSFER/k)==v for k,v in RECEIPTS.items())
    for mode in NAME:
        assert b.shafile(FULL[mode])==FULL_SHA[mode]
        assert {p.name:b.shafile(p)for p in CORE[mode].glob('*.py')}==SRC[mode]
def project(mode,source):
    if mode not in NAME or type(source)is not dict or exact_json(source.get('recipe'))!=exact_json(RECIPE[mode]):
        raise ValueError('Expected XGJ-799 recipe')
    if not {'letters','tables'}<=source.keys():raise ValueError('Expected unprojected XGJ model')
    parent={k:v for k,v in source.items()if k not in ('letters','tables')}
    prefix=dict(parent,recipe=old.RECIPE['L33'])
    active,note=old.project('L33',prefix)
    tables,letters=source['tables'],source['letters']
    if type(tables)is not list or len(tables)!=2 or type(letters)is not list or len(letters)!=3:
        raise ValueError('Expected two tables and three heads')
    for row,low,high in zip(tables,[0,-64],[31,64],strict=True):
        if type(row)is not list or len(row)!=4096 or any(type(v)is not int or not low<=v<=high for v in row):
            raise ValueError('Invalid XGJ table')
    for (mu,scale,rows),n in zip(letters,[16,16,32],strict=True):
        if len(rows)!=3 or any(type(row)is not list or len(row)!=n or any(type(v)is not int for v in row) for row in (mu,scale,*rows)):
            raise ValueError('Invalid XGJ heads')
    projected=[mu,scale,rows[:2]]
    active=dict(sorted(dict(active,recipe=source['recipe'],tables=tables,letters=projected).items()))
    note.update(full=sha(source),active=sha(active),recipe=source['recipe'],head=NAME[mode],xgd_parent=sha(prefix))
    note['omitted'].update({'letters.0':sha(letters[0]),'letters.1':sha(letters[1]),'letters.2.J':sha(rows[2])})
    note['retained'].update(recipe=sha(source['recipe']),tables=sha(tables),letters=sha(projected))
    u,s,et=active['letters']
    restored=dict(sorted(dict(parent,tables=active['tables'],letters=[*letters[:2],[u,s,[*et,rows[2]]]]).items()))
    assert exact_json(restored)==exact_json(source)
    return active,note
def active(mode):
    data=b.read(FULL[mode])
    full=json.loads(data)
    assert exact_json(full)==data and b.sha(data)==FULL_SHA[mode]
    out,note=project(mode,full)
    assert note['full']==FULL_SHA[mode] and note['active']==ACTIVE_SHA[mode]
    assert b.sha(b.json_bytes(out)[:-1])==ACTIVE_NO_LF[mode]
    assert note['xgd_parent']==old.FULL_SHA['L33']
    base=dict({k:v for k,v in out.items() if k not in ('letters','tables')},recipe=old.RECIPE['L33'])
    assert exact_json(base)==exact_json(old.active('L33')[0])
    assert exact_json(out)==b.read(TRANSFER/'active/full.json')
    receipt=json.loads(b.read(TRANSFER/'projections.json'))['rows']['full']
    assert receipt['no_lf']==ACTIVE_NO_LF[mode] and receipt['active']==ACTIVE_SHA[mode]
    assert all(receipt[k]==b.sha(exact_json(out[k])[:-1]) for k in ('letters','tables'))
    return out,note
if __name__=='__main__':
    from budget128 import task_limits
    usage=task_limits()
    check()
    for mode in NAME:
        model,record=active(mode)
        print(mode,record['active'],record['common_xp_active'],len(exact_json(model)))
    print(usage())
