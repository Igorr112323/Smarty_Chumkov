"""Verify exact segment selection, all tied branches and conservative switching."""
import itertools,json,sys,random
from pathlib import Path
D=Path(__file__).resolve().parent
assert sys.flags.no_site and sys.flags.isolated and sys.dont_write_bytecode and __debug__
sys.path.insert(0,str(D/'core'))
from spanver import xgq64 as rt
from spanver import xgn64 as prior

def complete(b,e,h,shape):
    cost,eta=shape
    best=0;answer=None
    for i in range(len(b)):
        for j in range(i+1,len(b)+1):
            if not any(h[i:j]):continue
            score=100*sum(b[i:j])-cost*(j-i)*rt.SCALE+eta*(e[i]+e[j])
            if score>best:
                best=score;answer=i,j,score
    return answer
def exhaustive():
    cases=positions=0
    levels=(-rt.SCALE,0,rt.SCALE)
    for n in (1,2,3):
        for body in itertools.product(levels,repeat=n):
            for ends in itertools.product(levels,repeat=n+1):
                for valid in itertools.product((False,True),repeat=n):
                    for mode in rt.SHAPES:
                        assert rt.best(body,ends,valid,mode)==complete(body,ends,valid,mode)
                        cases+=1;positions+=n
    rng=random.Random(8000064)
    for n in (4,5,7,13,24,62):
        for _ in range(50):
            b,e=[[rng.randint(-rt.SCALE,rt.SCALE) for _ in range(k)] for k in (n,n+1)]
            v=[rng.randrange(5)==0 for _ in b]
            for mode in rt.SHAPES:
                assert rt.best(b,e,v,mode)==complete(b,e,v,mode)
                cases+=1;positions+=n
    return cases,positions
def switches():
    active=((0,9),);q=((3,6),);other=((0,5),)
    scenarios=changes=0
    for mode,threshold in itertools.product(range(4),range(3)):
        recipe=(0,0,1,1,threshold,mode);e=rt.DEAD[threshold]
        for prev in ((),active,other):
            old=((),)*6+(prev,)
            for k,p,u,v in itertools.product((0,1,2,3),(-1.,0.,1.),(-2.,-e,e,2.),(-2.,-e,e,2.)):
                options=((q,k,p,u,v),None,None)
                out=rt.decide_one((old,active,options),recipe)
                expected=prev
                if k>=2 and p>0:
                    if prev==active:
                        if mode==3 and max(u,v)<-e:expected=()
                        elif mode!=2 and round(u-v,10)>e:expected=q
                    if not prev and mode in (1,2,3) and u>e:expected=q
                assert expected==out
                scenarios+=1;changes+=int(expected!=prev)
    assert 0<changes<scenarios
    return scenarios,changes
def main():
    assert len(set(rt.menu64()))==655
    assert rt.parent is prior
    cases,positions=exhaustive()
    scenarios,changes=switches()
    assert rt.overlap(((1,6),),((1,3),))==(3,6)
    assert rt.overlap((),((1,3),))==(0,1)
    assert not any(n in sys.modules for n in ('torch','scipy','numpy','sklearn'))
    print(json.dumps(dict(python=sys.version.split()[0],trials=cases,positions=positions,
                          branches=scenarios,changes=changes,menu=655)))
if __name__=='__main__':main()
