from trainS63 import load
STAGE='S'
MODULES=('residual','scope','reach','memory','stack')
BODY="""def _decode_S(a,b,w,z,e,model,r):
    import stack63 as rt
    x,ch=rt.inputs(a,b,w,e,model['theta'])
    return rt.decide(x,r),ch

def evidence(a,d,stage):
    import scope63 as rt
    return rt.statements(a,d)
"""
def parameters(item,key):return dict(theta=load(key)['theta'][:9+item['recipe'][0]])

