"""Allowlisted machine receipts only, never sample text or individual predictions."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from collect63 import *
from releaseproof63 import *
def represent(paths):publish([p.relative_to(w).as_posix() for p in paths])
def build():
    ed=w/'function';op=ed/'operations'
    names=['function/runtime.json','function/operations/identity.json','function/operations/native/start.json',
        'function/operations/native/first/receipt.json','function/operations/native/second/receipt.json',
        'function/operations/unpacked040.json','function/m7.begin.json','function/m7.json','function/mixstart.json']
    names.extend('function/engineering/'+path+'.json' for path in ('start','equivalence','comparison'))
    publish(names)
    for part in ('generated','train'):
        area=w/'engineering/checked-parity'/read(w/'frozen.json')['primary']/part
        represent([area/('agreement-'+v+'.json') for v in ('E1','E2')])
        represent([area/(v+'-'+py+'.json') for v in ('base','E1','E2') for py in PY])
    measurements=sorted((ed/'engineering/measurements').glob('*.json'))
    assert len(measurements)==36
    represent(measurements)
    z=read(ed/'runtime.json')
    copy(listed(w,z['archive']),k/'runtime'/RUNTIME)
    copy(op/'native'/NATIVE,k/'runtime'/NATIVE)
    src=ed/'calibration.json'
    calibration=read(src)
    for part in calibration['errors'].values():
        items=part.pop('observations')
        assert len(items)==part['summary']['n']
        part['observations_sha256']=digest(items)
    jot(ev/'function/calibration.json',dict(calibration,aggregate_of=filehash(src)))
    parts=[('engineering.csv',compare_development(ev,w)),('engine-parity.csv',parity(ev,w,k)),('sizes.csv',release(ev,w,k))]
    for n,d in parts:
        put(k/'tables'/n,csvbytes(d))
        print('Checked',n,len(d),flush=True)
    for p in ['timecheck63.py','releaseproof63.py']:copy(code/p,k/'tools'/p)
if __name__=='__main__':
    if not __debug__:raise SystemExit('No -O')
    build()
