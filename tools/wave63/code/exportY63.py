from fitY63 import load
STAGE='Y'
MODULES=('residual','scope','reach','dual')
BODY="""def _decode_Y(a,b,w,z,e,model,r):
    import dual63 as rt
    x,ch=rt.inputs(a,b,w,e,model)
    return rt.decide(x,r),ch

def evidence(a,d,stage):
    import scope63 as rt
    return rt.statements(a,d)
"""
def parameters(item,key):return load(key)
