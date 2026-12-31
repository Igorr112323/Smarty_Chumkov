"""Freestanding exact numerical checks. No product, inference, model fitting or input fixtures."""
from pathlib import Path
import hashlib
import importlib.util
import json
import lzma
import os
import re
import struct
import sys
import traceback
import zlib

HERE = Path(__file__).resolve().parent
U = HERE.parent
REG = HERE / 'registration.json'
FOLDS = ('full', 'gkf0', 'gkf1', 'gkf2', 'gkf3', 'gkf4', 'v70', 'v71', 'v72', 'v73', 'v74')
MODE = ('A', 'B', 'C', 'D')
LIMIT = 178000
SOURCE_LIMIT = 2300
ABI = sys.version.split()[0]
assert HERE == Path('F:/Smarty_Chumkov_work/work/w65/bitpack')
assert Path(os.environ['TEMP']).resolve() == HERE / 'scratch'
assert sys.flags.isolated and sys.flags.dont_write_bytecode and sys.flags.no_site
assert not sys.flags.optimize and sys.flags.utf8_mode
assert ABI in ('3.10.11', '3.12.14')


def jbytes(obj):
    return json.dumps(obj, sort_keys=True, separators=(',', ':'), ensure_ascii=False, allow_nan=False).encode()


def sha(content):
    return hashlib.sha256(content).hexdigest()


def put(p, data):
    if not isinstance(data, bytes):
        data = jbytes(data) + b'\n'
    with p.open('xb') as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())
    return sha(data)


def load(p):
    return json.loads(p.read_bytes())


def checked(path, h):
    assert path.is_file() and not path.is_symlink()
    data = path.read_bytes()
    assert sha(data) == h
    return data


def registration():
    reg = load(REG)
    assert reg['folds'] == list(FOLDS) and reg['order'] == list(MODE)
    assert reg['limits'] == [LIMIT, SOURCE_LIMIT]
    expected = {'bitpack/plan.md', 'bitpack/variants.md', 'bitpack/layout.py', 'packing65.py',
                'smaller/codec65.py', 'smaller/a1/complete.json', 'afit/a1/complete.json',
                'bitpack/decoder.py', 'bitpack/encoder.py', 'bitpack/transport.py'}
    for fold in FOLDS:
        expected |= {'refit/first/' + fold + '/' + x for x in ('base.z', 'complete.json')}
        expected |= {'afit/a1/' + fold + '/' + x for x in ('weights.z', 'complete.json')}
        expected.add('smaller/a1/2/' + fold + '.z')
    assert set(reg['sha']) == expected
    for key, value in reg['sha'].items():
        checked(U / key, value)
    assert reg['sha']['smaller/a1/complete.json'] == '001ab25327d56293f9d5fece55e35bdd38e812835b1b227cf1ea4f907bf4df00'
    assert reg['sha']['afit/a1/complete.json'] == 'f7fc135163f145205d0d86f37bae33f8e7cb6a9481cb537e290f1164d78ac53c'
    return reg['sha']


def acquire(name, key, index):
    file = U / key
    data = checked(file, index[key])
    spec = importlib.util.spec_from_file_location(name, file)
    module = importlib.util.module_from_spec(spec)
    exec(compile(data, str(file), 'exec'), vars(module))
    return module


def source(fold, index, codec):
    assert fold in FOLDS
    a = 'refit/first/' + fold + '/'
    b = 'afit/a1/' + fold + '/'
    proof = load(U / (a + 'complete.json'))
    assert proof['label'] == fold
    base = checked(U / (a + 'base.z'), proof['exported'])
    obj = json.loads(zlib.decompress(base))
    assert type(obj) is dict and len(obj) == 1
    style = next(iter(obj.values()))['style']
    assert sha(jbytes(style)) == proof['part']['style']
    stamp = load(U / 'afit/a1/complete.json')
    assert index[b + 'complete.json'] == stamp['outputs'][fold]
    w = load(U / (b + 'complete.json'))
    assert w['label'] == fold
    raw = zlib.decompress(checked(U / (b+'weights.z'), w['weights']))
    assert sha(raw) == w['uncompressed']
    small = load(U / 'smaller/a1/complete.json')['results']['2'][fold]
    original = checked(U / ('smaller/a1/2/' + fold + '.z'), small['sha'])
    assert small['original'] == w['weights'] and small['decoded'] == w['uncompressed']
    assert small['bytes'] == len(original) and codec.restore(original, 2) == raw
    return style, raw, original


