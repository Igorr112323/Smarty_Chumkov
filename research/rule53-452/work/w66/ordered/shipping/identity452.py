"""Shared admission of the 452 full release, distinct from the other rule53 experiment."""
from pathlib import Path
import sys,hashlib,json
W=Path('F:/Smarty_Chumkov_work/work/w66')
ROOT=W/'ordered/shipping'
assert __debug__ and sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode
assert Path(__file__).resolve()==ROOT/'identity452.py'
MAKER='9ec11b0b2557f56defd65c5839246f305836895d872e2f3936ee7b42cfe3d63b'
DECISION='ace15e3b26a0ff75318a52d4cdcd8f7b21467ee47b7b2e70700022a41638653d'
REG='a65dbb4d0cf0f43b7f25572d12d5130d97bb56944b810bcfd27459b5ededefd7'
PLAN='663fb55fc77262265381aec907b52a238f59c0e15063f539e6117ed89f087c94'
START='520b3e3f12e6680b074537fdab55a7469777db176ed08fcb47548c7b73f0141d'
DRIVER='f028c42e85667f7989123db077f34f1c9e2b3154249e8da395900ef588c7fe7b'
BASE_SELECTION='6926662bd133dba78c31b3e4cb2973f989e32f8d772b8b97425c8a10e8137689'
GRIDS='5957ef6bfd875b0f60ea9f0ef56a8ee024383799df244dea72aa81800353a50b'
OPTION=[1,'V',0.36,2,0.44,0]
def h(b):return hashlib.sha256(b).hexdigest()
def enc(o):return json.dumps(o,sort_keys=True,ensure_ascii=False,allow_nan=False,separators=(',',':')).encode()
def identity(get,proof,rec):
    def obj(p,sig):return json.loads(get(p,sig))
    assert rec['code']==proof['code']==MAKER and proof['package']=='p2'
    assert proof['identical']and proof['info']==rec
    assert proof['lock']==REG and proof['decision']==DECISION
    run=rec['recipe'];home=W/'ordered'
    assert run['primary']==BASE_SELECTION and run['binding']==REG and run['decision']==DECISION
    assert run['index']==452 and run['mode']=='fixed'and run['full']and not run['test']
    assert rec['fold']==run['fold']=='full'and proof['full']==run['learned']
    assert rec['option']==OPTION and rec['method']=='rule53-ordered-452'and rec['mode']=='ordered+relation'
    assert rec['driver']==DRIVER and rec['ordered_plan']==PLAN
    get(W/'makeorder66.py',MAKER);get(ROOT/'plan.md',PLAN);get(W/'orderstudy66.py',DRIVER)
    lock=obj(ROOT/'before.json',REG)
    assert lock['parameter']==OPTION and lock['position']==452 and lock['script']==MAKER and lock['checker']==GRIDS
    assert lock['selection']==DECISION and lock['driver']==DRIVER and lock['utc_plan']==PLAN
    assert lock['path']==rec['hook']and lock['reduction']==rec['reduction'] and lock['source']==rec['local']
    get(ROOT/'path66.part',lock['path']);get(ROOT/'reduce66.part',lock['reduction'])
    get(home/'segments66.py',lock['source'])
    info=obj(home/'before.json',START)
    decision=obj(home/'decision.json',DECISION)
    assert decision['registration']==START and decision['program']==info['program'] and not decision['T_used']
    assert decision['fixed']['all']==452 and decision['params']['all']==OPTION
    assert decision['assembly']['build']and decision['assembly']['complete_on_C']
    assert decision['program']['program']==DRIVER
    summary=obj(home/'complete.json',run['confirmation'])
    assert summary['selection']==DECISION and summary['program']==decision['program']
    assert not any(summary[k]for k in ('val','M7','M8','held'))and summary['pairs']==551 and summary['groups']==533
    full=obj(home/'full.json',run['learned'])
    assert full['selection']==DECISION and full['weights']==run['weights'] and full['receipt']==run['confirmation']
    assert full['options']==OPTION and full['program']==decision['program']
    ref=obj(home/'weights/full0.json',run['weights'])
    assert ref['start']==decision['start']and ref['selection']==START
    assert ref['partition']['sizes']==[551,0,0]and ref['partition']['intersections']==0
    params=ref['weights']
    assert ref['parameters']==h(enc(params)) and len(params['rank'])==2 and len(params['rank'][0])==102
    assert len(params['E'])==96 and all(1<=len(tr)<=23 for tr in params['E'])
    reduced=get(ROOT/'portable.json',rec['model'])
    assert run['portable']==rec['model']and reduced==enc(dict(choice=OPTION,heads=dict(E=params['E'],rank=params['rank'][:1])))+b'\n'
    base=W/'shipment/full/p1'
    peer=obj(base/'proof.json',run['anchor'])
    assert peer['decision']==BASE_SELECTION and peer['identical']and peer['receipt']==proof['anchor']['source']
    assert peer['info']==obj(base/'1/receipt.json',peer['receipt'])
    older=obj(base/'1/members.json',peer['info']['members'])
    newer=obj(W/'shipment/full/p2/1/members.json',rec['members'])
    assert set(older)==set(newer)and len(older)==126
    assert {n for n in older if older[n]!=newer[n]}=={'README.txt','SHA256SUMS.txt','spanver/learn66.json','spanver/rule53.py','spanver/local66.py'}
    assert all(newer[n]==v for n,v in lock['fragments'].items())
    return reduced
