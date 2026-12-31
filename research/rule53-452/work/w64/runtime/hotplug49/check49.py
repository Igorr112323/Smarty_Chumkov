"""No project imports. A synthetic witness for the L47/HP49 plugin change."""
import collections
import datetime as dt
import hashlib
import json
import math
import re
import struct
import sys
import types
import zlib
from pathlib import Path
from random import Random
from statistics import median
from time import perf_counter_ns

HERE = Path(__file__).resolve().parent
SOURCE = HERE.parents[1] / 'runtime/light47/retry/L47/plugin/XGP-196/L47/standard/app/spanver/plugin64.py'
VERSION = '.'.join(map(str, sys.version_info[:3]))
SUFFIX = {'3.10.11': '310', '3.12.14': '312'}[VERSION]
assert Path.cwd() == HERE and HERE.drive.upper() == 'F:' and sys.flags.isolated
assert sys.flags.dont_write_bytecode and sys.flags.no_site and sys.flags.optimize == 0
BASE_SHA = '18fa79055cb9145b18081a27c364111cfc6b477cea32659e2c81f11492d19de3'
PLAN_SHA = '955026e26c7b1a1ad5a108a326cdac1c2712930265a05a92001581c7f6ec6910'
SEED = 49031
rng = Random(SEED)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def now():
    return dt.datetime.now(dt.timezone.utc).isoformat()


def dump(path, obj):
    data = (json.dumps(obj, sort_keys=True, indent=2, ensure_ascii=False, allow_nan=False) + '\n').encode()
    with Path(path).open('xb') as f:
        f.write(data)
    print(path, sha(data), flush=True)


def load(path):
    return json.loads(Path(path).read_bytes())


def packed(raw):
    def size(level):
        obj = zlib.compressobj(level, zlib.DEFLATED, -15)
        return len(obj.compress(raw) + obj.flush())
    return dict(bytes=len(raw), sha256=sha(raw), deflate6=size(6), deflate9=size(9))


def verify(stage):
    names = ['context.ps1', 'plan.md', 'change49.py', 'check49.py']
    hashes = {name: sha(Path(name).read_bytes()) for name in names}
    assert hashes['plan.md'] == PLAN_SHA and sha(SOURCE.read_bytes()) == BASE_SHA
    cfg = dict(files=hashes, original=BASE_SHA, seed=SEED, only='synthetic', version=1,
               runs=['3.10.11', '3.12.14'], comparisons='exact types, float64 bits, ordered sequences and dictionaries',
               measurements='isolated kernel diagnostics, 7 paired after warmup, original order alternates')
    if stage == 'register':
        dump('registration.json', dict(registered_utc=now(), config=cfg))
        return
    assert load('registration.json')['config'] == cfg
    if stage in ('test', 'diagnose'):
        dump(stage+'-start'+SUFFIX+'.json', dict(utc=now(), python=VERSION, stage=stage,
             registration=sha(Path('registration.json').read_bytes())))


def plugin(text, ident):
    prefix = '_syn' + ident
    shell = types.ModuleType(prefix)
    shell.__path__ = []
    sys.modules[prefix] = shell
    fake = types.ModuleType(prefix + '.product')
    fake._rt64_compile, fake._L64 = re.compile, ()
    sys.modules[fake.__name__] = fake
    mod = types.ModuleType(prefix + '.plugin64')
    mod.__package__ = prefix
    exec(compile(text, '<'+ident+'>', 'exec'), vars(mod))
    return mod


def modules():
    global original, changed, sizes
    patch = {}
    exec(compile(Path('change49.py').read_bytes(), 'change49.py', 'exec'), patch)
    transform = patch['transform']
    raw = SOURCE.read_bytes()
    src = raw.decode()
    dst = transform(src)
    assert transform(src) == dst
    for bad in (src + '\n', src.replace('\n', '\r\n'), dst):
        try:
            transform(bad)
        except ValueError:
            pass
        else:
            raise AssertionError('non-baseline input accepted')
    anchor = 'from functools import lru_cache\n'
    assert anchor in src and src[src.index(anchor):] == dst[dst.index(anchor):]
    assert src[:src.index('def _xx_factory64')] == dst[:dst.index('def _xx_factory64')]
    sizes = dict(baseline=packed(raw), changed=packed(dst.encode()))
    original, changed = plugin(src, 'baseline'), plugin(dst, 'changed')
    assert all(hasattr(changed, name) for name, obj in vars(original).items() if isinstance(obj, types.FunctionType))


