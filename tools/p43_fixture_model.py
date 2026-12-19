"""One public synthetic feature reconstruction; not an acceptance runner."""
import hashlib, json, os, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT))
from spanver import ensemble, model_features
from tools.p42_canary import Canary, Journal, AccessAbort
from tools.p43_held_features import reconstruct

fixture=(ROOT/'tests/fixtures/p42-public-held.jsonl').resolve()
denied=(ROOT/'tests/fixtures/p43-VAL-denied.jsonl').resolve()
weights=Path('/tmp/p43-encoder')
expected='0c9bc782f0395f436c3de02adf16e91db3d2ae4240831b1bcf59af3f62862cf0'
assert model_features.weights_sha(weights)==expected
bundle=model_features.load_model(weights)
bundle['torch'].set_num_threads(1)
# Exercise initialization only with independently authored text before guard.
ensemble.feature_table(bundle,'Учебный текст.','Учебный текст.')
journal=Journal(ROOT/'out/p43-fixture/journal.jsonl')
try:
    with Canary([fixture],[denied],journal) as guard:
        try: open(denied,encoding='utf-8')
        except AccessAbort: pass
        else: raise AssertionError('VAL path must abort')
        with open(fixture,encoding='utf-8') as f: rows=[json.loads(line) for line in f if line.strip()]
        cache,summary=reconstruct(rows,{'public-example-1'},{'fixture-val'},
             lambda a,d: ensemble.feature_table(bundle,a,d),
             lambda name,data:journal.record(name,json.dumps(data,sort_keys=True)),
             source_member_sha256='0'*64) # fixture marker, not a claimed file SHA
        assert guard.opened==guard.allow and list(cache)==['public-example-1']
finally: journal.close()
result={'scope':'public synthetic fixture only, no dataset/VAL/HELD', 'feature_encoder_sha256':expected,
        'feature_stream_sha256':summary['output_feature_stream_sha256'], 'records':summary['held_records_retained'],
        'guard_opened_exact':True,'denied_val_path':'ABORT','mixed_feature_cache_opened':False,
        'held_only_path_ready':False,'note':'Single fixture only; no three-arm inference or actual corpus.'}
Path('out/p43-fixture/result.json').write_text(json.dumps(result,indent=2)+'\n')
print('::notice title=P43-Synthetic-Features::'+json.dumps(result,separators=(',',':')))
