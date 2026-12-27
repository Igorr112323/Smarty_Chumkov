from fitY63 import load
STAGE='AF'
MODULES=('residual','scope','reach','dual','proof','temporal')
BODY="""def _decode_AF(a,b,w,z,e,model,r):
    import temporal63 as rt
    x,ch=rt.inputs(a,b,w,e,model)
    return rt.decide(x,r),ch

def evidence(a,d,stage):
    import temporal63 as rt
    return rt.statements(a,d)
"""
def parameters(item,key):return load(key)
