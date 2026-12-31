"""External verification on two invented pairs only."""
import sys,os
from pathlib import Path
w=Path(os.environ['WORK64'])
sys.path.insert(0,str(w/'xgp'))
import fitxgp as m
texts=[
    ('В городе открыли школу. Появилось сто новых мест.','Школа заработала осенью. Жители ждут появления многих новых мест. Позже её перенесут ближе к реке.'),
    ('Склад работает три дня.','Склад открывается утром. После обеда здесь проводят ревизию. Вход разрешён только по коду.')]
model=m.read(w/'xz/models/v70.json')
import numpy as np

g=[dict(pair_id='toy'+str(i),document_text=d,model_output=a,spans=[] if i==0 else [dict(start=0,end=23,type='entity')],split='train') for i,(d,a) in enumerate(texts)]
base_pairs=[m.rt.xm.prep64(d,a) for d,a in texts]
m.OBS=m.precalc(g,base_pairs)
m.RIGHT=[m.rt.reverse(d,p[0]) for (d,_),p in zip(texts,base_pairs,strict=True)]
cap=m.Capture(list(range(2)),[0,1],g,[1.,1.],[0,1],[{'zero'},{'one'}])
for k in range(2):
 assert cap.tables[k]==m.frequencies([1-k],[0,1],m.OBS)[0]
 assert all(x==0 for x in cap.tables[k][1])
view={}
for i,(d,a) in enumerate(texts):
 st=m.rt.prep64(d,a)
 (blocks,op,rec),_,right=st
 assert right==m.RIGHT[i]
 pair,e=blocks[0]
 sample=m.rt.xm.sample64(a,pair,e,model)
 cap(i,sample,pair,rec[0],model,op)
new,roleproof,numbers,proof=cap.learn()
assert len(new)==3 and len(roleproof)==3
assert [t[0]['cols'] for t in roleproof]==[46,46,88]
assert [t[2]['cols'] for t in roleproof]==[12,12,24]
assert all(1<=q[0]['n']<=2 for q in roleproof)
model.update(bidirectional=new)
assert proof['rows']==2 and proof['tables']['components']==2
model.update(numbers)
for i,(d,a) in enumerate(texts):
 view[i]=m.rt.generate64(a,m.rt.prep64(d,a),model)
grid=m.calc_grid(g,view,range(2));assert grid.shape==(1950,25)
from functools import lru_cache
@lru_cache(None)
def base(i,act):return m.contribution(g[i],act)
for trial,t in enumerate(m.MENU):
 v=np.sum([base(j,m.rt.decide64(*view[j],t)) for j,r in enumerate(g)],axis=0)
 assert np.array_equal(grid[trial],v)
print('Measured synthetic parity only',grid.shape,m.digest(proof))
from collections import Counter
from itertools import chain
import re,math
for n in [1,2,3,15,96,255,256,257,517]:
 d='## Doc-43\n'+' '.join(('Осень наступила позже года много лет молоко снег вдруг Зима наступила. '*7).split())
 a=' '.join(('два тёплых летних дня наступила зима в декабре 2026. '*64).split()[:n])
 blocks,op=m.rt.xm.prep64(d,a)
 left=list(chain.from_iterable(p[0]['lm'] for p,e in blocks))
 rev=m.rt.reverse(d,blocks)
 right=list(chain.from_iterable(rev))
 assert len(left)==len(right)==n and all(t[0]==len(d.split())-2 for t in left)
 assert [t[3] for t in right]==list(range(n))[::-1]
 without=m.rt.xm.clean_document(d)
 assert len(without.split())==len(d.split())-2
 seq=' '.join(reversed(without.split()));buf=' '.join(reversed(a.split()))
 assert ' '.join(reversed(buf.split()))==a
 other,_=m.rt.xm.prep64(seq,buf)
 mirror=list(chain.from_iterable(p[0]['lm'] for p,e in other))
 # Context cosines near cut points can change after reversing the block order.
 assert [u[:10] for u in right]==[u[:10] for u in mirror[::-1]]
 if n<=256:assert right==mirror[::-1]
 ids0=[t[2] for p,e in blocks for t in p[1]]
 for i,u in enumerate(right):
    assert u[8]==ids0[i+1:].count(ids0[i])
    assert u[9]==(sum(ids0[k:k+2]==ids0[i:i+2] for k in range(i+1,n-1)) if i+1<n else 0)
 for phase in (left,right):
    for t,q in zip(phase,m.rt._phase(phase,model),strict=True):
        if t[3]==0:assert q[2]==q[4]==0.
        assert all(math.isfinite(x) and abs(x)<=12. for x in q)
        assert 0.<=q[3]<=1. and q[5] in (0.,.5,1.)
print('Reverse history lengths 1 through 517, explicit seams 255/256/257 passed')
