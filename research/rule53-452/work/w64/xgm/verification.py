"""External verification on two invented pairs only."""
import sys,os
from pathlib import Path
w=Path(os.environ['WORK64'])
sys.path.insert(0,str(w/'xgm'))
import fitxgm as m
texts=[
    ('В городе открыли школу. Появилось сто новых мест.','Школа заработала осенью. Жители ждут появления многих новых мест. Позже её перенесут ближе к реке.'),
    ('Склад работает три дня.','Склад открывается утром. После обеда здесь проводят ревизию. Вход разрешён только по коду.')]
model=m.read(w/'xz/models/v70.json')
import numpy as np

g=[dict(pair_id='toy'+str(i),document_text=d,model_output=a,spans=[] if i==0 else [dict(start=0,end=23,type='entity')],split='train') for i,(d,a) in enumerate(texts)]
g[0].update(query_text='Где открыли школу?')
g[1].update(query_text='Когда открывается склад?')
base_pairs=[m.rt.xm.prep64(d,a) for d,a in texts]
m.OBS=m.precalc(g,base_pairs)
cap=m.Capture(list(range(2)),[0,1],g,[1.,1.],[0,1],[{'zero'},{'one'}],base_pairs)
for k in range(2):
 assert cap.fitroles[k]==m.teach([1-k],[1.,1.],g,base_pairs)[0]
testrow=dict(g[1],query_text='')
assert m.teach([0,1],[1.,1.],[g[0],testrow],base_pairs)[0]==m.teach([0],[1.,1.],g,base_pairs)[0]
assert m.teach([0],[1.,1.],g,base_pairs)[0]==m.teach([0],[1.,1.],[g[0],{'not_eligible':1}],base_pairs)[0]
for k in range(2):
 assert cap.tables[k]==m.frequencies([1-k],[0,1],m.OBS)[0]
 assert all(x==0 for x in cap.tables[k][1])
view={}
for i,(d,a) in enumerate(texts):
 st=m.rt.prep64(d,a)
 (blocks,op,rec),_=st
 pair,e=blocks[0]
 sample=m.rt.xm.sample64(a,pair,e,model)
 cap(i,sample,pair,rec[0],model,op)
new,roleproof,numbers,proof=cap.learn()
assert len(roleproof['internal'])==2
assert all(len(row)==32 for row in m.rt.token_rows(texts[0][1],base_pairs[0][0][0][0]))
model.update(new)
assert proof['rows']==2 and proof['tables']['components']==2
model.update(numbers)
for i,(d,a) in enumerate(texts):
 view[i]=m.rt.generate64(a,m.rt.prep64(d,a),model)
grid=m.calc_grid(g,view,range(2));assert grid.shape==(735,25)
from functools import lru_cache
@lru_cache(None)
def base(i,act):return m.contribution(g[i],act)
for trial,t in enumerate(m.MENU):
 v=np.sum([base(j,m.rt.decide64(*view[j],t)) for j,r in enumerate(g)],axis=0)
 assert np.array_equal(grid[trial],v)
print('Measured synthetic parity only',grid.shape,m.digest(proof))
