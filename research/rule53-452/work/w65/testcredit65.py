"""Synthetic-only input validation before fitting."""
from assess65 import lexical_session
from credit import contrast65 as c,solve65 as m
from testpair65b import synthetic_fast
import math,random
def run():
    rng=random.Random(8725)
    rows=[]
    for i in range(156):
        a=('В деревянном доме у реки проживают '+str(25+i)+' человек. ')*(i%7+1)
        d=('В доме у большой реки проживали 25 человек, работала лавка. '*(i%12))+'В конце года в городе открылся рынок.'
        k=(0,len(a)//2)
        with lexical_session():
            view=c.old.dual.gate.sup.Support(a,d)
            scores=c.ev.fast_scores(c.old.dual.evidence(a,d),synthetic_fast(a,d,rng.uniform(-3.,3.)))
            x=c.vector(a,d,d,k,rng.random(),scores,view)
            assert len(x)==98 and all(math.isfinite(x0) for x0 in x)
        rows.append((x,(i%2,i%5==0,i%7==0,rng.random(),rng.random()),1./(1+i%2)))
    t=c.local([],[],16,0,0)
    assert len(t)==28 and set(t)=={0.}
    # Use actual words with multiple copies and track support under block exclusion.
    lhs=list(c.atoms('Синий тент возле причала. Белый тент для павильона.'))
    one=c.local(lhs,lhs,16,0,40)
    two=c.local(lhs,lhs*10,16,0,40)
    assert one[0]==two[0]==1 and one[4]==1 and two[4]==0
    model,notes=m.solve(rows)
    assert (model,notes)==m.solve(rows)
    for k in range(4):
        assert all(0.<=v<=1. for x,_,_ in rows for v in c.posterior(x,model,k))
    assert len(model['heads'])==4
    print('Synthetic',len(rows),'heads',len(notes['fits']),max(x['error']for x in notes['fits']))
if __name__=='__main__':run()
