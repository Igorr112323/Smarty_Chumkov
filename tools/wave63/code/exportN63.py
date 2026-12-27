"""N release selection. Carry exactly the requested fitted networks."""
from fitN63 import load
STAGE='N'
MODULES=('residual','joint')
BODY="""def _decode_N(a,b,w,z,e,model,r):
    import joint63 as rt
    sample,ch=rt.sample(a,b,w,e,model['theta'])
    return rt.decide(rt.partial(sample,model,r[0]),r),ch

def evidence(a,d,stage):
    import resolve63 as res
    return res.statements(a,d)
"""
def parameters(item,key):
    m=load(key)
    k=item['recipe'][0]
    return dict(theta=m['theta'],nets=m['nets'] if k==2 else {str(k):m['nets'][str(k)]})

