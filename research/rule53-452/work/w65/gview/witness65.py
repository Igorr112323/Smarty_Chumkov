"""A second reading of neighboring words. Only the selected XGP recipe is permitted."""
import math
if __package__ and __package__.startswith('spanver'):
    from . import xgp64 as rt
else:
    from xgpcore import xgp64 as rt
RECIPE=(0,0,1,0,1,1,2,0)
def evidence(a,d,weights):
    assert tuple(weights['recipe'])==RECIPE
    profiles,op=rt.generate64(a,rt.prep64(d,a),weights)
    result=rt.decide64(profiles,op,RECIPE)
    assert all(0<=lo<=hi<len(a) for lo,hi in result)
    eta=None
    if len(profiles)==1:
        records,extra=profiles[0]
        if extra and len(records[5])<=1:
            x,r,deltas,alternatives=extra
            eta=round((r if records[5] else -r)+rt.ALPHA[1]*deltas[1][0],10)
    support=None if eta is None else .5+.5*math.tanh(eta)
    return tuple((int(l),int(h))for l,h in result),op[0],support
