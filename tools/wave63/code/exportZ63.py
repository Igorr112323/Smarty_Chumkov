from fitZ63 import load
STAGE='Z'
MODULES=('residual','scope','reach','student','dual','guide')
BODY="""def _decode_Z(a,b,w,z,e,model,r):
    import guide63 as rt
    x,ch=rt.sample(a,b,w,e,model)
    return rt.decide(rt.apply(x,model,r[0]),r),ch

def evidence(a,d,stage):
    import scope63 as rt
    return rt.statements(a,d)
"""
def parameters(item,key):
    m=load(key)
    k=str(item['recipe'][0])
    return dict(theta=m['theta'],conditional=m['conditional'],learner={k:m['learner'][k]})
