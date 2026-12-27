from fitAI63 import load
STAGE='AI'
MODULES=('residual','scope','reach','dual','proof','temporal','latent','cost','quadratic','committee')
BODY="""def _decode_AI(a,b,w,z,e,model,r):
    import committee63 as rt
    x,ch=rt.collect(a,b,w,e,model)
    return rt.decide(x,r),ch

def evidence(a,d,stage):
    import temporal63 as rt
    return rt.statements(a,d)
"""
def parameters(item,key):return load(key)
