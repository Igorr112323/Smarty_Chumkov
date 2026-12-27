from fitY63 import load
STAGE='AA'
MODULES=('residual','scope','reach','dual','proof')
BODY="""def _decode_AA(a,b,w,z,e,model,r):
    import proof63 as rt
    x,ch=rt.inputs(a,b,w,e,model)
    return rt.decide(x,r),ch

def evidence(a,d,stage):
    import proof63 as rt
    return rt.statements(a,d)
"""
def parameters(item,key):return load(key)
