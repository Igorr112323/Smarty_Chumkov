"""Cross-test independent postprocessor on synthetic counts only. No calls to source()."""
from control66 import *
import ast,itertools,random
from fractions import Fraction as F
PROGRAM='f028c42e85667f7989123db077f34f1c9e2b3154249e8da395900ef588c7fe7b'
GRID='91aa4ad33388702bc63b0fce52afc4e1b3e8289b572d77e49c8dc19866240361'
pin(R/'orderstudy66.py',PROGRAM)
from orderstudy66 import st,alg,check,m
check('520b3e3f12e6680b074537fdab55a7469777db176ed08fcb47548c7b73f0141d')
src=pin(R/'report/grid66.py',GRID)
nodes=[f for f in ast.parse(src.read_bytes()).body if isinstance(f,ast.FunctionDef)and f.name in
       ('frac','metrics','compact','key','p11','fixed_grid')]
assert len(nodes)==6
space=dict(F=F,itertools=itertools)
exec(compile(ast.Module(body=nodes,type_ignores=[]),str(src),'exec'),space)
for name,engine in [('learn',st),('ordered',alg)]:
    menu,pools=space['fixed_grid'](name)
    assert encode(menu)==encode(engine.MENU)and encode(pools)==encode(engine.POOLS)
rng=random.Random(117812)
def sample():
    x=[rng.randrange(22001)for i in range(25)]
    x[3]=x[7]=x[11]=0
    return x
queue=[[0]*25,[1]*25]+[sample()for j in range(2048)]
for i,row in enumerate(queue):
    left=space['metrics'](row)
    assert (left[0],left[3],left[4],*left[5:8],left[2],left[1])==m.scores(m.unvec(row))
    assert space['p11'](left,i)==st.token_order(row,i)
    for points in ([row],[row,queue[i-1]]):
        k=space['key']([space['compact'](space['metrics'](v))[2]for v in points],i)
        assert k==m.priority(points,i)
rec=dict(utc=now(),program=sha(Path(__file__)),driver=PROGRAM,checker=GRID,positions=[len(st.MENU),len(alg.MENU)],
         seed=117812,synthetic=len(queue),policy_matches=2*len(queue),token_matches=len(queue),model_fits=0)
print('Agreement',seal(R/'report/crosscheck.json',rec),rec['policy_matches'],rec['token_matches'])
