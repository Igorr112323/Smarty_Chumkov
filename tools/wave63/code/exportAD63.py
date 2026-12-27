from fitAD63 import load
STAGE='AD'
MODULES=('residual','scope','reach','dual','proof','gain')
BODY="""def _decode_AD(a,b,w,z,e,model,r):
    import gain63 as rt
    x,ch=rt.state(a,b,w,e,model)
    return rt.decide(rt.apply(x,model),r),ch

def evidence(a,d,stage):
    import proof63 as rt
    return rt.statements(a,d)
"""
def parameters(item,key):
    m=load(key)
    w=item['recipe'][2]
    if not w:m['second']=m['first']
    if w==1.:m['first']=m['second']
    return m
