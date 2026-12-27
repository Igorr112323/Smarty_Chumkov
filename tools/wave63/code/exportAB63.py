from fitAB63 import load
import control63 as cal
STAGE='AB'
MODULES=('residual','scope','reach','dual','proof','control')
BODY="""def _decode_AB(a,b,w,z,e,model,r):
    import control63 as rt
    x,ch=rt.sample(a,b,w,e,model)
    return rt.decide(x,model,r),ch

def evidence(a,d,stage):
    import proof63 as rt
    return rt.statements(a,d)
"""
def parameters(item,key):
    m=load(key)
    k=cal.key(item['recipe'])
    return dict(m,limit={k:m['limit'][k]})
