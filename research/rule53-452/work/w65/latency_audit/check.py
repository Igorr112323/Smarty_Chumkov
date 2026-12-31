"""Two-implementation calculations on constructed strings only. No selector is loaded."""
from pathlib import Path
from contextvars import copy_context
from hashlib import sha256
import ast
import json
import math
import os
import random
import re
import sys
import traceback
import zlib

HERE = Path(__file__).resolve().parent
assert HERE == Path('F:/Smarty_Chumkov_work/work/w65/latency_audit')
assert Path(os.environ['TMP']).resolve() == HERE / 'scratch'
assert sys.flags.isolated and sys.flags.dont_write_bytecode and sys.flags.no_site
assert sys.flags.utf8_mode and not sys.flags.optimize
ABI = '.'.join(map(str, sys.version_info[:3]))
assert ABI in ('3.10.11', '3.12.14')
assert len(sys.argv) == 2 and re.fullmatch(r'[a-z][a-z0-9_-]{2,25}', sys.argv[1])
OUTPUT = HERE / sys.argv[1]
OUTPUT.mkdir()
SYS_SOURCES = HERE.parent / 'portable/base02/copy-1/src/spanver'
SOURCE = {
    "__init__": "3cd883111e2a335f61f7376c75f80ab76fdd4f85a060aec482e27c454daa03f8",
    "compact_claims": "31663f6ca8681d75e3853b02d005838ba30589fcec8b8647300841113074bed2",
    "claim_inference": "8a043372ec43ab4870f99e2278a0340968621dec84e00127f49699f118e7de19",
    "support_windows": "32c9b4a8a98ec793c9b7720b11c3fc96c8e54b653551cb4e53164c05d6f5c315",
    "protocol_candidates": "9f76ad09661f1ab64a1806ec4a75764d0777e81c9241c5307c58fdeee457d645",
    "module": "ae0d12f80a2d6aaef2d7000a11d6b3a7e06b009123cf6e91956b3f1c7366857c",
    "locate": "77dfef4cf288de2f91c9ad3cc3b46121af4f86250753a235f7df728ea0d77df6",
    "types": "abdc68e07cbc79a2f524bf6f9142bae15544a6d43c57a8549145662e5e4b0c0a",
    "answer_risk": "a15945e1a4b6012eaec9663a6330f2855f961b97cc3b330100eb1b6aa3b481d9",
    "evidence34": "be14efec13913310070fe83ae452843a7d32d0ac1193a8c28c6860ace331102a",
    "feat65": "6871cc61839818c499795aee3972aa69b3a875c14e63f48868a7db642b966604"
}
CONTROL = {
    'plan.md': '2169ee95170a1839dcaf16fedd81d7e4ec7dced7e39478c6f7859fcaedd1455e',
    'addendum.md': 'f6872dfcbA2d5c8f13e4326adadb9dfe25edc35d0c2910f91798f8554c81773a'.lower(),
    'cache65.py': '2c7be0a0d3cc83c74f851d720227e96feba2311d84514487944652e9a00b618b',
}
PREFIX = '''import math
import re
from collections import Counter
from .claim_inference import claims
from .compact_claims import align
from .support_windows import _HEADER, _SIGNALS, _WORD, divide, run
from .module import STOPWORDS
'''
CORE = {'roots', 'ngrams', 'shape', 'fast_vector', 'fast_features'}
CONST = {'NOTICE', 'META', 'TURN', 'DIGIT', 'NEG'}
ALLOWED = (set(SOURCE) - {'evidence34'}) | {'plainfeat', 'literal', 'optimized'}


def audited(name, args):
    if name == 'import':
        module = args[0]
        if module.startswith('spanver.') and module[8:] not in ALLOWED:
            raise RuntimeError('disallowed import ' + module)
    elif name.startswith(('socket.', 'subprocess.', 'os.system', 'os.spawn')):
        raise RuntimeError(name)


def digest(b):
    return sha256(b).hexdigest()


