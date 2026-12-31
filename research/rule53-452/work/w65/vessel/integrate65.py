"""One fixed contract-facing policy, with a precommitted schedule for comparison only."""
if __package__ and __package__.startswith('spanver'):
    from . import neighbor65 as parent,frame65 as reference,resolve65b as semantic
else:
    from extend import neighbor65 as parent
    from bridge import frame65 as reference
    from clauses import resolve65b as semantic

BASE=(-1,0,*parent.BASE)
def menu():
    return [tuple(x) for x in [[-1, 0, -7, 0, 0.0, 0.0, 0], [0, 451, 2, 0, 0, 0.6, 0.0], [1, 451, 2, 0, 0, 0.6, 0.0], [1, 13, 0, 0, 0, 0.4, 0.0], [1, 3, -4, 0, 0.0, 0.0, 0], [1, 6, -1, 0, 0.0, 0.0, 0], [1, 25, 0, 0, 0, 0.8, 0.0], [1, 2, -5, 0, 0.0, 0.0, 0], [1, 226, 1, 0, 0, 0.0, 0.05], [1, 685, 3, 0, 0, 1.2, 0.0], [0, 13, 0, 0, 0, 0.4, 0.0], [0, 3, -4, 0, 0.0, 0.0, 0], [0, 6, -1, 0, 0.0, 0.0, 0], [0, 25, 0, 0, 0, 0.8, 0.0], [0, 2, -5, 0, 0.0, 0.0, 0], [0, 226, 1, 0, 0, 0.0, 0.05], [0, 685, 3, 0, 0, 1.2, 0.0]]]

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
    return parent.restore(raw,a,d,tuple(param[2:]),fast=fast)
