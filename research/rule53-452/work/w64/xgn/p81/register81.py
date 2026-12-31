"""Register the projection before computing any candidate outputs or active weights."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from scope81 import *
assert sys.flags.no_site and sys.flags.isolated and sys.version_info[:3]==(3,12,14)
assert sha('plan.md')=='52d9910977bb37718af3062fca3c86a876ef1568c8479305682cb7cb849bf2a6'
assert not (D/'registration.json').exists() and not (D/'start.json').exists()
assert not (D/'active').exists() and not (D/'projections.json').exists()
s=local_inputs()
assert s['definition']['versions']==[sha(Path(os.environ['PY10'])),sha(Path(sys.executable))]
scripts={n:sha(n) for n in ('plan.md','context.ps1','register81.py','project81.py','scope81.py',
                           'xgn81.py','check81.py','confirm81.py')}
reg=save('registration.json',dict(utc=utc(),plan=sha('plan.md'),pins=PINS,recipe=RECIPE,training=False,
                                  versions=s['definition']['versions'],open_train_only=True))
start=save('start.json',dict(utc=utc(),plan=sha('plan.md'),registration=reg,scripts=scripts))
assert identity()==start
print('Registered projected XGN-81',reg,start)