def emit(path, payload):
    with path.open('xb') as f:
        f.write(payload)


def record(name, obj):
    dest = OUTPUT / name
    raw = json.dumps(obj, ensure_ascii=False, allow_nan=False, indent=2, sort_keys=True).encode() + b'\n'
    emit(dest, raw)
    print(dest.name, digest(raw))


def fragment(source):
    # Only definitions needed for lexical evidence. End before any span decisions.
    lines = source.decode().split('\n')
    out = [PREFIX]
    seen = set()
    for node in ast.parse(source).body:
        text = '\n'.join(lines[node.lineno - 1:node.end_lineno])
        if isinstance(node, ast.FunctionDef) and node.name in CORE:
            seen.add(node.name)
            out.append(text)
        elif isinstance(node, ast.Assign) and len(node.targets) == 1:
            sym = getattr(node.targets[0], 'id', '')
            if sym in CONST:
                seen.add(sym)
                out.append(text)
        elif isinstance(node, ast.FunctionDef) and node.name == 'aligned_spans':
            head, sep, _ = text.partition('    digits={x.replace')
            assert sep and head.startswith('def aligned_spans(answer,document):')
            out.append(head.replace('def aligned_spans(', 'def probe(') + '    return n, points\n')
            seen.add('probe')
    assert seen == CORE | CONST | {'probe'}
    body = '\n\n'.join(out) + '\n'
    assert 'select(' not in body and 'fast_scores' not in body and 'weights' not in body
    return body.encode()


def rejected(f, *args):
    try:
        f(*args)
    except ValueError:
        return 1
    raise AssertionError('patch unexpectedly accepted input')


def setup():
    for name, h in CONTROL.items():
        assert digest((HERE / name).read_bytes()) == h, name
    sys.path.insert(0, str(HERE))
    import cache65 as p
    package = OUTPUT / 'src/spanver'
    package.mkdir(parents=True)
    baseline = {}
    for name, expected in SOURCE.items():
        path = (HERE.parent / 'portable_features/feat65.py' if name == 'feat65'
                else SYS_SOURCES / (name + '.py'))
        raw = path.read_bytes()
        assert digest(raw) == expected, name
        baseline[name] = raw
        if name not in ('evidence34', 'feat65'):
            emit(package / (name + '.py'), raw)
    old = {p.EV: baseline['evidence34'], p.FT: baseline['feat65']}
    files = dict(old)
    new = p.apply(files)
    assert p.revert(new) == old and files == old and new is not files
    assert new == p.apply(old)
    assert tuple(old) == tuple(new)
    for key in old:
        assert new[key] != old[key]
    # A token change outside the four functions is passed through byte for byte.
    changed = dict(old)
    marker = b'_FAST_PARAMS = '
    mock = b'_FAST_PARAMS = (17., -3.)\n_unused_ = '
    assert changed[p.EV].count(marker) == 1
    changed[p.EV] = changed[p.EV].replace(marker, mock)
    with_mock = p.apply(changed)
    assert with_mock[p.EV] == new[p.EV].replace(marker, mock)
    assert p.revert(with_mock) == changed
    bad = rejected(p.apply, new) + rejected(p.revert, old) + rejected(p.apply, {})
    for key, pre, post in (
        (p.EV, b'n,points=align(answer,document)', b'n,points=align(answer, document)'),
        (p.EV, b'n, token = align(answer, document)', b'n, token = align(answer,document)'),
        (p.EV, b'group, units = shape(answer, document)', b'group,units = shape(answer, document)'),
        (p.EV, b'def fast_vector(x):', b'def fast_vector(x):  '),
        (p.FT, b'len(self.block) == 256', b'len(self.block) == 255'),
    ):
        assert pre in old[key]
        bad += rejected(p.apply, {**old, key: old[key].replace(pre, post, 1)})
    manifest = lambda m: b''.join(digest(m[k]).encode() + b'  ' + k.encode() + b'\n'
                                 for k in sorted(m) if k != p.MANIFEST)
    manifest_test = {**old, 'unchanged': b'untouched'}
    manifest_test[p.MANIFEST] = manifest(manifest_test)
    published = p.apply(manifest_test)
    assert published[p.MANIFEST] == manifest(published)
    assert published['unchanged'] == b'untouched'
    assert p.revert(published) == manifest_test
    bad += rejected(p.apply, {**manifest_test, 'unchanged': b'bad'})
    emit(package / 'feat65.py', new[p.FT])
    emit(package / 'plainfeat.py', old[p.FT])
    emit(package / 'literal.py', fragment(old[p.EV]))
    emit(package / 'optimized.py', fragment(new[p.EV]))
    sys.path.insert(0, str(package.parent))
    result = {}
    for key in old:
        result[key] = {'pristine': digest(old[key]), 'patched': digest(new[key]),
                       'delta': len(new[key]) - len(old[key]),
                       'deflate9_delta': len(zlib.compress(new[key], 9)) - len(zlib.compress(old[key], 9))}
    return {'patched': result, 'negative_tests': bad, 'manifest_matches': True,
            'mock_params_pass_through': True, 'reversible': True}


