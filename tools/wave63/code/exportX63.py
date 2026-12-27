from fitX63 import load
STAGE='X'
MODULES=('residual','scope','reach','student','switch')
BODY="""def _decode_X(a,b,w,z,e,model,r):
    import switch63 as rt
    x,ch=rt.sample(a,b,w,e,model['theta'])
    return rt.decide(rt.apply(x,model),r),ch

def evidence(a,d,stage):
    import scope63 as rt
    return rt.statements(a,d)
"""
def parameters(item,key):return load(key)
