from pathlib import Path
import sys,itertools,math,hashlib,os,subprocess,importlib.util
D=Path(__file__).resolve().parent
W=D.parent;Z=W/'xz'
assert D==Path('F:/Smarty_Chumkov_work/work/w64/xgg') and Path(os.environ['WORK64'])==W
assert __debug__ and sys.dont_write_bytecode
def offline(event,args):
    if event in ('socket.connect','socket.bind','socket.getaddrinfo','socket.sendto'):raise RuntimeError('Network forbidden')
sys.addaudithook(offline)
sys.path[:0]=[str(D),str(W),str(Z)]
from flow64 import *
from common62 import data_keys
assert sha(D/'plan.md')=='a6261f12a2000505e7b6b89f93852da83fd17fb6413ebade09cdbb5a82923c1a'
assert sha(D/'registration.json')=='e25619378408c1ab4c567a7f1dfde72303de807e95726c76a9911be81e1f00fe'
reg=read(D/'registration.json')
for key,name in {'base':'plan.md','registration':'registration.json','loader':'data64.py',
        'flow':'flow64.py','review':'review/plan.md','qualification':'qualification/plan.md'}.items():
    assert sha(W/name)==reg[key]
assert sha(Z/'fit_xz.py')=='607d1baddb3b0fb7790985a0b149d9600b9033a0c36bbb33c14f46cb8c13faad'
for family in ('xz','xga','xgd','xgb'):
    path=W/family
    assert sha(path/'complete.json')==reg[family]
    mark=read(path/'complete.json')
    assert mark['cross_version'] and mark['held_access'] is False and mark['val_access'] is False
    assert sha(path/'results.json')==mark['results'] and sha(path/'full.json')==mark['models']
    assert sha(path/'start.json')==mark['start']
    assert read(path/'lock.json')['start']==mark['start']
    assert read(path/'lock.json')['training']==sha(path/'training.json')
    assert read(path/'results.json')['lock']==sha(path/'lock.json')
    assert read(path/'start.json')['registration']==sha(path/'registration.json')
xgd=read(W/'xgd/start.json')
assert sha(W/'xgd/start.json')=='f569419766b3bb81f7b761207543400cadebb333ca54f225a70c492b949c65c6'
for f,h in xgd['inputs'].items():
    assert sha(W/f)==h
    if f.startswith('xgd/core/spanver/'):assert sha(D/f[4:])==h
import fit_xz as train
assert Path(train.__file__).resolve()==Z/'fit_xz.py'
from fit_xz import disjoint,lossxx
spec=importlib.util.spec_from_file_location('xggcore',D/'core/spanver/__init__.py')
pkg=importlib.util.module_from_spec(spec)
sys.modules['xggcore']=pkg
spec.loader.exec_module(pkg)
from xggcore import xgg64 as rt
assert Path(rt.__file__).resolve()==D/'core/spanver/xgg64.py'
import xgg_evidence as privileged
import xgg_solver as solver
import xgg_grid as grid
from backbone_xgg import fit_backbone
MENU=grid.MENU
assert len(MENU)==reg['count']
assert read(W/'xgd/lock.json')['definitions']['523']==list(rt.GD)
assert read(W/'xga/lock.json')['definitions']['159']==[0,12,0,.70,2,3]
assert read(W/'xga/lock.json')['definitions']['2281']==[0,15,0,.69,2,1]

def synthetic():
    print('XGG solver',solver.selftest(),flush=True)
    print('XGG verified grid',grid.verify_grid(),flush=True)
    model=read(W/'xgd/models/v70.json')
    model['gg']=[[0]*32,[1024]*32,[[[.04*((j+13*i+17*k)%7-3) for j in range(32)] for i in range(3)] for k in range(10)]]
    d='На выставке посетители рисовали город и окрестности. После дождя выглянуло солнце.'
    a='Гости работали с красками на воздухе. К вечеру снова пошёл дождь.'
    result=rt.generate64(a,rt.prep64(d,a),model)
    codes={};grid.grid(*result,lambda p:codes.setdefault(p,len(codes)),True)
    b={0:('берег','берег',0,1,0,0),1:('плот','плот',0,1,0,0),2:('лодка','лодк',0,1,0,0)}
    matrix=np.eye(3)
    mock=({b[k][0]:k for k in b},5,matrix)
    feat,summary=privileged.measure([b[0],b[1]],[b[0],b[2]],mock)
    assert len(feat)==10 and summary==(2,1,1,2)
    print('XGG synthetic geometry, isolated public-vector arithmetic and controls OK',now(),flush=True)
if __name__=='__main__':synthetic()
