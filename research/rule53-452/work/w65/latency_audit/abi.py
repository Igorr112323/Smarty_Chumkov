"""Locate ABI differences in isolated pure functions on the registered synthetic pairs."""
from pathlib import Path
from hashlib import sha256
import json
import sys
import zlib
from types import FunctionType

ROOT = Path(__file__).resolve().parent
assert ROOT == Path('F:/Smarty_Chumkov_work/work/w65/latency_audit')
assert len(sys.argv) in (3, 4)
run = sys.argv.pop(2)
older = sys.argv.pop(2) if len(sys.argv) == 3 else None
assert run in ('cp310a', 'cp312a')
assert older is None or (older.isalnum() and older.startswith('abi310'))
assert sha256((ROOT / 'check.py').read_bytes()).hexdigest() == '5a99248d772660ffdc786fd0e81d2cb419325a11d2edcdf666996eb265f7063d'
assert sha256((ROOT / 'abi-plan.md').read_bytes()).hexdigest() == '5e0fa509176e5a4ad40ceb27b4940b331e160287cc103d477b0f2e963d0483f0'
sys.path.insert(0, str(ROOT))
import check as q

source = ROOT / run
clean = (source / 'complete.json').read_bytes()
assert q.digest(clean) == {
    'cp310a': '593a3d315b8218a90b3c051fa8709ff4200b2230aee5244ac9a72fae9caf6d83',
    'cp312a': 'f4789587d42e473653e64ada41af8d1447bc91da4ca71d430ae29309ae433e5d'
}[run]
assert json.loads(clean)['abi'] == q.ABI
assert (q.ABI == '3.10.11') == (older is None)
for key, h in {**q.SOURCE,
               'literal': '4bc5cfd73cee27f218570c9e115e6f5eaa24f57727fb8d1ab0d2371d95d3e8ab',
               'plainfeat': q.SOURCE['feat65']}.items():
    if key not in ('evidence34', 'feat65'):
        assert q.digest((source / 'src/spanver' / (key + '.py')).read_bytes()) == h
sys.addaudithook(q.audited)
sys.path.insert(0, str(source / 'src'))
from spanver import compact_claims, literal, plainfeat


def serial(seq, start=0):
    for elem in seq:
        start += elem
    return start


ns = dict(vars(literal), sum=serial)
for name in ('shape', 'fast_features'):
    fn = getattr(literal, name)
    ns[name] = FunctionType(fn.__code__, ns, fn.__name__, fn.__defaults__)
pool = dict(tokens=[], words=[], summary=[], fast=[], diagnostic=[])
digest = sha256()
for answer, document in q.pairset():
    words = compact_claims.align(answer, document)
    tokens = list(plainfeat.iter_tokens(answer, document))
    summary = plainfeat.summary(answer, document)
    numeric = literal.fast_features(answer, document)
    altered = ns['fast_features'](answer, document)
    pool['tokens'].append(tokens)
    pool['words'].append(words)
    pool['summary'].append(summary)
    pool['fast'].append(numeric)
    pool['diagnostic'].append(altered)
    digest.update(repr((numeric, summary, tokens, *words)).encode())
assert digest.hexdigest() == json.loads(clean)['synthetic_digest']
data = zlib.compress(json.dumps(pool, separators=(',', ':'), allow_nan=False).encode())
q.emit(q.OUTPUT / 'values.zlib', data)


def difference(x, y):
    out = dict(pairs_with_differences=0, different_floats=0, floats=0, max_absolute_error=0.)
    def count(a, b):
        assert type(a) is type(b)
        if isinstance(a, float):
            out['floats'] += 1
            if a.hex() != b.hex():
                out['different_floats'] += 1
                out['max_absolute_error'] = max(out['max_absolute_error'], abs(a-b))
        elif isinstance(a, (tuple, list)):
            assert len(a) == len(b)
            for left, right in zip(a, b):
                count(left, right)
        elif isinstance(a, dict):
            assert list(a) == list(b)
            for key in a:
                count(a[key], b[key])
        else:
            assert a == b
    assert len(x) == len(y)
    for p1, p2 in zip(x, y):
        prior = out['different_floats']
        count(p1, p2)
        if prior != out['different_floats']:
            out['pairs_with_differences'] += 1
    return out


report = {'abi': q.ABI, 'values': q.digest(data), 'pairs': len(pool['words']),
          'script': q.digest(Path(__file__).read_bytes()), 'source': q.digest(clean),
          'local_fast_vs_diagnostic': difference(pool['fast'], pool['diagnostic'])}
if older:
    reference = ROOT / older
    old_data = (reference / 'values.zlib').read_bytes()
    receipt = json.loads((reference / 'abi.json').read_bytes())
    assert receipt['abi'] == '3.10.11' and receipt['values'] == q.digest(old_data)
    assert receipt['script'] == report['script']
    old, now = [json.loads(zlib.decompress(v)) for v in (old_data, data)]
    report['baseline'] = q.digest((reference / 'abi.json').read_bytes())
    report['between_versions'] = {k: difference(old[k], now[k]) for k in old}
    report['baseline_vs_diagnostic'] = difference(old['fast'], now['diagnostic'])
q.record('abi.json', report)
print(json.dumps(report, indent=1))