def size_of_decoder(index):
    source = checked(HERE/'decoder.py', index['bitpack/decoder.py'])
    df = zlib.compressobj(9, zlib.DEFLATED, -15)
    body = df.compress(source) + df.flush()
    assert zlib.decompress(body, -15) == source
    return dict(source=len(source), raw_deflate9=len(body), zlib9=len(zlib.compress(source, 9)),
                sha256=sha(source), fits=len(body) <= SOURCE_LIMIT)


def match(style, raw, x, y, dec):
    recovered = dec.style(x)
    assert type(recovered) is dict and jbytes(recovered) == jbytes(style)
    assert dec.answer(y) == raw
    key = next(k for k in style if k != 'vocab')
    assert recovered['vocab'] == style['vocab'] and all(type(t) is str for t in recovered['vocab'])
    count = 0
    for name in ('b', 'mu', 'sd', 'w'):
        original, restored = style[key][name], recovered[key][name]
        if name == 'b':
            original, restored = [original], [restored]
        assert type(original) == type(restored) == list and len(original) == len(restored)
        for old, new in zip(original, restored):
            assert type(new) == type(old) == float and new.hex() == old.hex()
            count += 1
    return count


def reject(fn, data):
    try:
        fn(data)
    except (ValueError, struct.error, lzma.LZMAError, EOFError):
        return 1
    raise AssertionError('bad resource accepted')


