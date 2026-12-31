"""Run the pinned Windows timing protocol from the w65 clean packages."""
import argparse
import csv
import hashlib
import io
import json
import math
import os
from pathlib import Path
import re
import statistics
import subprocess
import sys
import traceback

HERE = Path(__file__).resolve().parent
if HERE != Path('F:/Smarty_Chumkov_work/work/w65/timing'):
    raise RuntimeError('unexpected timing root')
sys.path.insert(0, str(HERE))
if hashlib.sha256((HERE / 'binding65b.py').read_bytes()).hexdigest() != \
        '21a3b02f493541030e68fd02281cb9805967425e66f0a6460df7e49162fab0dd':
    raise RuntimeError('binding65b digest')
import binding65b as g

ROUTE = r'''
import hashlib,json,os,sys
from pathlib import Path
assert sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode and not sys.flags.optimize
root=Path.cwd().resolve()
sys.path.insert(0,str(root))
from spanver import evidence34
assert Path(evidence34.__file__).resolve()==root/'spanver/evidence34.py'
assert 'spanver.product' not in sys.modules
a,d=json.loads(sys.stdin.buffer.read())
path=evidence34.route(a,d)
assert 'spanver.product' not in sys.modules
print(json.dumps(dict(version=sys.version.split()[0],path=path,
    inputs=[hashlib.sha256(x.encode()).hexdigest() for x in (a,d)]),allow_nan=False))
'''
PLAIN = ('alignment', 'ranker', 'stream', 'forest')
# This table only rejects drift. All measured rows and limits come from bench63.cases.
CHECK = (('answer-1000', 1000, 1000), ('answer-10000', 10000, 5000),
         ('answer-50000', 50000, 5000), ('answer-2000000', 2000000, 5000),
         ('document-2000000-short-answer', 1000, 2000000),
         ('document-2000000-answer-2000000', 2000000, 2000000),
         ('document-50000-short-answer', 1000, 50000),
         ('distinct-document-1000', 1000, 1000), ('distinct-document-50000', 1000, 50000),
         ('distinct-document-2000000', 1000, 2000000), ('distinct-both-long', 2000000, 2000000))
COLUMNS = ('tag mode series arm python variant zip scenario kind section9 stress answer_chars '
           'document_chars limit internal method expected_path observed_path tokens token_features spans '
           'complete status issue cold_seconds runs warm1 warm2 warm3 warm4 warm5 median_seconds '
           'max_seconds cold_pass warm_pass legacy_pass cold_per_k warm_per_k wall_ns peak_committed_process '
           'peak_committed_job begin_sha256 result_sha256 answer_sha256 document_sha256').split()
SUMMARY = ('series group cases completed cold_pass cold_total warm_pass warm_total legacy_pass legacy_total').split()


def cli(argv):
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest='mode', required=True)
    preview = sub.add_parser('preview', help='Engineering subset at 1k and 50k')
    full = sub.add_parser('full', help='After freeze only, four serial series of eleven')
    for group in (preview, full):
        group.add_argument('--tag', required=True)
    preview.add_argument('--arms', choices=['compact', 'rule53', 'both'], default='compact')
    preview.add_argument('--abis', choices=['310', '312', 'both'], default='both')
    preview.set_defaults(package=g.PREVIEW, zip_sha256=g.BASE_HASHES['w65/' + g.PREVIEW + '/' + g.ARCHIVE],
                         receipt_sha256=g.BASE_HASHES['w65/' + g.PREVIEW + '/receipt.json'], frozen=False)
    full.add_argument('--frozen', required=True, action='store_true')
    full.add_argument('--package', required=True)
    full.add_argument('--zip-sha256', required=True)
    full.add_argument('--receipt-sha256', required=True)
    full.set_defaults(arms='both', abis='both')
    args = p.parse_args(argv)
    for key in ('zip_sha256', 'receipt_sha256'):
        value = getattr(args, key).lower()
        g.ensure(re.fullmatch(r'[a-f0-9]{64}', value), key)
        setattr(args, key, value)
    return args


def fresh(parent, tag):
    g.ensure(re.fullmatch('[A-Za-z0-9][A-Za-z0-9_-]{0,47}', tag) and
             not re.fullmatch('(con|aux|prn|nul|com[0-9]|lpt[0-9])', tag, re.I), 'invalid tag')
    parent.mkdir(exist_ok=True)
    g.regular(parent, True)
    directory = parent / tag
    directory.mkdir()
    return directory


def ordered(args):
    return [(family, abi, 'compact' + abi if family == 'compact' else 'rule53')
            for family in ('compact', 'rule53') if args.arms in ('both', family)
            for abi in ('310', '312') if args.abis in ('both', abi)]


