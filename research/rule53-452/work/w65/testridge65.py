"""Synthetic tests for the paired utility of a boundary change."""
import copy,math,hashlib
from ridge import borders65 as z,solve65 as learn
import numpy as np
class Mimic:
    @staticmethod
    def logits(rec,rank,head):
        assert rank==2 and head==3
        return [.2]
    @staticmethod
    def _risk_matrix(rec,rows):
        assert all(len(x)==1 for x in rows)
        return rows
    @staticmethod
    def _expected(logits,layout,v,matrix):
        assert logits==[.2] and v in (-1.,1.) and layout==[1.]
        return [(v*.1,.6,.5,.4)for _ in matrix]
class View:
    def __init__(self,sents):
        self.sentences=sents
    def wu(self,t):
        return .87 if 'да'==t else .12
def main():
    assert z.rel((0,9),(3,12))==(7/13,.7,.7,0.)
    assert z.rel((0,0),(1,1))==(0.,0.,0.,0.)
    assert z.positions('я',(0,0),[],[])==((0,0),)
    a='☁. да да 🦢'
    x=(3,7)
    old=[(0,0,.75),(3,4,.1),(6,7,.5),(9,9,.2)]
    groups=[(0,0,'☁'),(3,4,'да'),(6,7,'да'),(9,9,'🦢')]
    sents=[(l,h,View([]).wu(t))for l,h,t in groups]
    raw=copy.deepcopy((a,x,old,groups))
    assert z.high(sents,x)==(3,4) and z.high(old,x)==(0,0)
    expected=((3,7),(0,9),(0,0),(3,4),(0,7),(6,7),(9,9),(0,4),(3,9),(6,9))
    assert z.positions(a,x,old,sents)==expected,z.positions(a,x,old,sents)
    long='да '*80
    assert len(z.positions(long,(6,7),[],[(k,k+1,.4)for k in range(0,len(long),3)]))==32
    rec=([(l,h) for l,h,_ in groups],[(i*.01,)*42 for i in range(4)],[],[[1.]])
    left=z.describe(a,x,.6,((.2,.03,.1),old),View(groups),rec,{'xx':[2,3]},Mimic)
    right=z.describe(a,x,.6,((.2,.03,.1),old),View(groups),rec,{'locator':(None,(2,[0,3]))},Mimic)
    assert left==right and left[0]==expected and all(len(y)==91 for y in left[1])
    assert raw==(a,x,old,groups)
    rows=[(left[1],[(0.,0.,0.)]*len(expected),1.)]
    m,l=learn.solve(rows)
    assert all(not any(row)for head in m['coefs']for row in head)
    assert not np.asarray(z.infer(left[1],m)).any()
    for j in range(1,9):
        y=[tuple(float((i+k)%j==0)for k in range(3))for i in range(len(expected))]
        rows.append((left[1],y,1./j))
    m,l=learn.solve(rows)
    assert (m,l)==learn.solve(rows)
    assert all(n>0 for n in l['varying'])
    for i in range(2):
        assert z.infer(left[1],m)[i]==z.infer(left[1][::-1],m)[i][::-1]
    print('Synthetic, unchanged inputs, both XX forms, 32 cap, order, gradient, zero targets OK',l)
if __name__=='__main__':main()
