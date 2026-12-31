"""Controller self-test only. Real imports, subprocesses, clocks and inventory probes are forbidden."""
from pathlib import Path
import ast
import builtins
import csv
import dis
import json
import math
import os
import sys
import types
import traceback

HERE = Path(__file__).resolve().parent
assert HERE == Path('F:/Smarty_Chumkov_work/work/w65/timing')
assert sys.flags.no_site and sys.flags.isolated and not sys.flags.optimize and sys.dont_write_bytecode
assert Path(os.environ['TEMP']).resolve() == HERE / 'scratch'
assert len(sys.argv) == 2 and sys.argv[1].isalnum()
OUT = HERE / ('stub-' + sys.argv[1])
OUT.mkdir()


def guard(event, args):
    if event.startswith(('socket.', 'subprocess.', 'os.spawn', 'os.system')):
        raise RuntimeError(event)
    if event == 'import' and args[0].split('.')[0] in {
            'spanver', 'bench63', 'job63', 'bench62', 'bench_worker62', 'benchalt63', 'tools'}:
        raise RuntimeError('unexpected import')


sys.addaudithook(guard)
sys.path.insert(0, str(HERE))
import time65c as t
import binding65c as g


def refused(call, *args):
    try:
        call(*args)
    except (ValueError, FileExistsError, FileNotFoundError):
        return 1
    raise AssertionError('bad input was accepted')


def static_audit():
    data, selected = g.static_sources()
    # No real extracted code executed. Reject dependencies absent from the real namespace.
    common = set(vars(builtins)) | {'__name__', '__file__', 'CODE', 'ROOT', 'PLANS', 'Path', 'sys', 'os',
                                    'datetime', 'hashlib', 'statistics', 'json', 're', 'earlier',
                                    'timed', 'bench62', 'baseline', 'clean_extra'}
    labels = common | {key for names in selected.values() for key in names}
    def verify(code):
        for inst in dis.get_instructions(code):
            if inst.opname in {'LOAD_GLOBAL', 'LOAD_NAME'}:
                assert inst.argval in labels, (inst.argval, code.co_name)
        for value in code.co_consts:
            if isinstance(value, types.CodeType):
                verify(value)
    for key, names in selected.items():
        verify(compile(g.definitions(g.WORK/key, data[key], names), key, 'exec'))
    for kind, expected in [('', 'GLOBAL'), ('selection', 'SELECTION'), ('operations', 'OPS')]:
        folder = g.WORK / 'w63/plans' / kind
        r = g.strict((folder / 'registration.json').read_bytes())
        prior = g.literal(data['w63/code/ops63.py' if expected == 'OPS' else 'w63/code/common63.py'], expected)
        assert r['global_sha256'] == g.literal(data['w63/code/common63.py'], 'GLOBAL')
        assert r['plan_sha256'] == prior == g.digest((folder / 'plan.md').read_bytes())
    # Compiler sees the route helper text. No startup or invocation.
    compile(t.ROUTE, '<route>', 'exec')
    return selected


