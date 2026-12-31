"""External verification on two invented pairs only."""
import sys,os
from pathlib import Path
w=Path(os.environ['WORK64'])
sys.path.insert(0,str(w/'xgo'))
import fitxgo as m
texts=[
    ('В городе открыли школу. Появилось сто новых мест.','Школа заработала осенью. Жители ждут появления многих новых мест. Позже её перенесут ближе к реке.'),
    ('Склад работает три дня.','Склад открывается утром. После обеда здесь проводят ревизию. Вход разрешён только по коду.')]
model=m.read(w/'xz/models/v70.json')
import numpy as np

g=[dict(pair_id='toy'+str(i),document_text=d,model_output=a,spans=[] if i==0 else [dict(start=0,end=23,type='entity')],split='train') for i,(d,a) in enumerate(texts)]
base_pairs=[m.rt.xm.prep64(d,a) for d,a in texts]
m.OBS=m.precalc(g,base_pairs)
cap=m.Capture(list(range(2)),[0,1],g,[1.,1.],[0,1],[{'zero'},{'one'}])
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
assert len(new)==4 and len(roleproof)==4
assert all(t['verified']['blocks']==2 for t in roleproof)
model.update(conv=new)
assert proof['rows']==2 and proof['tables']['components']==2
model.update(numbers)
for i,(d,a) in enumerate(texts):
 view[i]=m.rt.generate64(a,m.rt.prep64(d,a),model)
grid=m.calc_grid(g,view,range(2));assert grid.shape==(978,25)
from functools import lru_cache
@lru_cache(None)
def base(i,act):return m.contribution(g[i],act)
for trial,t in enumerate(m.MENU):
 v=np.sum([base(j,m.rt.decide64(*view[j],t)) for j,r in enumerate(g)],axis=0)
 assert np.array_equal(grid[trial],v)
print('Measured synthetic parity only',grid.shape,m.digest(proof))
