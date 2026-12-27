"""AB. The operating point is fitted on A-only, cross-fitted document components."""
import proof63 as ctl
import reach63 as q
import ground63 as base
BASES=(0,1,2,3)
FORMS=((.2,3),(.2,0),(.4,3),(.5,0))
def sample(a,b,w,e,model):
    (bounds,m,g,v,_,_,events),ch=ctl.inputs(a,b,w,e,model)
    return (bounds,m,tuple(round(1_000_000*g[j]) for j in BASES),v,events),ch
def action(state,form,policy,on):
    b,m,_,v,e=state
    raw=()
    if on:
        cut,mode=FORMS[form]
        raw=base.offsets(b,q.options(b,v,cut,m)[mode])
    return ctl.agree(raw,m,e,policy)
def key(recipe):return '-'.join(str(z) for z in recipe)
def decide(state,model,r):
    j,f,p,u,h,k=r
    threshold=model['limit'][key(r)]
    return action(state,f,p,2*state[2][j]>=threshold)