tests = collections.Counter()
fp = hashlib.sha256()
floats = 0


def walk(a, b):
    global floats
    typ = type(a)
    if typ is not type(b):
        raise AssertionError((typ, type(b)))
    if typ is float:
        sa = struct.pack('!d', a)
        sb = struct.pack('!d', b)
        if sa != sb:
            raise AssertionError((a.hex(), b.hex()))
        floats += 1
        fp.update(sa)
    elif isinstance(a, (tuple, list)):
        for x, y in zip(a, b, strict=True):
            walk(x, y)
    elif isinstance(a, dict):
        for x, y in zip(a.items(), b.items(), strict=True):
            walk(x, y)
    elif isinstance(a, set):
        walk(sorted(a), sorted(b))
    elif a != b:
        raise AssertionError(('unequal values', typ))


def same(label, a, b):
    try:
        walk(a, b)
    except Exception as e:
        raise AssertionError((label, tests[label])) from e
    tests[label] += 1


LETTERS = 'abcdefghijklmnopqrstuvwxyzабвгдеёжзийклмнопрстуфхцчшщъыьэюя'


def textgen(r, n, m=11, alphabet=LETTERS):
    return ' '.join(''.join(r.choices(alphabet, k=r.randrange(1, m+1))) for _ in range(n))


def grammar():
    cases = [(b'', b'', b''), (bytes(range(256)), b'\0'*511, bytes(range(255, -1, -1))),
             (b'a', b'b', b'c'), (b'\0', b'\0', b'\0'), (b'qq'*350, b'qq'*350, b'qq'*350),
             (b'abc'*330, b'cba'*330, b'xxx'*330)]
    for n in range(1, 151):
        alphabet = (1, 2, 4, 9, 43, 59, 256)[n%7]
        def seq(length):
            return bytes(rng.randrange(alphabet) for _ in range(length))
        u = seq(n)
        v = u[::-1] if n%3 else seq(n)
        t = (u if n%5 == 0 else seq(1+rng.randrange(2*n)))
        cases.append((u, v, t))
    for u, v, t in cases:
        grams = [{z: lib._grams33(z) for z in dict.fromkeys((u, v, t))} for lib in (original, changed)]
        same('grams', *grams)
        if not (u and t):
            continue
        for rev in (False, True):
            a, b = [lib._transfer33((u, v), t, gm, rev) for lib, gm in zip((original, changed), grams)]
            same('transfer-reverse' if rev else 'transfer-direct', a, b)
        same('self', *[lib._self33(t, gm[t]) for lib, gm in zip((original, changed), grams)])


def evidence():
    cases = [('', ''), (' ', 'abcd'), ('№1.', 'a'), ('Ё', 'е'), ('z', 'ё'), ('xx-99_а', 'Ю! аА №7'),
             ('X'*1001, 'x'*1001), ('x '*498, 'ӣy '*331), ('q. w? э', 'ю 34 ы б'),
             ('Ппp35 йй', '\t\n \x00ЮЯ-Σ/-'), ('abc '*333, 'bca '*333), ('q'*8192, 'ю'*101)]
    for n in range(1, 66):
        a = textgen(rng, n)
        b = textgen(rng, n + 7)
        cases.append((a, (b, a, a[::-1], a.upper(), a + b)[n % 5]))
    cases.append((textgen(rng, 1270), textgen(rng, 128)))
    for doc, answer in cases:
        ab = [lib.evidence33(doc, answer, str.strip) for lib in (original, changed)]
        same('evidence', *ab)
        for g in (.0, .6999999999999998, .7, math.nextafter(.7, 1.), .99):
            same('vector', *[lib.vector33(code, g, .4) for lib, code in zip((original, changed), ab)])
        same('repeat-evidence', ab[0], changed.evidence33(doc, answer, str.strip))


def norm(s, cache):
    key = s.lower().replace('ё', 'е')
    return (key, key[:-1] if len(key)>3 else key, 0, bool(len(key)%2), key.isdigit(), len(key)%3==1)


ground = types.SimpleNamespace(_norm=norm, _TOK=re.compile(r'\w+'))
agree = lambda spans, state, extra, k: spans
def ratio(lm, c):
    return [math.fsum(t[j]*c[j] for j in range(11)) for t in lm]


def channels(lm, theta):
    return [[v*t[i] for i,v in enumerate(theta)] for t in lm]