def negatives(dec, x, y):
    n = 0
    for fn, payload, swapped in ((dec.style, x, y), (dec.answer, y, x)):
        changed = bytearray(payload)
        changed[len(payload)//2] ^= 1
        for malformed in (bytes(changed), payload[:-1], payload+b'!', swapped):
            n += reject(fn, malformed)
    assert n == 8
    return n


def pack(mode, fold, parents, dec, enc):
    style, raw, original = parents
    x = enc.encode_style(style)
    y = original if mode == 'A' else enc.encode_answer(raw, mode)
    assert lzma.decompress(original) == enc.separate(raw, 'A')
    count = match(style, raw, x, y, dec)
    weight = len(x) + len(y)
    stats = dict(fold=fold, mode=mode, total=weight, margin=LIMIT-weight,
                 style=dict(bytes=len(x), sha256=sha(x), original_bytes=len(jbytes(style)),
                            restored_sha256=sha(jbytes(style)), values=count),
                 answer=dict(bytes=len(y), sha256=sha(y), original_bytes=len(raw),
                             restored_sha256=sha(raw), mode2_bytes=len(original), mode2_sha256=sha(original)))
    return x, y, stats


def build(out, root, dec, enc, codec, index):
    assert ABI == '3.12.14'
    sizes = size_of_decoder(index)
    first = source('full', index, codec)
    attempts = []
    contenders = {}
    selected = None
    for mode in MODE:
        x, y, stat = pack(mode, 'full', first, dec, enc)
        attempts.append(stat)
        contenders[mode] = (x, y, stat)
        put(out / ('full-' + mode + '.json'), stat)
        print('candidate', mode, len(x), len(y), stat['total'], stat['margin'], flush=True)
        if stat['margin'] < 0 or not sizes['fits']:
            continue
        all_items = {'full': (x, y, stat)}
        for fold in FOLDS[1:]:
            item = pack(mode, fold, source(fold, index, codec), dec, enc)
            all_items[fold] = item
            if item[-1]['margin'] < 0:
                put(out / ('over-' + mode + '-' + fold + '.json'), item[-1])
                break
        if len(all_items) == len(FOLDS) and all(v[-1]['margin'] >= 0 for v in all_items.values()):
            selected = mode
            break
    if selected is None:
        selected = min(contenders, key=lambda m: contenders[m][-1]['total'])
        all_items = {'full': contenders[selected]}
        for fold in FOLDS[1:]:
            all_items[fold] = pack(selected, fold, source(fold, index, codec), dec, enc)
    files = {}
    for fold in FOLDS:
        x, y, stat = all_items[fold]
        f = out / fold
        f.mkdir()
        assert put(f/'style65.zlib', x) == stat['style']['sha256']
        assert put(f/'answer65.zlib', y) == stat['answer']['sha256']
        files[fold] = put(f/'receipt.json', stat)
    maximum = max(v[-1]['total'] for v in all_items.values())
    result = dict(registration=root, python=ABI, selected=selected, decoder=sizes,
                  main=all_items['full'][-1], maximum=maximum, reserve=LIMIT-maximum, files=files,
                  within_budget=maximum <= LIMIT and sizes['fits'], attempts=attempts)
    print('pack', put(out/'pack.json', result), selected, maximum, sizes, flush=True)


def verify(out, root, dec, enc, codec, index):
    report = load(out/'pack.json')
    assert report['registration'] == root and report['decoder'] == size_of_decoder(index)
    fn = report['selected']
    records = {}
    for fold in FOLDS:
        src = source(fold, index, codec)
        f = out / fold
        r = json.loads(checked(f/'receipt.json', report['files'][fold]))
        x = checked(f/'style65.zlib', r['style']['sha256'])
        y = checked(f/'answer65.zlib', r['answer']['sha256'])
        style, raw, original = src
        assert match(style, raw, x, y, dec) == r['style']['values']
        assert len(x)+len(y) == r['total'] and sha(jbytes(style)) == r['style']['restored_sha256']
        assert sha(raw) == r['answer']['restored_sha256'] and sha(original) == r['answer']['mode2_sha256']
        xyz = pack(fn, fold, src, dec, enc)
        regenerated = enc.encode_answer(raw, fn)
        assert dec.answer(regenerated) == raw and regenerated == enc.encode_answer(raw, fn)
        assert xyz[0] == enc.encode_style(style) and dec.style(xyz[0]) == style
        if ABI == report['python']:
            assert xyz == (x, y, r) and regenerated == y
        records[fold] = dict(receipt=report['files'][fold], exact=True,
                        same_package_bytes=(x == xyz[0] and y == regenerated),
                        style_rebuild=sha(xyz[0]), answer_rebuild=sha(regenerated),
                        rejected=negatives(dec, x, y))
    summary = dict(registration=root, pack=sha((out/'pack.json').read_bytes()), python=ABI, results=records)
    print('verify', ABI, put(out/('tested-'+ABI+'.json'), summary),
          sum(x['rejected'] for x in records.values()), flush=True)


def combine(out, root):
    pack = load(out/'pack.json')
    assert pack['registration'] == root
    psha = sha((out/'pack.json').read_bytes())
    reports = {}
    for abi in ('3.10.11','3.12.14'):
        f = out/('tested-'+abi+'.json')
        r = load(f)
        assert r['python'] == abi and r['registration'] == root and r['pack'] == psha
        assert set(r['results']) == set(FOLDS)
        for fold, record in r['results'].items():
            assert record['exact'] is True and record['receipt'] == pack['files'][fold] and record['rejected'] == 8
        reports[abi] = dict(sha256=sha(f.read_bytes()), exact=11, rejected=88,
                           identical_recompression=sum(x['same_package_bytes'] for x in r['results'].values()))
    data = dict(registration=root, pack=psha, selected=pack['selected'], origin_python=pack['python'],
                maximum=pack['maximum'], margin=pack['reserve'], decoder=pack['decoder'],
                full=pack['main'], fits=pack['within_budget'], tests=reports, files=pack['files'])
    print('complete', put(out/'complete.json', data), flush=True)
    print(json.dumps({k:v for k,v in data.items() if k!='files'}, sort_keys=True))


def main():
    assert len(sys.argv) == 3
    kind, tag = sys.argv[1:]
    assert kind in ('build','verify','combine') and re.fullmatch('[a-z][a-z0-9]{0,15}', tag)
    out = HERE / tag
    if kind == 'build':
        out.mkdir()
    assert out.is_dir() and out.resolve() == out
    root = sha(REG.read_bytes())
    label = kind+'-'+ABI
    put(out/(label+'.start.json'), dict(registration=root, abi=ABI, kind=kind))
    try:
        index = registration()
        if kind == 'combine':
            combine(out, root)
        else:
            modules = [acquire(n, f, index) for n,f in [('decoder', 'bitpack/decoder.py'),
                       ('encoder', 'bitpack/encoder.py'), ('codec65', 'smaller/codec65.py')]]
            (build if kind == 'build' else verify)(out, root, *modules, index)
    except BaseException as exc:
        frames = [(Path(row.filename).name, row.name, row.lineno) for row in traceback.extract_tb(exc.__traceback__)]
        receipt = put(out/(label+'.error.json'), dict(kind=type(exc).__name__, frames=frames))
        print('error', receipt, type(exc).__name__, frames)
        return 1
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