class Synthetic:
    def __init__(self, broken=False):
        self.broken = broken
        self.attempts = []

    def cases(self, arm):
        for i, (name, a, d) in enumerate(t.CHECK):
            n = max(a, d)
            yield dict(scenario=name, answer_chars=a, document_chars=d, kind='protocol' if i < 7 else 'varied',
                       section9=i < 6, limit={1000:.03, 10000:None, 50000:1., 2000000:60.}[n],
                       internal={1000:.025, 10000:None, 50000:.8, 2000000:45.}[n] if i < 6 else None)

    def pair(self, row):
        return 'a' * row['answer_chars'], 'b' * row['document_chars']

    def trial(self, root, proof, row, folder, optional):
        assert not optional and folder == OUT
        self.attempts.append((proof['series'], row['scenario']))
        a, d = self.pair(row)
        expected = [g.digest(x.encode()) for x in (a, d)]
        p = root / (row['scenario'] + '.json')
        stamp = g.put(p.with_suffix('.begin.json'), dict(input=expected, data=proof, case=row, fake=True))
        n = t.longest(row)
        gate = row['limit'] or .5
        samples = [gate] if n == 2000000 else [gate/2, gate/2, gate/2, gate, gate]
        if n == 1000:
            samples[-1] = math.nextafter(gate, math.inf)
        proc = dict(status='measured', process_cap=g.CAP, exit_code=0,
                    wall_ns=1, peak_committed_job=1, peak_committed_process=1)
        values = dict(fake=True, begin=stamp, data=proof, case=row, input=expected, process=proc, complete=True)
        if self.broken and row['scenario'] == 'answer-1000':
            proc.update(exit_code=None, status='timeout')
            values['complete'] = False
        else:
            x = dict(method=proof['method'], path=proof['path'], version=proof['python'] + ' stub',
                     answer_sha256=expected[0], document_sha256=expected[1], spans=0, runs=len(samples),
                     cold_seconds=gate, max_seconds=max(samples), median_seconds=samples[len(samples)//2],
                     samples_seconds=samples)
            if proof['arm'] != 'rule53':
                x.update(tokens=1, token_features=[0., .1, .2, .3, .4])
            if self.broken and row['scenario'] == 'answer-50000':
                x['path'] = 'wrong'
            if self.broken and row['scenario'] == 'distinct-document-50000':
                x['token_features'] = [0.]
            values.update(stats=x, warm_pass=None if not row['limit'] else max(samples) <= row['limit'],
                          cold_pass=None if not row['limit'] else gate <= row['limit'],
                          legacy_pass=None if not row['internal'] else max(samples) <= row['internal'],
                          cold_per_k=gate/(n/1000), warm_per_k=max(samples)/(n/1000))
        g.put(p, values)
        return values


def selector(bench, folder, abi, a, d):
    return dict(path='stream' if max(len(a), len(d)) > 24000 else 'ranker', version=g.ABI[abi],
                inputs=[g.digest(x.encode()) for x in (a, d)])


def sample(args, broken=False):
    folder = t.fresh(OUT, args.tag)
    assert refused(t.fresh, OUT, args.tag)
    g.put(folder/'launch.json', dict(fake=True))
    fake = Synthetic(broken)
    paths = {k:OUT for k in ('rule53','compact')}
    materials = {k: dict(zip='SYNTHETIC', variant='mock') for k in paths}
    seen = []
    result = t.campaign(folder, args, fake, dict(fake=True), materials, paths, selector, seen.append)
    assert len(fake.attempts) == len(set(fake.attempts))
    assert result['integrity_ok'] is (not broken)
    assert len(seen) == 2 * len(t.ordered(args))
    with (folder/'results.csv').open('r', encoding='utf8', newline='') as f:
        processed = list(csv.DictReader(f))
    assert len(processed) == len(fake.attempts) == result['attempts']
    if broken:
        assert result['valid_measurements'] == len(processed)-3
        assert (folder/'incomplete.json').exists() and not (folder/'complete.json').exists()
    else:
        for line in processed:
            assert line['complete'] == 'True'
            if line['scenario'] == 'answer-1000':
                assert line['cold_pass'] == 'True' and line['warm_pass'] == 'False'
                assert float(line['max_seconds']) > .03
            if line['scenario'] == 'answer-10000':
                assert line['cold_pass'] == line['warm_pass'] == line['legacy_pass'] == ''
            if line['arm'] == 'rule53':
                assert line['observed_path'] == line['expected_path'] and not line['tokens']
    return result


def main():
    checks = static_audit()
    preview = t.cli(['preview', '--tag', 'sample'])
    package = g.copy_dir(preview.package)
    compact, _ = g.compact_tree(package, preview.zip_sha256, preview.receipt_sha256)
    reference = g.open_archive(g.same_file(g.WORK/g.BASE, g.BASE_HASHES[g.BASE]), False)
    assert len(reference) == 85
    negative = refused(g.copy_dir, 'package/cache/../copy-1')
    negative += refused(g.compact_tree, package, '0'*64, preview.receipt_sha256)
    negative += refused(g.compact_tree, package, preview.zip_sha256, '0'*64)
    negative += refused(t.fresh, OUT, 'bad/name')
    dummy = OUT / 'fake-expanded'
    dummy.mkdir()
    g.store(dummy / 'fake', b'wrong')
    negative += refused(g.compare_tree, dummy, {'fake':g.digest(b'right')})
    negative += refused(g.compare_tree, dummy, {})
    assert not t.positive(float('inf')) and not t.positive(float('nan')) and not t.positive(True)
    before=g.same_file(HERE/'time65b.py','f98445ee2fcea7c5529abf3f65bab19d8fcc5c63db37f82dae67c81dd23257e2')
    after=Path(t.__file__).read_bytes()
    assert after==before.replace(b'binding65b',b'binding65c').replace(b'21a3b02f493541030e68fd02281cb9805967425e66f0a6460df7e49162fab0dd',b'ff8bab7b7088f9754f89891450230fb16b1ad7600a1f2240317c80298eea2042')
    registration=g.strict(g.same_file(HERE/'context/registration.json','642ec64d4dd313715e2018f4828ce2d030321f4179ee45076a2117dbb4c0e1c5'))
    for rel,sha in registration['inputs'].items():
        g.same_file(g.W65/rel,sha)
    large=g.copy_dir('package/integrated/i8a/copy-1')
    large_info, members = g.compact_tree(large,'7e0bbb6e8e549953fb823106b35961bd0458a3ff547efd9c45bdf9b34e194a2e','3e3637f10e368cd7ff7015c656a8bfc6ba62ea8e69d2343fbb43fbc94c538927')
    recipe=g.strict((large/'receipt.json').read_bytes())['recipe']
    context='spanver/context65.zlib'
    assert members[context]==recipe['scales']['context65']=='99d9a2d6804dfb29bd67cc3483da1d03b5f36a060dfa72e57de36d94604b0429'
    negative += refused(g.context_member,dict(members,**{context:'0'*64}),recipe)
    negative += refused(g.context_member,{k:v for k,v in members.items()if k!=context},recipe)
    negative += refused(g.context_member,members,dict(recipe,scales={}))
    negative += refused(g.context_member,members,dict(recipe,raw_context='0'*64))
    negative += refused(g.context_member,members,dict(recipe,raw_length=1))
    negative += refused(g.open_archive,(large/g.ARCHIVE).read_bytes(),False)
    p = sample(preview)
    assert p['engineering'] and p['attempts'] == 10
    f = sample(t.cli(['full', '--frozen', '--tag', 'samplefull', '--package', 'package/mock/copy-1',
                      '--zip-sha256', 'a'*64, '--receipt-sha256', 'b'*64]))
    assert not f['engineering'] and f['attempts'] == 44
    for group in f['groups']:
        assert group['cases'] == {'all':11, 'protocol6':6, 'extra':5, 'stress2M':5, 'nonstress':6}[group['group']]
        if group['group'] == 'protocol6':
            assert (group['warm_total'], group['cold_total'], group['legacy_total']) == (5,5,5)
        elif group['group'] == 'stress2M':
            assert (group['warm_total'], group['cold_total'], group['legacy_total']) == (5,5,3)
    bad = sample(t.cli(['preview', '--tag', 'faults', '--abis', '310']), broken=True)
    result = dict(stubs_only=True, timed=False, executed_product=False, executed_original_functions=False,
                  abi=sys.version.split()[0], status='passed', original_sources=checks,
                  compact_static=compact,context_static=large_info,baseline_static_files=len(reference), negative=negative,
                  mock_cases=[p['attempts'], f['attempts'], bad['attempts']],
                  expected_faults=bad['attempts'] - bad['valid_measurements'],
                  control_sha256=g.digest(Path(t.__file__).read_bytes()),
                  binding_sha256=g.digest(Path(g.__file__).read_bytes()),
                  check_sha256=g.digest(Path(__file__).read_bytes()))
    print('static and simulated only', g.put(OUT / 'tested.json', result))


if __name__ == '__main__':
    try:
        main()
    except BaseException:
        print('failed static or simulated only',
              g.put(OUT / 'failure.json', dict(detail=traceback.format_exc(), timed=False, executed_product=False)))
        raise
