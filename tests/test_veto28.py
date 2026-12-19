"""Unit invariants for the answer veto, without training or protected inputs."""
import unittest
from spanver.veto28_policy import apply,risk
from spanver.proof30_policy import risk as evidence
from spanver.clean29_policy import risk as conditional

class VetoTest(unittest.TestCase):
    def setUp(self):
        self.p=[(2,6),(12,23)]
        self.rule={'method':'risk','cut':.20}

    def test_whole_answer_including_tie(self):
        self.assertEqual(apply(self.p,{'risk':.2},self.rule),[])
        self.assertEqual(self.p,[(2,6),(12,23)])

    def test_high_risk_keeps_every_coordinate(self):
        self.assertEqual(apply(self.p,{'risk':.201},self.rule),self.p)

    def test_silent_remains_silent(self):
        self.assertEqual(apply([],{'risk':.90},self.rule),[])

    def test_no_policy_is_identity(self):
        self.assertEqual(apply(self.p,{'risk':.001},None),self.p)

    def test_forced_evidence_survives(self):
        state={'force':self.p}
        for scores in (risk(state,None,None),conditional(state,None),evidence(state,self.p,None)):
            self.assertEqual(scores,{})
            self.assertEqual(apply(self.p,scores,self.rule),self.p)

    def test_unrelated_text_does_not_create_a_candidate(self):
        self.assertEqual(evidence({'force':None},[],None),{})

    def test_weak_source_blocks_factual_veto(self):
        state={'force':None,'pure':False,'prior':.5}
        good=[0,30,1.,1.,1.,1.,0.,.98,.01,.02,.02,.99]
        bad=[31,59,0.,0.,0.,0.,1.,.05,.08,.08,.06,.05]
        self.assertLess(evidence(state,self.p,[good])['whole'],evidence(state,self.p,[good,bad])['whole'])

if __name__=='__main__':unittest.main()