def longest(case):
    return max(case['answer_chars'], case['document_chars'])


def cases(bench, arm, mode):
    rows = list(bench.cases(arm))
    g.ensure(len(rows) == 11, 'case count drift')
    for index, (row, known) in enumerate(zip(rows, CHECK)):
        g.ensure((row['scenario'], row['answer_chars'], row['document_chars']) == known, 'fixture drift')
        g.ensure(row['section9'] is (index < 6) and row['kind'] == ('protocol' if index < 7 else 'varied'),
                 'fixture class drift')
        n = longest(row)
        g.ensure(row['limit'] == {1000: .03, 10000: None, 50000: 1., 2000000: 60.}[n], 'session limit drift')
        expected = {1000: .025, 10000: None, 50000: .8, 2000000: 45.}[n] if index < 6 else None
        g.ensure(row['internal'] == expected, 'protocol limit drift')
    return rows if mode == 'full' else [r for r in rows if longest(r) in (1000, 50000)]


def route(bench, folder, abi, answer, document):
    py = g.PY10 if abi == '310' else g.PY12
    result = subprocess.run([str(py), '-I', '-B', '-S', '-X', 'utf8', '-c', ROUTE],
                            cwd=folder, env=bench.env_clean(), input=g.canonical([answer, document]),
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False, timeout=220,
                            creationflags=subprocess.CREATE_NO_WINDOW)
    g.ensure(result.returncode == 0 and not result.stderr,
             'route subprocess: code=' + str(result.returncode) + ' stderr=' + g.digest(result.stderr))
    return g.strict(result.stdout)


def prepare(bench, folder, abi, row, selector):
    a, d = bench.pair(row)
    g.ensure((len(a), len(d)) == (row['answer_chars'], row['document_chars']), 'synthetic pair length')
    inputs = [g.digest(t.encode()) for t in (a, d)]
    result = selector(bench, folder, abi, a, d)
    g.ensure(result['inputs'] == inputs and result['version'] == g.ABI[abi] and result['path'] in PLAIN,
             'route interpreter, source or response mismatch')
    return dict(inputs=inputs, tokens=sum(1 for _ in re.finditer(r'\S+', a)), path=result['path'])


def positive(n):
    return type(n) in (float, int) and math.isfinite(n) and n > 0


def validate(proof, row, ref, record, begin_hash):
    ensure = g.ensure
    ensure(record['data'] == proof and record['case'] == row and record['begin'] == begin_hash,
           'attempt provenance')
    ensure(record['input'] == ref['inputs'], 'pair in trial')
    process = record['process']
    ensure(record['complete'] is True, 'trial incomplete: ' + str(record.get('validation_issue', process['status'])))
    ensure(process['status'] == 'measured' and process['exit_code'] == 0 and process['process_cap'] == g.CAP,
           'worker status or cap')
    ensure(all(positive(process[k]) for k in ('peak_committed_process', 'peak_committed_job', 'wall_ns')),
           'missing accounting')
    stats = record['stats']
    ensure(stats['version'].split()[0] == proof['python'] and stats['method'] == proof['method']
           and stats['path'] == ref['path'], 'worker metadata')
    ensure([stats['answer_sha256'], stats['document_sha256']] == ref['inputs'], 'worker input mismatch')
    ensure(type(stats['spans']) is int and stats['spans'] >= 0, 'spans')
    if proof['arm'] != 'rule53':
        ensure(type(stats['tokens']) is int and stats['tokens'] == ref['tokens'], 'token count')
        fs = stats['token_features']
        ensure(type(fs) is list and len(fs) == 5 and all(type(x) in (int, float) and math.isfinite(x) for x in fs),
               'five finite token features')
    warm = stats['samples_seconds']
    ensure(type(warm) is list and type(stats['runs']) is int and
           len(warm) == stats['runs'] == (1 if longest(row) == 2000000 else 5), 'sample count')
    ensure(positive(stats['cold_seconds']) and all(map(positive, warm)) and
           statistics.median(warm) == stats['median_seconds'] and max(warm) == stats['max_seconds'],
           'non-finite samples or summary')
    for kind, field, lim in [('cold', 'cold_seconds', 'limit'), ('warm', 'max_seconds', 'limit'),
                              ('legacy', 'max_seconds', 'internal')]:
        gate = None if row[lim] is None else stats[field] <= row[lim]
        ensure(record[kind + '_pass'] is gate, 'gate inconsistency ' + kind)
        if kind != 'legacy':
            ensure(record[kind + '_per_k'] == stats[field] / (longest(row) / 1000), 'normalization ' + kind)


