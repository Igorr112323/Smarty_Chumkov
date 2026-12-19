"""Frozen attention veto invariants on a fabricated three-token answer."""
import unittest
from spanver.probe32_policy import risk,METHODS
from spanver.veto28_policy import apply

class ProbeTest(unittest.TestCase):
    def setUp(self):
        self.signal=([[.15,.11]]*7,[[0,3],[4,8],[9,11]],[.01,.15,.95])
        self.off={'force':False}
        self.cfg={'method':'inside','cut':.20}

    def test_force_and_silence(self):
        self.assertFalse(risk({'force':True},[(0,3)],None))
        self.assertFalse(risk(self.off,[],None))

    def test_inclusive_ends(self):
        lo=risk(self.off,[(0,3)],self.signal)
        self.assertAlmostEqual(lo['inside'],.01)
        self.assertGreater(risk(self.off,[(0,4)],self.signal)['inside'],lo['inside'])
        self.assertAlmostEqual(risk(self.off,[(8,9)],self.signal)['inside'],.95)
        self.assertSetEqual(set(METHODS),set(lo))

    def test_no_token_retains_prediction(self):
        p=[(3,3)]
        self.assertEqual(apply(p,risk(self.off,p,self.signal),self.cfg),p)

    def test_whole_answer_or_silence(self):
        p=[(0,2),(9,10)]
        self.assertEqual(apply(p,risk(self.off,p,self.signal),self.cfg),p)
        q=[(0,2),(4,6)]
        self.assertEqual(apply(q,risk(self.off,q,self.signal),self.cfg),[])

if __name__=='__main__':unittest.main()