def model_fixture():
    r = Random(SEED + 4)
    def vec(n):
        return tuple(r.uniform(-1., 1.) for _ in range(n))
    def head(n):
        return vec(n),vec(n),vec(n)
    return dict(tables=tuple(tuple(r.randrange(den+1) for _ in range(4096)) for den in (31,64)),
        letters=(vec(32),vec(32),(vec(32),vec(32))),
        xz=(None,(vec(52),vec(52),tuple(vec(53) for _ in range(5)),tuple(vec(53) for _ in range(5)))),
        gate196=head(46),theta=vec(5),conditional=vec(11),locator=(None,(vec(42),(None,head(42)))))


def token_fixture(n, r):
    words = [textgen(r, 1, 10) if i%3 else ('a', '42', 'яяя', 'bbbb')[i%4] for i in range(n)]
    a = ' '.join(w+(';' if j%6==1 else '') for j,w in enumerate(words))
    doc = ' '.join(words[::2]+words[1::6]) + ' ' + textgen(r, n//2)
    loc = [(m.start(), m.end()-1) for m in re.finditer(r'\S+', a)]
    tokens = [norm(w,{}) for w in words]
    lm = [tuple(r.randrange(2) if j==5 else r.uniform(-10., 10.) for j in range(11)) for _ in words]
    bounds = [(i,min(i+7,n),0) for i in range(0,n,7)]
    return doc, a, (dict(coords=loc, bounds=bounds, lm=lm), tokens)


def token_tests():
    r = Random(SEED+2)
    mods = original, changed
    factories = [lib._xx_factory64(ground, agree, str.strip) for lib in mods]
    model = model_fixture()
    for n in [*range(1, 63), 132, 225]:
        doc, a, pair = token_fixture(n, r)
        bounds = pair[0]['bounds']
        loc = pair[0]['coords']
        sup = [factory.support(doc) for factory in factories]
        same('support', *sup)
        same('record', *[factory.record(a, pair, s) for factory,s in zip(factories,sup)])
        base = ((loc[0][0],loc[-1][1]),)
        for bad in (0,1):
            state = (None,(0,bad,0),0,0,None)
            contexts = [[doc,None] for _ in factories]
            profiles = [factory.profile(a,pair,state,base,model,ctx) for factory,ctx in zip(factories,contexts)]
            same('profile', *profiles)
            same('profile-context', *contexts)
            same('predict', *[factory.predict(a,pair,state,base,model,ctx) for factory,ctx in zip(factories,contexts)])
        same('query38', *[lib._query38(pair, model['tables']) for lib in mods])
        g = (0., .6999999999999998, .7, math.nextafter(.7,1.), 1.)[n%5]
        xs = [lib.features38(pair,bounds,model['tables'],g) for lib in mods]
        same('features38', *xs)
        same('correction38', *[lib.correction38(x, model['letters']) for lib,x in zip(mods,xs)])
        raw = [lib.signals196(pair,model,ratio,channels) for lib in mods]
        same('signals196', *raw)
        random_spans = tuple((r.randrange(len(a)), r.randrange(len(a))) for _ in range(9))
        span_cases = [(), base, tuple(loc[::2]), random_spans, ((3,10),(8,14),(3,10),(17,4)), ((-1,-1),)]
        if n>3:
            span_cases.append(((loc[1][0]-1,loc[1][1]+1), (loc[-1][1],loc[-1][1])))
        for spans in span_cases:
            for coords in (loc, loc[::-1]):
                ids = [i for i,(x,y) in enumerate(coords) if any(l<=x<=h or l<=y<=h for l,h in spans)]
                same('inside',ids,changed._inside49(coords,spans))
            feats = [lib.features196(pair,spans,g,y) for lib,y in zip(mods,raw)]
            same('features196', *feats)
            same('score196', *[lib.score196(x,model['gate196']) for lib,x in zip(mods,feats)])
            same('drop196', *[lib.drop196(pair,spans,g,model,ratio,channels) for lib in mods])
        for possible in (True,False):
            contexts = [[doc,None,None,None] for _ in mods]
            for spans in (random_spans,base,()):
                same('switch38', *[lib.switch38(a,pair,bounds,g,spans,possible,model,ctx,str.strip)
                                   for lib,ctx in zip(mods,contexts)])
                same('switch-context', *contexts)
        # Accumulation order dominates these cancellation-prone windows.
        data = ((1.e100, -1.e100, 2.e-100, -0., .25, 0., -7.)*40)[:n]
        same('near', [original._mean33(data[max(0,i-2):i+3]) for i in range(n)], changed._near49(data))


def timing_fixtures():
    r = Random(SEED+7)
    words = textgen(r, 160).split()
    yield 'mixed', (' '.join(words), ' '.join(words[::2]+textgen(r, 80).split()))
    yield 'repeat', (('qwe эы фёё ' * 96)[:1000], ('bba cbb тю ' * 96)[:1000])
    yield 'diverse', (textgen(r, 160, alphabet=LETTERS[:26]), textgen(r, 160, alphabet=LETTERS[26:]))


def counts():
    result = {}
    for label, args in timing_fixtures():
        rows = {}
        answers = []
        for lib, tag in zip((original, changed), ('L47', 'HP49')):
            counter = collections.Counter()
            def counted(name, fn):
                def call(x):
                    counter[name] += 1
                    return fn(x)
                return call
            lib.math = types.SimpleNamespace(sqrt=math.sqrt, fsum=counted('fsum',math.fsum),log2=counted('log2',math.log2))
            try:
                answers.append(lib.evidence33(*args, str.strip))
            finally:
                lib.math = math
            rows[tag] = dict(counter)
        same('instrumented-evidence', *answers)
        result[label] = dict(rows=rows, lengths=list(map(len,args)))
    return result


def diagnose():
    approved = load('test'+SUFFIX+'.json')
    assert approved['result'] == 'pass' and approved['sizes'] == sizes
    samples = list(timing_fixtures())
    doc, a, pair = token_fixture(142, Random(SEED+9))
    model = model_fixture()
    bounds = pair[0]['bounds']
    coord = pair[0]['coords']
    raw = original.signals196(pair,model,ratio,channels)
    tasks = []
    def bundle(lib):
        return [lib.evidence33(d,q,str.strip) for _,(d,q) in samples]
    tasks.append(('evidence33-total', bundle))
    for label, args in samples:
        tasks.append((label, lambda lib,args=args:lib.evidence33(*args,str.strip)))
    text = original._texts33(samples[-1][1][0])[0]
    tasks.append(('grams',lambda lib:lib._grams33(text)))
    def makegram(lib):
        u,v = map(lib._texts33, samples[0][1])
        return u,v,{x:lib._grams33(x) for x in dict.fromkeys(u+v)}
    def transfers(lib):
        u,v,grams = makegram(lib)
        return lib._transfer33(u,v[0],grams,False),lib._transfer33(v,u[0],grams,True)
    tasks.append(('grams-and-transfers', transfers))
    tasks.append(('features196',lambda lib:lib.features196(pair, coord[::2], .7, raw)))
    tasks.append(('features38',lambda lib:lib.features38(pair,bounds,model['tables'],.7)))
    def record(lib):
        f = lib._xx_factory64(ground, agree, str.strip)
        return f.record(a, pair, f.support(doc))
    tasks.append(('record-with-support',record))
    results = {}
    for label, call in tasks:
        same('warmup',call(original),call(changed))
        times = {'L47':[], 'HP49':[]}
        for k in range(7):
            order = [('L47',original),('HP49',changed)]
            if k%2:
                order.reverse()
            for tag,lib in order:
                t = perf_counter_ns()
                call(lib)
                times[tag].append(perf_counter_ns()-t)
        mids = {name:median(ns) for name,ns in times.items()}
        results[label] = dict(samples_ns=times, median_ns=mids, ratio=mids['HP49']/mids['L47'])
        print(label,mids,'ratio',round(results[label]['ratio'],4),flush=True)
    return results


if __name__ == '__main__':
    stage = sys.argv[1]
    verify(stage)
    if stage == 'register':
        sys.exit(0)
    assert stage in ('test','diagnose')
    modules()
    record = dict(start_sha=sha(Path(stage+'-start'+SUFFIX+'.json').read_bytes()), python=VERSION,
        registration_sha=sha(Path('registration.json').read_bytes()), sizes=sizes, scope='synthetic isolated plugin')
    if stage == 'test':
        grammar()
        evidence()
        token_tests()
        record['operations'] = counts()
        print(tests, floats, sizes, record['operations'],flush=True)
    else:
        record['kernels'] = diagnose()
    verify('end')
    record.update(result='pass',done_utc=now(),comparisons=dict(tests),binary64=floats,float_sha256=fp.hexdigest())
    dump(stage+SUFFIX+'.json',record)