def line(args, series, material, abi, arm, case, ref, receipt, accepted, reason, begin, result):
    p = receipt.get('process', {})
    stats = receipt.get('stats', {})
    x = dict(case, tag=args.tag, mode=args.mode, series=series, arm=arm, python=g.ABI[abi],
             variant=material.get('variant', 'external rule53'), zip=material['zip'],
             stress=longest(case) == 2000000, expected_path=ref.get('path'), observed_path=stats.get('path'),
             complete=accepted, status=p.get('status', 'error'), issue=reason, begin_sha256=begin, result_sha256=result)
    for k in ['method', 'tokens', 'spans', 'cold_seconds', 'runs', 'median_seconds', 'max_seconds',
              'answer_sha256', 'document_sha256']:
        x[k] = stats.get(k)
    if 'token_features' in stats:
        x['token_features'] = json.dumps(stats['token_features'], ensure_ascii=False)
    for k, v in enumerate(stats.get('samples_seconds', [])[:5]):
        x['warm' + str(k + 1)] = v
    for k in ['cold_per_k', 'warm_per_k']:
        x[k] = receipt.get(k)
    for k, bound in [('warm', 'limit'), ('cold', 'limit'), ('legacy', 'internal')]:
        x[k + '_pass'] = None if case[bound] is None else accepted and receipt.get(k + '_pass') is True
    for k in ('wall_ns', 'peak_committed_process', 'peak_committed_job'):
        x[k] = p.get(k)
    return x


def group_rows(series, rows):
    for label, group in (
        ('all', rows), ('protocol6', [v for v in rows if v['section9']]),
        ('extra', [v for v in rows if not v['section9']]),
        ('stress2M', [v for v in rows if v['stress']]),
        ('nonstress', [v for v in rows if not v['stress']]),
    ):
        summary = dict(series=series, group=label, cases=len(group),
                       completed=sum(v['complete'] for v in group))
        for term in ('cold', 'warm', 'legacy'):
            gate = [v[term + '_pass'] for v in group]
            summary[term + '_pass'] = sum(x is True for x in gate)
            summary[term + '_total'] = sum(x is not None for x in gate)
        yield summary


def append_csv(out, cols, row=None):
    csvout = csv.DictWriter(out, fieldnames=cols)
    if row is None:
        csvout.writeheader()
    else:
        csvout.writerow(row)
    out.flush()
    os.fsync(out.fileno())


def attempt(args, work, series, origin, ref_arm, folder, arm, abi, row, bench, selector, inputs):
    name = row['scenario']
    path = work / (name + '.json')
    begin = path.with_suffix('.begin.json')
    pre = work / (name + '.attempt.json')
    post = work / (name + '.review.json')
    g.ensure(not any(x.exists() for x in [path, begin, pre, post]), 'attempt already exists')
    marker = g.put(pre, dict(utc=g.utc(), session=origin, series=series, arm=arm, row=row))
    ref, raw, proof = {}, {}, {}
    ok = False
    reason = None
    detail = None
    digest_begin = digest_raw = None
    try:
        ref = prepare(bench, folder, abi, row, selector)
        g.ensure(inputs.setdefault(name, ref['inputs']) == ref['inputs'], 'input differs between series')
        proof = dict(arm=arm, method='rule53' if arm == 'rule53' else ref['path'],
                     python=g.ABI[abi], zip=ref_arm['zip'], session=origin,
                     path=ref['path'], series=series, marker=marker, variant=ref_arm.get('variant'))
        # No preview shortcut. The historical function owns its real begin/result markers.
        raw = bench.trial(work, proof, row, folder, ())
        digest_begin = g.digest(g.regular(begin).read_bytes())
        payload = g.regular(path).read_bytes()
        digest_raw = g.digest(payload)
        g.ensure(g.strict(payload) == raw, 'result file differs from return value')
        parsed = g.strict(begin.read_bytes())
        g.ensure(parsed['input'] == ref['inputs'] and parsed['data'] == proof and parsed['case'] == row,
                 'begin provenance')
        validate(proof, row, ref, raw, digest_begin)
        ok = True
    except Exception as exc:
        reason = type(exc).__name__ + ': ' + str(exc)
        detail = traceback.format_exc()
        if begin.is_file():
            digest_begin = g.digest(g.regular(begin).read_bytes())
        if path.is_file():
            digest_raw = g.digest(g.regular(path).read_bytes())
    sample = line(args, series, ref_arm, abi, arm, row, ref, raw, ok, reason, digest_begin, digest_raw)
    check = g.put(post, dict(utc=g.utc(), attempt=marker, proof=proof, route=ref, row=sample, detail=detail))
    return sample, check


