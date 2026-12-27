from factory63 import readmodel
STAGE='O'
MODULES=('scope',)
BODY="""def _decode_O(a,b,w,z,e,model,r):
    import scope63 as rt
    x,ch=rt.inputs(a,b,w,e,model['theta'])
    return rt.decide(x,r),ch

def evidence(a,d,stage):
    import scope63 as rt
    return rt.statements(a,d)
"""
def parameters(item,key):return dict(theta=readmodel('A',key)['theta'])