def pairset():
    yield '', ''
    yield '— !!! ...', ''
    yield ' \n\t\u2003', '## Вымысел\n'
    yield 'Ёлка-перо/Ирис 10.008 АА.ББ. 😆 12,71 ...', '## Пёстрый\nЁлка перо. Ирис 10.008 12,71.'
    yield 'KК ✨İı ѣ☁️ Ё-Е-е... Мост\nНить', '## Горизонт\nё е е мост нить\n## Секция\nКе́др İıı'
    yield 'Лесной ручей окутан туманом. Чайки вернулись домой! Синие реки замёрзли.', 'Лесной ручей и реки.'
    yield 'Туман 234.5 %. Небо 333,02. — * *', '234,5 % 333.02'
    yield ('Пушистый хвост большой. ' * 18), '## Наверху\nрыжий кот'
    yield 'Два\tслова\tвместе', '##\tЛист окна\nДва слова в тёплом саду.'
    for amount in (255, 256, 257, 511, 512, 513):
        yield 'я '*amount, '## Окно\nя ты он'
        yield 'я-'*amount, 'я я он'
    for n in (3499, 3500, 3501):
        yield ('ромб/иней 12.3 ' * 270)[:n], '## Облака\nИногда ромб.'
    for n in (23999, 24000, 24001):
        yield 'Негромкий шелест!/штиль. Негромкий шелест! Тени?', ('## Утро\nШелест 1,5. ' * 1400)[:n]
    rng = random.Random(656501)
    pool = ['Павлин', 'полёт', 'парус', 'лесник', 'маяк', 'берег', 'не', 'без', 'в',
            'лесу', 'синее', 'ни', 'никогда', 'Солнца', 'II', '5.007', '3,72', '23', '✨',
            '...', 'ë', '雪', 'K', 'ı', 'İ', 'ß', '﷽', 'кириллица', '###', 'оттенки',
            'é', 'Е\u0308лка', '## Свод\n', 'горы', '🙂', 'нет упоминания', 'год', 'зимы']
    sep = [' ', ' ', '—', '', '\n', '... ', '/', ',', '\t', '\u2028', '\u00a0', '. ', '!? ', '!']
    for _ in range(256):
        def text(high):
            return ''.join(rng.choice(pool)+rng.choice(sep) for _ in range(rng.randrange(high)))
        yield text(37), text(54)


def same(x, y):
    assert type(x) is type(y), (type(x), type(y))
    if type(x) is float:
        assert math.isfinite(x) and x.hex() == y.hex(), (x.hex(), y.hex())
    elif type(x) in (list, tuple):
        assert len(x) == len(y)
        for p, q in zip(x, y):
            same(p, q)
    elif type(x) is dict:
        assert list(x) == list(y)
        for key in x:
            same(x[key], y[key])
    else:
        assert x == y


