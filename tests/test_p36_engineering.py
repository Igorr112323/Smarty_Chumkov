"""Only small authored fixtures: no datasets, model, training, VAL or HELD."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from spanver import update
from spanver.answer_risk import attach


class Contract(unittest.TestCase):
    def test_risk_does_not_mutate_existing_fields(self):
        obj = {'spans': [{'risk': .23}, {'risk': .61}], 'ai_share': .2, 'meta': {'x': 1}}
        self.assertEqual(attach(obj), {'spans': [{'risk': .23}, {'risk': .61}], 'ai_share': .2, 'meta': {'x': 1}, 'answer_risk': .61})
        self.assertEqual(attach({'spans': []})['answer_risk'], 0.)

    def test_lexical_api_contract(self):
        from spanver.module import verify
        from spanver.api import Handler
        a, d = 'Завод выпускает детали.', 'Завод выпускает детали.'
        expected = verify(a, d)
        got = Handler.payload(Handler.__new__(Handler), a, d)
        self.assertEqual(got['answer_risk'], expected['answer_risk'])
        self.assertEqual(got['spans'], expected['spans'])


class Update(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.current = self.root/'active'
        self.source = self.root/'new'
        for folder, version in ((self.current,'1'),(self.source,'2')):
            (folder/'spanver').mkdir(parents=True)
            (folder/'spanver/__init__.py').write_text('')
            (folder/'spanver/__main__.py').write_text("import sys\nprint('spanver " + version + "' if '--version' in sys.argv else '{\"spans\": [], \"ai_share\": 0}')\n")
            (folder/'weights').mkdir()
            (folder/'weights/model.bin').write_text('model-'+version)
            (folder/'config.json').write_text(version)
        self.expected = update.manifest(self.source)
        self.pin = self.root/'sha.json'
        self.pin.write_text(json.dumps(self.expected))

    def test_update_rollback_cli_and_all_files(self):
        old = update.manifest(self.current)
        run = subprocess.run([sys.executable,'-m','spanver','update','--current',str(self.current),'--candidate',str(self.source),'--sha256-manifest',str(self.pin)],capture_output=True,text=True)
        self.assertEqual(run.returncode, 0, run.stdout+run.stderr)
        self.assertEqual(update.manifest(self.current), self.expected)
        self.assertEqual(update.manifest(self.root/'active.previous'), old)
        run = subprocess.run([sys.executable,'-m','spanver','rollback','--current',str(self.current)],capture_output=True,text=True)
        self.assertEqual(run.returncode, 0, run.stdout+run.stderr)
        self.assertEqual(update.manifest(self.current), old)
        self.assertEqual(update.manifest(self.root/'active.rollback-replaced'), self.expected)

    def test_bad_hash_keeps_original_and_backup(self):
        before = update.manifest(self.current)
        (self.source/'config.json').write_text('tampered')
        with self.assertRaises(update.UpdateError): update.update(self.current,self.source,self.pin)
        self.assertEqual(update.manifest(self.current),before)
        self.assertEqual(update.manifest(self.root/'active.previous'),before)

    def test_failed_smoke_keeps_original(self):
        (self.source/'spanver/__main__.py').write_text("raise SystemExit(3)\n")
        self.pin.write_text(json.dumps(update.manifest(self.source)))
        before=update.manifest(self.current)
        with self.assertRaises(update.UpdateError): update.update(self.current,self.source,self.pin)
        self.assertEqual(update.manifest(self.current),before)
        self.assertEqual(update.manifest(self.root/'active.previous'),before)

    def test_corrupt_backup_rejected(self):
        update.update(self.current,self.source,self.pin)
        (self.root/'active.previous/config.json').write_text('corrupt')
        with self.assertRaises(update.UpdateError): update.rollback(self.current)
        self.assertEqual(update.manifest(self.current),self.expected)

    def test_nested_candidate_rejected(self):
        with self.assertRaises(update.UpdateError): update.update(self.current,self.current/'spanver',self.pin)

    def test_refuse_unsafe_symlink(self):
        if not hasattr(Path, 'symlink_to'): self.skipTest('no symlink support')
        try: (self.source/'linked').symlink_to(self.current/'config.json')
        except OSError: self.skipTest('symlinks not permitted')
        with self.assertRaises(update.UpdateError): update.manifest(self.source)

if __name__ == '__main__': unittest.main()
