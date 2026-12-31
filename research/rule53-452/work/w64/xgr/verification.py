"""Independent normal equations, exact control grid and boundary checks on invented inputs."""
import random
import fitxgr as runner
import numpy as np
from itertools import product
from fractions import Fraction
rt=runner.rt
rng=np.random.default_rng(20261230)
for n,k in ((1,3),(10,6),(25,18),(5,19),(38,35)):
    a=rng.normal(size=(n,k))
    a[:,1]=a[:,0]
    y=rng.uniform(-1.5,1.5,(n,6))
    w=1./rng.integers(1,5,n)
    for lam in rt.REG:
        h,proof=runner.solver.solve(a,y,w,lam)
        t=np.column_stack([np.ones(n),a])
        beta=np.linalg.solve((t.T*w)@t+np.diag([0.]+[lam]*k),(t.T*w)@y)
        assert np.array_equal(h,np.rint(beta.T*2048).astype(int))
print('Dual and primal identities 10/10')
word=lambda s:rt.xx.ground._norm(s,{})
assert rt.elem(word('891742'))=='0' and rt.elem(word('-1.256'))=='0'
assert rt.elem(word('Москва'))==rt.elem(word('Анадырь'))
assert rt.elem(word('или'))!=rt.elem(word('и'))
assert rt.gap([False,True,False,False,True,False])==['5','5','1','2','3','1']
assert rt.bucket([])==[] and len(rt.bucket([('q','a')]))==1
DOC='В июне отдел получил несколько заданий. Осенью отдел получит 17 заявлений.'
for n in (1,2,3,12,95,96,97,255,256,257,516):
    a=' '.join(('Он','и','мы','пошли.', 'Новый','отдел','принял','17','заявлений!')[i%9] for i in range(n))
    indexed=rt.index(DOC)
    assert rt.index('## 172\n'+DOC)==indexed
    (blocks,op),f=(lambda x:(x[0][0][:2],x[1]))(rt.prep64(DOC,a))
    assert sum(len(b[1]) for b,_ in blocks)==n
    for (pair,_),views in zip(blocks,f,strict=True):
        x,y,xy=views
        assert views==rt.fields(a,pair,indexed)
        assert x==rt.fields(a,pair,(set(),set()))[0]
        assert all(abs(sum(v*v for k,v in seq)/(4096**2)-1.)<.02 for seq in views)
        assert len(xy)==len(x)+len(y) and xy==sorted(xy)
print('Numeric masking, sentence seams, support separation and vector normalization 11 lengths')
random.seed(1847)
choices=[(),((1,2),),((3,4),),((1,2),(4,5))]
ties=[.20000000001,.2000000001,.2,0.,-.2,-.20000000001,-.2000000001,.7,-.7]
tested=0
for i,items in enumerate(product(choices,choices,ties,(0.,.73))):
    a,b,v,r=items
    anchor=((9,12),)
    fixed=tuple(random.choice(choices) for _ in range(5))+(a,b)
    heads=[[[v]*6 for _ in range(2)] for _ in range(3)]
    profile=(fixed,(anchor,r,heads) if i%11 else None)
    op=('clear',) if i%41==4 else ('add',1,5) if i%37==1 else ('keep',)
    codec={}
    code=lambda q:codec.setdefault(q,len(codec))
    all_indices=runner.optimized(profile,op,code)
    for q,t in enumerate(runner.MENU):
        s=rt.decide64([profile],op,t)
        assert all_indices[q]==code(s)
        if t[0]>=0 and op[0]=='keep':
            old=fixed[5+t[0]]
            assert s in ((old,) if len(old)>1 or not profile[1] else (old,()) if old else (old,anchor))
            if t[6]==2 and old or t[6]==1 and not old:assert s==old
            if t[4]==2 and abs(round(v,10))<=rt.COST[t[5]]:assert s==old
        tested+=1
print('XGR exact randomized menu',tested)
