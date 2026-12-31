"""External verification on two invented pairs only."""
import sys,os
from pathlib import Path
w=Path(os.environ['WORK64'])
sys.path.insert(0,str(w/'xge'))
import fitxge as m
import inspect
print(inspect.getsource(m.contribution)[:240])
texts=[
    ('В городе открыли школу. Появилось сто новых мест.','Школа заработала осенью. Жители ждут появления многих новых мест. Позже её перенесут ближе к реке.'),
    ('Склад работает три дня.','Склад открывается утром. После обеда здесь проводят ревизию. Вход разрешён только по коду.')]
model=m.read(w/'xz/models/v70.json')
import numpy as np
fake=[([.001]*52,[[.002]*52 for j in range(4)])]*2
model['benefit']=fake
g=[dict(pair_id='toy'+str(i),document_text=d,model_output=a,spans=[] if i==0 else [dict(start=0,end=23,type='entity')],split='train') for i,(d,a) in enumerate(texts)]
cap=m.Capture(list(range(2)),g,[1.,1.])
view={}
for i,(d,a) in enumerate(texts):
 st=m.rt.prep64(d,a)
 (blocks,op,rec),_,_=st
 pair,e=blocks[0]
 sample=m.rt.xm.sample64(a,pair,e,model)
 cap(i,sample,pair,rec[0],model,op)
 view[i]=m.rt.generate64(a,st,model)
grid=m.calc_grid(g,view,range(2));assert grid.shape==(927,25)
for trial,t in enumerate(m.MENU):
 v=np.sum([m.contribution(r,m.rt.decide64(*view[j],t)) for j,r in enumerate(g)],axis=0)
 assert np.array_equal(grid[trial],v)
print('Measured synthetic parity only',grid.shape,len(cap.rows))
