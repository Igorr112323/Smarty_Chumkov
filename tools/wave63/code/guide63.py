"""Z. Deployment uses only two small estimators, no external encoder or teacher."""
import student63 as st
import dual63 as du
import reach63 as q
import resolve63 as res
import ground63 as base

def sample(a,b,w,e,model):
    (bounds,m,g,v,coeff,parts),ch=st.student_input(a,b,w,e,model['theta'])
    (_,_,z,_,mean,local),_=du.inputs(a,b,w,e,model)
    rates=(.9*z[1]+.1*mean[3],.9*z[2]+.1*mean[0],.75*z[1]+.25*mean[0],g[0])
    x=coeff+base._fixed(z+mean)
    units=[u+base._fixed(new+mean+z) for u,new in zip(parts,zip(*local))]
    return (bounds,m,rates,v[0],x,units),ch
def apply(raw,model,only=None):
    b,m,rate,v,x,u=raw
    values={}
    for j in ((only,) if only is not None else (0,1)):
        wide,narrow=model['learner'][str(j)]
        values[j]=(st.blend(wide,x),tuple(st.blend(narrow,t) for t in u))
    return b,m,rate,v,values
def decide(data,r):
    j,k,mix,c,w,cut,mode=r
    b,m,z,v,y=data
    t,h=y[j]
    out=()
    if (1-mix)*z[k]+mix*(.20+t)>=c:
        values=du.blend(v,h,w)
        out=base.offsets(b,q.options(b,values,cut,m)[mode])
    return res.harmonize(out,m,0)
