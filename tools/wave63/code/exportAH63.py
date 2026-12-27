from fitAH63 import load
STAGE='AH'
MODULES=('residual','scope','reach','dual','proof','temporal','latent')
BODY="""def _decode_AH(a,b,w,z,e,model,r):
    import latent63 as rt
    x,ch=rt.collect(a,b,w,e,model)
    return rt.decide(rt.apply(x,model),r),ch

def evidence(a,d,stage):
    import temporal63 as rt
    return rt.statements(a,d)
"""
def parameters(item,key):return load(key)
