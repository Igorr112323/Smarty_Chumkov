"""Record the plan before training. Exclusive creation under xgc only."""
import hashlib,datetime,os,json,sys
from pathlib import Path
D=Path(__file__).resolve().parent
W=D.parent
assert D==Path('F:/Smarty_Chumkov_work/work/w64/xgc') and W==Path(os.environ['WORK64']) and __debug__
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_bytes())
assert sha(W/'registration.json')=='8af7b96efdbddd475f54ec7941541fa25a362087c5a78208d8a82de9cb357310'
assert sha(W/'plan.md')==read(W/'registration.json')['base_plan']
assert sha(W/'data64.py')==read(W/'registration.json')['loader']
assert sha(W/'review/working-0123.json')=='8db656c5f750d50808e70bcbef218d2c4c225d46a213adf7baa827c48a726edd'
assert sha(W/'xx/complete.json')=='a5927fc10fce7e14d0893827a642f49eb317eb918876e261e0574a58e8cde3d2'
assert sha(W/'xy/complete.json')=='0a07e240c517b21f776e35ade417a27f339e7b7c543ad78af0778917e7557298'
pinned={n:sha(W/n) for n in ['review/working-0123.json','review/plan.md','qualification/plan.md','flow64.py',
                'xx/plan.md','xy/plan.md','xx/complete.json','xy/complete.json','xgc/context.ps1','xgc/register.py']}
data=dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),plan=sha(D/'plan.md'),base=sha(W/'plan.md'),
          registration=sha(W/'registration.json'),loader=sha(W/'data64.py'),pins=pinned)
if sys.argv[1:]==['verify']:
    record=read(D/'registration.json')
    assert record==dict(data,utc=record['utc'])
else:
    assert sys.argv[1:]==['start']
    with (D/'registration.json').open('x',encoding='utf-8',newline='\n') as stream:
        stream.write(json.dumps(data,sort_keys=True,indent=2)+'\n');stream.flush();os.fsync(stream.fileno())
print('XGC',sha(D/'plan.md'),sha(D/'registration.json'),read(D/'registration.json')['utc'])
