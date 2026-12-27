from fitT63 import load
STAGE='T'
MODULES=('residual','scope','reach','student','contrast')
BODY="""def _decode_T(a,b,w,z,e,model,r):
    import contrast63 as rt
    x,ch=rt.sample(a,b,w,e,model['theta'])
    return rt.decide(rt.apply(x,model,r),r),ch

def evidence(a,d,stage):
    import scope63 as rt
    return rt.statements(a,d)
"""
def parameters(item,key):
    g=load(key)
    a,b=item['recipe'][:2]
    h=str(3*a+b)
    return {'theta':g['theta'],'global':{h:g['global'][h]},'local':{str(b):g['local'][str(b)]}}