def campaign(directory, args, bench, identities, material, folders, selector, recheck):
    groups = ordered(args)
    series = {family + '-' + abi: cases(bench, arm, args.mode) for family, abi, arm in groups}
    origin = g.put(directory / 'session.json', dict(
        schema='timing65.1', utc=g.utc(), options=vars(args), material=material, verified=identities,
        session_attempt=g.digest((directory / 'launch.json').read_bytes()),
        cap=g.CAP, timeout=220, serial=True, cases=series, order=list(series),
        preflight='isolated route, distinct process before each trial', route_script=g.digest(ROUTE.encode())))
    inputs, summaries, checks = {}, [], {}
    csv_path, grouped = directory / 'results.csv', directory / 'summary.csv'
    total = passed = 0
    with csv_path.open('x', encoding='utf-8', newline='') as raw, grouped.open('x', encoding='utf-8', newline='') as aggregate:
        append_csv(raw, COLUMNS)
        append_csv(aggregate, SUMMARY)
        for family, abi, arm in groups:
            key = family + '-' + abi
            area = directory / key
            area.mkdir()
            rows, receipts = [], {}
            recheck(family)
            for case in series[key]:
                item, review = attempt(args, area, key, origin, material[family], folders[family], arm, abi,
                                       case, bench, selector, inputs)
                append_csv(raw, COLUMNS, item)
                rows.append(item)
                receipts[case['scenario']] = review
                total += 1
                passed += int(item['complete'])
            recheck(family)
            summaries.extend(list(group_rows(key, rows)))
            for entry in summaries:
                if entry['series'] == key:
                    append_csv(aggregate, SUMMARY, entry)
            checks[key] = g.put(area / 'outcome.json', dict(session=origin, utc=g.utc(), checks=receipts,
                              counts=[x for x in summaries if x['series'] == key]))
    g.ensure(total == (44 if args.mode == 'full' else 5 * len(groups)), 'attempt count')
    final = dict(session=origin, utc=g.utc(), engineering=args.mode == 'preview', tag=args.tag,
                 attempts=total, valid_measurements=passed, integrity_ok=total == passed, groups=summaries,
                 shared_input_hashes=inputs, reports=checks, csv=g.digest(csv_path.read_bytes()),
                 summary_csv=g.digest(grouped.read_bytes()))
    g.put(directory / ('complete.json' if final['integrity_ok'] else 'incomplete.json'), final)
    return final


def release_inputs(directory, args):
    material, folders, names = {}, {}, {}
    selected = {family for family, _, _ in ordered(args)}
    if 'compact' in selected:
        package = g.copy_dir(args.package)
        material['compact'], names['compact'] = g.compact_tree(package, args.zip_sha256, args.receipt_sha256)
        folders['compact'] = package / 'expanded'
    if 'rule53' in selected:
        folders['rule53'] = directory / 'baseline85'
        material['rule53'], names['rule53'] = g.baseline_tree(folders['rule53'])
    def recheck(family):
        if family == 'compact':
            actual, members = g.compact_tree(package, args.zip_sha256, args.receipt_sha256)
            g.ensure(actual == material[family] and names[family] == members, 'package changed')
        else:
            g.same_file(g.WORK / g.BASE, g.BASE_HASHES[g.BASE])
            g.compare_tree(folders[family], names[family])
        g.verified_sources()
    return material, folders, recheck


def main(argv):
    args = cli(argv)
    g.regular(HERE, True)
    directory = fresh(HERE / 'runs', args.tag)
    try:
        g.put(directory / 'launch.json', dict(options=vars(args), utc=g.utc(),
              script=g.digest(Path(__file__).read_bytes()), bindings=g.digest(Path(g.__file__).read_bytes())))
        scratch = directory / 'tmp'
        scratch.mkdir()
        for key in ('TEMP', 'TMP', 'TMPDIR'):
            os.environ[key] = str(scratch)
        bench, identities = g.load_bench()
        resources, fixtures, recheck = release_inputs(directory, args)
        result = campaign(directory, args, bench, identities, resources, fixtures, route, recheck)
        print(json.dumps({k: result[k] for k in ('tag', 'engineering', 'integrity_ok', 'attempts',
                                                 'valid_measurements', 'groups')}, indent=2))
        return 0 if result['integrity_ok'] else 3
    except BaseException:
        g.put(directory / 'failure.json', dict(utc=g.utc(), detail=traceback.format_exc()))
        raise


if __name__ == '__main__':
    raise SystemExit(main(sys.argv[1:]))
