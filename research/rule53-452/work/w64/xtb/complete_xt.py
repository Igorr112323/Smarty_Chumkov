"""Collect independent verification receipts after both sequential standard-library checks."""
from datetime import datetime,timezone
from check_xt import D,read,sha,save
if not __debug__:raise RuntimeError('Run with assertions enabled')
assert sha('complete_xt.py')==read('start.json')['inputs']['xtb/complete_xt.py']
outputs={v:read('standalone-'+v+'.json') for v in ('3.12.14','3.10.11')}
for version,z in outputs.items():
    assert version==z['python'] and z['isolated'] and z['equal']==z['tested']
    assert z['direct']==z['feature_calls']==2204 and z['tokens']==20836*4 and z['final_training_parity']==551
    assert z['runtime']==sha('transport/spanver/xt64.py')
for key in ('coordinates','numeric_channels','numerical_features'):
    assert len({t[key] for t in outputs.values()})==1,key
when=datetime.now(timezone.utc).isoformat()
if (D/'complete.json').exists():when=read('complete.json')['utc']
out=dict(utc=when,models=sha('full.json'),results=sha('results.json'),start=sha('start.json'),
         standard_library=outputs,cross_version=True,controls=sha('controls.json'),active=sha('active/folds.json'),
         splits=['train'],held_access=False,val_access=False)
save('complete.json',out)
print('XT complete',sha('complete.json'),when)
