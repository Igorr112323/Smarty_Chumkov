from fitV63 import load
STAGE='V'
MODULES=('residual','scope','reach','vote')
BODY="""def _decode_V(a,b,w,z,e,model,r):
    import reach63 as rt
    import vote63 as vt
    p,ch=rt.inputs(a,b,w,e,model['theta'])
    return vt.decide(vt.aggregate(p,model['bank']),r),ch

def evidence(a,d,stage):
    import scope63 as rt
    return rt.statements(a,d)
"""
def parameters(item,key):
    g=load(key)
    return dict(theta=g['theta'],bank=g['banks'][item['recipe'][0]])
