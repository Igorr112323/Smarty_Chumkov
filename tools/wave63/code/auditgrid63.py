"""Audit all frozen selection receipts using integer-only metrics and exact rationals."""
from common63 import *
from storage62 import unpackgrid
import order63
OUT=RUN/'certificates'
def validate(stage):
    d=RUN/stage
    l=read(d/'lock.json')
    src=read(d/'start.json')
    assert src['combinations']==l['size'] and src['menu']==l['menu']
    assert sha(d/'start.json')==l['start'] and sha(d/'training.json')==l['training']
    fp=d/'grid.g63'
    pin=dict(stage=stage,grid=sha(fp),decision=sha(d/'lock.json'),script=sha(Path(__file__)),order=sha(CODE/'order63.py'))
    saved=OUT/'grids'/(stage+'.json')
    if saved.exists():
        old=read(saved)
        assert all(old[k]==v for k,v in pin.items())
        return old
    arrays=unpackgrid(fp.read_bytes())
    assert grid_sha(arrays)==l['grid_sha']
    report=order63.test(arrays,l)
    assert list(dict.fromkeys(v for v in [*[l['chosen'][k] for k in ('S','W','M','filtered')],*src['diagnostics']] if v is not None))==l['frozen']
    value=lock(saved,dict(pin,utc=now(),summary=report,options=l['size']))
    print(stage,l['size'],report['checked'],report['summed_distinct'],now(),flush=True)
    return value
if __name__=='__main__':
    from delivery63 import STARTERS
    order=STARTERS+('Y','Z','AA','AD','AE','AF','AG','AH','AI')
    stages=tuple(sys.argv[1].split(',')) if len(sys.argv)>1 else order
    for stage in stages:validate(stage)
