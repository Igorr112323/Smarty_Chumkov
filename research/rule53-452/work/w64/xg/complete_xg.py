"""Check stand-alone receipts. Only aggregate records and model files are needed."""
from datetime import datetime,timezone
from check_xg import sha,read,store,encoded
if not __debug__:raise RuntimeError('Use Python without -O')
assert sha('complete_xg.py')==read('start.json')['scripts']['complete_xg.py']
outputs={v:read('standalone-'+v+'.json') for v in ['3.10.11','3.12.14']}
for v,rec in outputs.items():
    assert rec['python']==v and rec['runtime']==sha('xg64.py')
    assert rec['tested']==rec['equal']==551*4*(len(read('lock.json')['frozen'])+2)
    assert rec['public_calls']==551*4 and rec['rows']==551 and rec['isolated']
assert len({q['coordinates'] for q in outputs.values()})==1
from pathlib import Path
when=datetime.now(timezone.utc).isoformat()
if (Path(__file__).resolve().parent/'complete.json').exists():when=read('complete.json')['utc']
record=dict(utc=when,start=sha('start.json'),models=sha('full.json'),results=sha('results.json'),
            cross_version=True,standard_library=outputs,splits=['train'],held_access=False,val_access=False)
store('complete.json',encoded(record))
print('XG complete',sha('complete.json'),when,flush=True)