def check_functions(report):
    from spanver import compact_claims as cc
    from spanver import literal as before, optimized as after, feat65 as ft, plainfeat as raw
    assert ft.SCHEMA == raw.SCHEMA and ft.FEATURE_NAMES == raw.FEATURE_NAMES
    calls = dict(alignment=0, shape=0, stream=0)
    original = (after.align, after.shape, ft._Document)

    def tap(name, function):
        def counted(*args, **kw):
            calls[name] += 1
            return function(*args, **kw)
        return counted
    after.align = tap('alignment', after.align)
    after.shape = tap('shape', after.shape)
    ft._Document = tap('stream', ft._Document)

    def delta(start, alignment, shape, stream):
        actual = tuple(calls[key] - start[key] for key in calls)
        assert actual == (alignment, shape, stream), actual

    totals = dict(pairs=0, requests=0, tokens=0, words=0, feature_values=0,
                  prepared_alignments=0, prepared_shape_calls=0, prepared_indexes=0,
                  mutable_candidates=0, synthetic_reference_sums=0)
    digest_values = sha256()
    for a, d in pairset():
        n, words = cc.align(a, d)
        same((n, words), before.probe(a, d))
        same(words, list(raw.iter_words(a, d)))
        same(words, list(ft.iter_words(a, d)))
        lexical = before.fast_features(a, d)
        summary = raw.summary(a, d)
        tokens = list(raw.iter_tokens(a, d))
        assert summary['tokens'] == len(tokens) == len(a.split())
        totals['pairs'] += 1
        totals['tokens'] += len(tokens)
        totals['words'] += len(words)
        totals['feature_values'] += len(lexical[0]) + sum(len(x[2]) for x in lexical[1])
        digest_values.update(repr((lexical, summary, tokens, n, words)).encode())
        for probe_first in (True, False):
            c = calls.copy()
            with ft.alignment_scope(a, d):
                frame = ft._bound65(a, d)
                assert frame is not None and frame.aligned is None and frame.fast is None
                delta(c, 0, 0, 0)
                if probe_first:
                    same((n, words), after.probe(a, d))
                    assert frame.fast is None
                    delta(c, 1, 0, 0)
                first = after.fast_features(a, d)
                same(lexical, first)
                same((n, words), after.probe(a, d))
                same((n, words), frame.aligned)
                same(summary, ft.summary(a, d))
                same(tokens, list(ft.iter_tokens(a, d)))
                second = after.fast_features(a, d)
                assert second[0] is not first[0] and second[1] is not first[1]
                for old_row, new_row in zip(first[1], second[1]):
                    assert old_row[2] is not new_row[2]
                    old_row[2].clear()
                    totals['mutable_candidates'] += 1
                first[0].clear()
                first[1].append((-1, -2, [None]))
                same(lexical, second)
                same(lexical, after.fast_features(a, d))
                same(summary, ft.summary(a, d))
                delta(c, 1, 1, 0)
            assert ft._bound65(a, d) is None
            assert all(getattr(frame, key) is None for key in frame.__slots__)
            totals['requests'] += 1
            for name, key in (('prepared_alignments', 'alignment'), ('prepared_shape_calls', 'shape'),
                              ('prepared_indexes', 'stream')):
                totals[name] += calls[key] - c[key]
        c = calls.copy()
        with ft.alignment_scope(a, d):
            same(summary, ft.summary(a, d))
            assert ft._bound65(a, d).aligned is None and ft._bound65(a, d).fast is None
        delta(c, 0, 0, 1)
        totals['synthetic_reference_sums'] += 1
    assert totals['pairs'] >= 256 and totals['mutable_candidates']
    report['functions'] = totals
    report['synthetic_digest'] = digest_values.hexdigest()
    print('function checks', totals)
    a, d = 'Фиалка растёт дома. И светит луна.', 'Луна и яркая фиалка'
    a2, d2 = ('x' + a)[1:], ('y' + d)[1:]
    assert a == a2 and a is not a2 and d == d2 and d is not d2
    lexical = before.fast_features(a, d)
    c = calls.copy()
    for _ in range(2):
        same(lexical, after.fast_features(a, d))
        same(raw.summary(a, d), ft.summary(a, d))
    delta(c, 2, 2, 2)
    c = calls.copy()
    with ft.alignment_scope(a, d):
        outer = ft._bound65(a, d)
        same(lexical, after.fast_features(a, d))
        for ax, dx in ((a2, d), (a, d2), (a2, d2)):
            assert ft._bound65(ax, dx) is None
            same(lexical, after.fast_features(ax, dx))
            same(raw.summary(ax, dx), ft.summary(ax, dx))
        delta(c, 4, 4, 3)
        copied = copy_context()
        for ax, dx in ((a2, d), (a, d), (d, a)):
            with ft.alignment_scope(ax, dx):
                inner = ft._bound65(ax, dx)
                assert inner is not outer and inner.fast is None
                same(before.fast_features(ax, dx), after.fast_features(ax, dx))
                same(raw.summary(ax, dx), ft.summary(ax, dx))
            assert ft._bound65(a, d) is outer and inner.aligned is inner.fast is None
        delta(c, 7, 7, 3)
        same(lexical, after.fast_features(a, d))
        delta(c, 7, 7, 3)
    assert copied.run(ft._bound65, a, d) is None
    assert all(getattr(outer, key) is None for key in outer.__slots__)
    try:
        with ft.alignment_scope(a, d):
            frame = ft._bound65(a, d)
            same(lexical, after.fast_features(a, d))
            copied = copy_context()
            raise ArithmeticError('intentional')
    except ArithmeticError:
        pass
    assert ft._bound65(a, d) is None and copied.run(ft._bound65, a, d) is None
    assert all(getattr(frame, key) is None for key in frame.__slots__)
    with ft.alignment_scope(a, d):
        def fail(*args):
            raise LookupError('intentional')
        keep, after.align = after.align, fail
        try:
            after.fast_features(a, d)
        except LookupError:
            pass
        else:
            raise AssertionError('error was swallowed')
        finally:
            after.align = keep
        assert ft._bound65(a, d).aligned is None and ft._bound65(a, d).fast is None
        same(lexical, after.fast_features(a, d))
    # shape has an optional semantic input. Only lexical alignment can be reused.
    sem = {(0, len(a)-1): 0.375}
    with ft.alignment_scope(a, d):
        c = calls.copy()
        same(lexical, after.fast_features(a, d))
        same(before.shape(a, d, sem), after.shape(a, d, sem))
        same(lexical, after.fast_features(a, d))
        delta(c, 1, 2, 0)
    report['isolation'] = 'separate and equal strings, nesting, copied contexts, success, retry, failure, semantic'
    streaming = []
    for a, d in (('🍁'*2000000, 'ч'*2000000), ('лес', '## Чертог\n' + ('нота '*399998))):
        original_summary = raw.summary(a, d)
        c = calls.copy()
        with ft.alignment_scope(a, d):
            same(original_summary, ft.summary(a, d))
        delta(c, 0, 0, 1)
        streaming.append([len(a), len(d), original_summary['tokens']])
    report['streaming_lengths'] = streaming
    report['only_allowed_modules'] = sorted(name for name in sys.modules if name.startswith('spanver.'))
    assert {name[8:] for name in report['only_allowed_modules']} <= ALLOWED
    after.align, after.shape, ft._Document = original


if __name__ == '__main__':
    sys.addaudithook(audited)
    summary = {'abi': ABI, 'scripts': {**CONTROL, Path(__file__).name: digest(Path(__file__).read_bytes())},
               'input_sources': SOURCE, 'model_called': False, 'timed': False}
    try:
        summary.update(setup())
        check_functions(summary)
        record('complete.json', {**summary, 'ok': True})
    except BaseException:
        record('failure.json', {**summary, 'ok': False, 'detail': traceback.format_exc()})
        raise
