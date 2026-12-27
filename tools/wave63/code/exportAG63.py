from fitAG63 import load
import quadratic63 as rt
STAGE='AG'
MODULES=('residual','scope','reach','dual','proof','cost','quadratic')
BODY="""def _decode_AG(a,b,w,z,e,model,r):
    import quadratic63 as rt
    x,ch=rt.collect(a,b,w,e,model)
    return rt.decide(rt.apply(x,model),r),ch

def evidence(a,d,stage):
    import proof63 as rt
    return rt.statements(a,d)
"""
def parameters(item,key):
    m=load(key)
    name=rt.code(*item['recipe'][:3])
    return dict(m,coef={name:m['coef'][name]})
