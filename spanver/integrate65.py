"""One fixed contract-facing policy, with a precommitted schedule for comparison only."""
from . import neighbor65 as parent,frame65 as reference,resolve65b as semantic
BASE=(-1,0,*parent.BASE)
class Evidence:
    def __init__(self,raw,a,d,fast):
        self.old=parent.Evidence(raw,a,d,fast)
        self.special=semantic.decide(a,d,self.old.pipe.first)
    def use(self,param):
        if param[0]==1 and self.special is not None:return self.special
        return self.old.use(tuple(param[2:]))
def restore(raw,a,d,param,*,fast):
    if param[0]==1:
        choice=semantic.decide(a,d,reference.distinct(raw,a,d))
        if choice is not None:return choice
    from .evidence34 import _post66
    with _post66(a,d):
        return parent.restore(raw,a,d,tuple(param[2:]),fast=fast)
