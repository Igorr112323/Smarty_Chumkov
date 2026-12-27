from fitR63 import load
STAGE='R'
MODULES=('residual','scope','reach','student')
BODY="""def _decode_R(a,b,w,z,e,model,r):
    import student63 as rt
    x,ch=rt.student_input(a,b,w,e,model['theta'])
    return rt.decide(rt.outputs(x,model,r[0]),r),ch

def evidence(a,d,stage):
    import scope63 as rt
    return rt.statements(a,d)
"""
def parameters(item,key):
    m=load(key)
    k=item['recipe'][0]
    return dict(theta=m['theta'],pairs={k:m['pairs'][k]})
