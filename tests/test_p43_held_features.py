"""Public synthetic-only checks, no model or dataset reads."""
import unittest
from tools.p43_held_features import reconstruct, IDAbort

SHA = 'a'*64

def extract(answer, document):
    return {'rows':[{'start':0, 'end':0, 'head_vector':[1.,2.]}]}, []

class DontAccess(dict):
    def get(self, key, *args):
        if key != 'pair_id': raise AssertionError('unexpected field read before ID decision')
        return super().get(key,*args)

class TestReconstruction(unittest.TestCase):
    def setUp(self):
        self.events=[]
        self.log=lambda event, data:self.events.append((event,data))
    def test_valid_synthetic(self):
        rows=[{'pair_id':'fixture-a','model_output':'a','document_text':'b'},
              {'pair_id':'fixture-b','model_output':'c','document_text':'d'}]
        cache,r=reconstruct(rows,{'fixture-a','fixture-b'},{'fixture-val'},extract,self.log,source_member_sha256=SHA)
        self.assertEqual(set(cache),{'fixture-a','fixture-b'})
        self.assertEqual(r['held_records_retained'],2)
        self.assertFalse(r['mixed_feature_cache_opened'])
        self.assertEqual(len(r['output_feature_stream_sha256']),64)
        self.assertEqual(self.events[0][0],'features-intent')
        self.assertEqual(self.events[-1][0],'features-complete')
    def test_denied_id_never_reads_features(self):
        bad=DontAccess(pair_id='fixture-val')
        with self.assertRaises(IDAbort): reconstruct([bad],{'fixture-a'},{'fixture-val'},extract,self.log,source_member_sha256=SHA)
        self.assertEqual(self.events[-1][0],'ABORT-unapproved-or-duplicate-id')
    def test_unknown_id_rejected_before_any_row_value(self):
        with self.assertRaises(IDAbort): reconstruct([DontAccess(pair_id='unknown')],{'fixture-a'},set(),extract,self.log,source_member_sha256=SHA)
    def test_missing_or_duplicate_aborts(self):
        row={'pair_id':'a','model_output':'a','document_text':'b'}
        with self.assertRaises(IDAbort): reconstruct([row,row],{'a'},set(),extract,self.log,source_member_sha256=SHA)
        with self.assertRaises(IDAbort): reconstruct([],{'a'},set(),extract,self.log,source_member_sha256=SHA)
    def test_journal_failure_stops_before_extract(self):
        def fail(*args):raise OSError('fsync failed')
        def never(*args):raise AssertionError('must not extract')
        with self.assertRaises(OSError): reconstruct([{}],{'a'},set(),never,fail,source_member_sha256=SHA)

if __name__=='__main__':unittest.main()
