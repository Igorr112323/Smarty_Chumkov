import unittest
import numpy as np
from tools.tail33_fit import objective,neighbors
from spanver.tail33_policy import risk,METHODS

class TailTest(unittest.TestCase):
    def test_gradient_at_and_away_from_tie(self):
        gen=np.random.default_rng(42)
        X=gen.normal(size=(25,10))/4
        K=X@X.T
        for p in [1.,.1]:
            args=K,np.arange(14),np.arange(14,25),np.linspace(1.,2.,25),p
            direction=gen.normal(size=25)
            for a in [np.zeros(25),gen.normal(size=25)*.1]:
                score,grad=objective(a,*args)
                if not a.any():self.assertAlmostEqual(score,1.)
                step=direction*1e-6
                num=(objective(a+step,*args)[0]-objective(a-step,*args)[0])/2e-6
                self.assertAlmostEqual(num,grad@direction,places=5)

    def test_direction(self):
        d=np.array([[0,1],[1,0],[0,1],[1,0]],float)
        prob=neighbors(d,np.array([True,False]),np.ones(2))
        self.assertTrue(np.all(prob[0,:3]>prob[1,:3]))

    def test_protection(self):
        self.assertFalse(risk({'force':True},[(0,10)],None))
        self.assertFalse(risk({'force':False},[],None))
        vals=risk({'force':False},[(1,5)],[.85]+[.1]*9)
        self.assertEqual(set(vals),set(METHODS))
        self.assertGreaterEqual(vals['protect'],vals['uniform'])

if __name__=='__main__':unittest.main()
