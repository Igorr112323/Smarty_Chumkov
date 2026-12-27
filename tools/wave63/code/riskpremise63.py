from pathlib import Path
import sys,os
sys.path.insert(0,str(Path.cwd()/'code'))
from common63 import RUN,CODE,ROOT,now,lock,sha,read
D=RUN/'publication/risk'
V=RUN/'validation/receipts/Q-18651/verified.json'
ref=read(V)
assert ref['name']=='Q-18651' and ref['total']==[25,15,24,0,24,15,25,0,15,24,34,0,1016,988,503,2457,24,14,22,90,13,20,72,1269,6]
assert sha(RUN/'frozen.json')=='77e099a302724d751f5b99fd56e23c715b8121b51ae4a43f72d1826c2f1673fa'
data=dict(utc=now(),plan=sha(D/'plan.md'),frozen=sha(RUN/'frozen.json'),open_receipt=sha(V),events=ref['events'],
       matrix=ref['matrix'],model='Q-18651',slate=ref['slate'],evaluation=sha(ROOT/'spanver/evaluate.py'),
       formula=sha(ROOT/'tools/rule39.py'),recount=sha(CODE/'recount63.py'),reader=sha(CODE/'singlefixed63.py'),
       inputs=sha(CODE/'continuity63.py'),registry=sha(RUN/'audit/isolation.json'))
lock(D/'registration.json',data)
print('Registered',data['utc'],sha(D/'registration.json'))
