"""Collect independent verification receipts after both sequential standard-library checks."""
from datetime import datetime,timezone
from check_xz import D,read,sha,save
if not __debug__:raise RuntimeError('Run with assertions enabled')
assert sha('complete_xz.py')==read('start.json')['inputs']['xz/complete_xz.py']
outputs={v:read('standalone-'+v+'.json') for v in ('3.12.14','3.10.11')}
for version,z in outputs.items():
    assert version==z['python'] and z['isolated'] and z['equal']==z['tested']==z['active_models']
    assert z['full_active_models']==551*len(read('full.json')['models'])
    assert z['motif_code']==sha('transport/spanver/motifs64.py')
    assert z['direct']==z['feature_calls']==2204 and z['tokens']==20836*4 and z['final_training_parity']==551
    assert z['coding']==sha('transport/spanver/coding64.py') and z['locator']==sha('transport/spanver/xx64.py')
    assert z['runtime']==sha('transport/spanver/xz64.py')
for key in ('coordinates','numeric_channels','numerical_features'):
    assert len({t[key] for t in outputs.values()})==1,key
when=datetime.now(timezone.utc).isoformat()
if (D/'complete.json').exists():when=read('complete.json')['utc']
out=dict(utc=when,models=sha('full.json'),results=sha('results.json'),start=sha('start.json'),
         standard_library=outputs,cross_version=True,controls=sha('controls.json'),active=sha('active/folds.json'),
         exports=sha('exports.json'),changes=sha('changes.json'),auxiliary=sha('auxiliary.json'),isolation=sha('isolation.json'),
         splits=['train'],held_access=False,val_access=False)
save('complete.json',out)
print('XZ complete',sha('complete.json'),when)
