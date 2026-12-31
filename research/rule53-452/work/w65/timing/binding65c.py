"""Strict package identity and unmodified measurement sources for timing 65."""
from pathlib import Path, PurePosixPath
from types import SimpleNamespace
import ast
import datetime
import hashlib
import importlib.util
import io
import json
import os
import re
import stat
import statistics
import sys
import zipfile

HERE = Path(__file__).resolve().parent
W65 = HERE.parent
WORK = W65.parent
CODE = WORK / 'w63/code'
ROOT = WORK / 'repo'
TOOLS = ROOT / 'tools'
PY10 = WORK.parent / 'resources/build310/tools/python.exe'
PY12 = Path('C:/UsersLocal/LOCAL_PROFILE/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe')
ABI = {'310': '3.10.11', '312': '3.12.14'}
PREVIEW = 'package/cache/i2/copy-1'
ARCHIVE = 'spanver-0.2.3+rule53.zip'
BASE = 'w65/baseline85.zip'
BASE_HASHES = {
    "w63/code/bench63.py": "cd89bc7c8c6c8b38b8c2fa60773ad4df9868c8e7f7bdfcaf01ee7c5e99f3bbb9",
    "w63/code/ops63.py": "a5a77d1987d1944cc0fdee89665743c24ad53fa4a5b56a45a455f796da541fbe",
    "w63/code/common63.py": "6b42e33cdd08bcd5222e7bca58d2ed62fd60edf5e771183ba53fdd336feeacff",
    "w63/code/funcbase63.py": "0a342df2386b49965945801efa52bdf7ecc32e4949aae94975c49b33b1929309",
    "w63/code/job63.py": "b5e1d4cbf70507c82cd680894b0d4b407c6476b6e227f6389ad5d8f79097567e",
    "w63/code/benchalt63.py": "41665b337efcf5b698ea7206cfe6814a27f166fbcc36dad224aa6bd3561d2da9",
    "repo/tools/wave62/bench62.py": "cf7a27e583596e659698693582feeb3a1a7954a09e857c35d6974000d1be1b2d",
    "repo/tools/wave62/bench_worker62.py": "f3b75ad80e8e215e6924545156929818cbeb913603f401a5c83e5a932c09dff2",
    "repo/tools/wave62/common62.py": "8f64fb130d5d20a96d8feba518e28ade90e2dd5f4ff41e2bc93f2b3d1b499f91",
    "repo/tools/wave62/audit62.py": "a6e2ab44f7b0679bd9df2fbe7596ce0aa96fb9aca146b0a2697884edf75ae853",
    "repo/tools/benchmark_protocol.py": "75a075d1bb730ca59fdcbf2209e14a3f7df468796195902bc9b5e3d394a66e61",
    "repo/tools/rule42.py": "5813cf9765ac1d257754692d40d07efb9a6f41cfaa653f1a185a65daedb72778",
    "repo/tools/rule42b.py": "00a14d16aa6e04b43543a2f704dff110033206c65c0106d9073babb2cdb02d81",
    "repo/tools/rule43b.py": "021d72c1f48da03d63960a771258cf8d65c3f6de55ec1c7a523d9ac3609163c5",
    "repo/tools/rule44.py": "b9af5adeb02e899cceed74d57089c186e51cdf54b5e1ffe95d5f157fa90b1fbe",
    "repo/tools/rule46.py": "e7276cf7519e76d8a365e3c7d04773f7f865005ff56179c25caab509172b2052",
    "repo/tools/rule47.py": "12b608bf7023f21818967cd1c0fb5e33a9f3ba3c009ecd8259594c3e2300886a",
    "repo/tools/rule48.py": "c4150f90ce9e30e9acc334b7cd7313599c343de492e794a43760a33d294fb862",
    "repo/tools/rule53.py": "96422483768fdfbffafbfcecb8326ee8bcf5f8ba198da6b8f737e18e476d09ec",
    "w64/review/Session64.ps1": "faaf1c9e4b3dd0a2f82d8d1e74d154c7585f36882951a3e10bc76484e6c57fca",
    "w65/timing/plan.md": "81c90dbce246aca2601a158dfe5156ed85324b84e0ae4891c9f2e642e807d548",
    "w65/baseline85.zip": "c226e464b5e49fc688fa8475cc94546e5ebcd1351e1df700b8767db4dc72d2e1",
    "w65/package/cache/i2/copy-1/receipt.json": "23b57c043c2589c5b7a4d28eb080d4ee97758fac453fb95830851d59705ef87f",
    "w65/package/cache/i2/copy-1/spanver-0.2.3+rule53.zip": "715f0e134533f267e0740a005f19ae56a3f8a37ef6e1798f3f334bcc80d4501b",
    "PY10": "3cce33d75d6fdae4e004d0bdf149320b3147482a9caf370079dcb9c191a1b260",
    "PY12": "c42d93504af87179011bdf7cbd81a1fd1e834ce8df36e49e34f12148e32c368d",
    "w65/timing/integration.md": "ee4779a235e7544ed2457c43bcf8ceceadd2a11016f2dc0978ef4df00d57a9d0"
}
RESOURCES = {'spanver/' + resource for resource in (
    'boundary_config.json', 'decoder_config.json', 'model_head.json', 'multispan_config.json',
    'precision_config.json', 'ranker_weights.json', 'ranker_weights_v26.zlib', 'share_calibration.json',
    'span_confidence.json', 'type_thresholds.json')} | {'README.txt'}
CAP = 8 * 1024 ** 3
MAX_ARCHIVE = 600000


def ensure(ok, what):
    if not ok:
        raise ValueError(what)


def utc():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


def digest(data):
    return hashlib.sha256(data).hexdigest()


def canonical(obj):
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, allow_nan=False, separators=(',', ':')).encode()


def strict(data):
    def mapping(entries):
        result = dict(entries)
        ensure(len(entries) == len(result), 'duplicate JSON keys')
        return result
    return json.loads(data, object_pairs_hook=mapping,
                      parse_constant=lambda name: ensure(False, 'non-finite ' + name))


def regular(path, folder=False):
    info = path.lstat()
    ensure(not getattr(info, 'st_file_attributes', 0) & 1024 and
           (stat.S_ISDIR if folder else stat.S_ISREG)(info.st_mode), 'not a plain entry: ' + path.name)
    if not folder:
        ensure(info.st_nlink == 1, 'unexpected hardlink: ' + path.name)
    return path


def same_file(path, hexdigest):
    ensure(type(hexdigest) is str and re.fullmatch('[a-f0-9]{64}', hexdigest), 'invalid SHA-256')
    content = regular(path).read_bytes()
    ensure(digest(content) == hexdigest, 'unexpected SHA-256: ' + path.name)
    return content


def store(path, payload):
    with path.open('xb') as out:
        out.write(payload)
        out.flush()
        os.fsync(out.fileno())
    return digest(payload)


def put(path, obj):
    return store(path, canonical(obj))


def copy_dir(name):
    ensure(re.fullmatch(r'package/(?:[A-Za-z0-9][A-Za-z0-9_-]*/)+copy-[1-9][0-9]*', name), 'invalid package path')
    components = name.split('/')
    ensure(not any(x.lower() in {'val', 'held', 'm7', 'data', 'test'} for x in components),
           'only a technical package is permitted')
    loc = regular(W65, True)
    for elt in components:
        loc = regular(loc / elt, True)
    ensure(loc.resolve() == W65 / name, 'noncanonical package root')
    return loc


def open_archive(data, compact):
    ensure(0 < len(data) <= MAX_ARCHIVE, 'ZIP size')
    lt = {'spanver/lt/' + n + '.py' for n in ('__init__', 'base', 'compat', 'evaluator', 'trainer', 'transformer')}
    resources = RESOURCES | lt | ({'SHA256SUMS.txt'} if compact else set())
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        entries = z.infolist()
        ensure(sum(k.file_size for k in entries) <= 32 * 1024**2, 'uncompressed budget')
        seen = set()
        for entry in entries:
            key = entry.filename
            ensure(key == entry.orig_filename and key not in ('', '.', '..'), 'unsafe ZIP name')
            ensure(key in resources or (compact and key == 'spanver/context65.zlib') or re.fullmatch(r'spanver/(?:_rules53/)?[A-Za-z_][A-Za-z0-9_]*\.py', key),
                   'unsupported ZIP member')
            ensure(key.lower() not in seen and not entry.is_dir() and not entry.flag_bits & 1, 'duplicate or protected ZIP entry')
            ensure(not stat.S_ISLNK(entry.external_attr >> 16) and entry.compress_type in (0, 8),
                   'bad ZIP member type')
            seen.add(key.lower())
        files = {entry.filename: z.read(entry) for entry in entries}
    ensure(resources <= files.keys(), 'missing bundle resource')
    ensure({'spanver/product.py', 'spanver/module.py', 'spanver/evidence34.py',
            'spanver/__init__.py'} <= files.keys(), 'missing prediction entry')
    if not compact:
        ensure(len(files) == 85 and sum(k.endswith('.py') for k in files) == 74, 'baseline cardinality')
    return files


def compare_tree(directory, members):
    regular(directory, True)
    expected_dirs = {p.as_posix() for name in members for p in PurePosixPath(name).parents if str(p) != '.'}
    found = set()
    found_dirs = set()
    for root, dirs, files in os.walk(directory, onerror=lambda exc: ensure(False, str(exc))):
        for entry, folder in [(x, True) for x in dirs] + [(x, False) for x in files]:
            p = Path(root) / entry
            key = p.relative_to(directory).as_posix()
            if folder:
                ensure(key in expected_dirs, 'extra expanded directory')
                regular(p, True)
                found_dirs.add(key)
            else:
                ensure(key in members, 'extra expanded file')
                same_file(p, members[key])
                found.add(key)
    ensure(found == set(members) and found_dirs == expected_dirs, 'incomplete expanded tree')


def literal(data, name):
    tree = ast.parse(data)
    defs = [n for n in tree.body if isinstance(n, ast.Assign) and len(n.targets) == 1
            and getattr(n.targets[0], 'id', None) == name]
    ensure(len(defs) == 1, 'missing literal ' + name)
    return ast.literal_eval(defs[0].value)


def context_member(members, recipe):
    name = 'spanver/context65.zlib'
    scales = recipe.get('scales') or {}
    if name in members or 'context65' in scales or 'raw_context' in recipe:
        ensure(name in members and 'context65' in scales and 'raw_context' in recipe,
               'incomplete context binding')
        ensure(re.fullmatch('[a-f0-9]{64}', members[name]) and members[name] == scales['context65'],
               'context SHA mismatch')
        ensure(re.fullmatch('[a-f0-9]{64}', recipe['raw_context']), 'decoded context SHA')
        if recipe.get('storage') == 'L65a':
            ensure(scales.get('decoded') == recipe['raw_context'] and scales.get('size') == recipe['raw_length'],
                   'context representation mismatch')


def compact_tree(folder, expected_zip, expected_receipt):
    rec = strict(same_file(folder / 'receipt.json', expected_receipt))
    ensure(rec['zip'] == expected_zip and rec['zip_ok'] is True, 'unapproved ZIP')
    data = same_file(folder / ARCHIVE, expected_zip)
    ensure(rec['bytes'] == len(data) and rec['margin'] == MAX_ARCHIVE - len(data), 'receipt ZIP size')
    files = open_archive(data, True)
    members = {k: digest(b) for k, b in files.items()}
    ensure(len(files) == rec['files'] and strict(same_file(folder / 'members.json', rec['members'])) == members,
           'member-by-member receipt')
    manifest = ''.join(members[name] + '  ' + name + '\n' for name in sorted(members) if name != 'SHA256SUMS.txt')
    ensure(files['SHA256SUMS.txt'] == manifest.encode(), 'invalid internal manifest')
    for field, key in (('manifest', 'SHA256SUMS.txt'), ('code', 'spanver/product.py'),
                       ('active_config', 'spanver/rule53.py'), ('web', 'spanver/web.py')):
        ensure(rec[field] == members[key], 'receipt ' + field)
    app = strict(same_file(folder / 'approval.json', rec['approved']))
    recipe = rec['recipe']
    context_member(members, recipe)
    ensure(app['zip'] == expected_zip and app['baseline'] == recipe['baseline']
           and len(app['files']) == rec['delta'] and app['files'].items() <= members.items(), 'approval mismatch')
    ensure(literal(files['spanver/__init__.py'], '__version__') == '0.2.3', 'version mismatch')
    ensure(recipe['fold'] == 'full' and recipe['route'] == rec['mode'] and
           literal(files['spanver/rule53.py'], 'NAME') == recipe['method'], 'variant mismatch')
    ensure(recipe.get('ranker') in (None, members['spanver/ranker_weights.json']), 'ranker mismatch')
    for field in ('spanver/feat65.py', 'spanver/_rules53/rule53.py'):
        ensure(field in members, 'missing compact features or rule')
    compare_tree(folder / 'expanded', members)
    return dict(zip=expected_zip, receipt=expected_receipt, bytes=len(data), mode=rec['mode'],
                variant=recipe['method'], files=len(files), members=rec['members'],
                approval=rec['approved'], product=rec['code'], active=rec['active_config'],
                expanded=digest(canonical(members))), members


def baseline_tree(directory):
    raw = same_file(WORK / BASE, BASE_HASHES[BASE])
    files = open_archive(raw, False)
    ensure(literal(files['spanver/__init__.py'], '__version__') == '0.2.3', 'baseline version mismatch')
    members = {k: digest(v) for k, v in files.items()}
    directory.mkdir()
    for name, b in files.items():
        path = directory / name
        path.parent.mkdir(exist_ok=True, parents=True)
        store(path, b)
    compare_tree(directory, members)
    return dict(zip=BASE_HASHES[BASE], bytes=len(raw), files=len(files), expanded=digest(canonical(members)),
                product=members['spanver/product.py'], external=BASE_HASHES['repo/tools/rule53.py']), members


# Select unchanged definitions, not the registry/grid and experiment imports.
# Keys absent from this list are never evaluated by the orchestrator.
COMMON = {
    'repo/tools/wave62/common62.py': ('now', 'read', 'jbytes'),
    'repo/tools/wave62/audit62.py': ('sha',),
    'w63/code/common63.py': ('GLOBAL', 'SELECTION', 'plan', 'lock'),
    'w63/code/funcbase63.py': ('env_clean', 'registered'),
    'w63/code/ops63.py': ('OPS', 'new_marker'),
    'w63/code/bench63.py': ('PINS', 'ORIGINAL', 'EXT', 'command', 'pair', 'cases', 'pin', 'trial'),
}
FIXTURE = 'repo/tools/benchmark_protocol.py'
SCENARIOS = 'repo/tools/wave62/bench62.py'
WORKER = 'repo/tools/wave62/bench_worker62.py'
JOB = 'w63/code/job63.py'
ALT = 'w63/code/benchalt63.py'
EXTRACT = {**COMMON, FIXTURE: ('SIZES', 'SESSION_LIMITS', 'LIMITS', 'scenarios'),
           SCENARIOS: ('scenarios',)}


def verified_sources():
    contents = {}
    for key, expected in BASE_HASHES.items():
        if key.startswith(('w63/code/', 'repo/tools/', 'w64/review/', 'w65/timing/')):
            contents[key] = same_file(WORK / key, expected)
    for key, path in [('PY10', PY10), ('PY12', PY12)]:
        ensure(path.is_file() and digest(path.read_bytes()) == BASE_HASHES[key], 'Python executable ' + key)
    return contents


def definitions(path, data, wanted):
    picked = []
    keys = []
    for node in ast.parse(data, str(path)).body:
        if isinstance(node, ast.FunctionDef):
            name = node.name
        elif isinstance(node, ast.Assign) and len(node.targets) == 1:
            name = getattr(node.targets[0], 'id', '')
        else:
            continue
        if name in wanted:
            picked.append(node)
            keys.append(name)
    ensure(len(keys) == len(wanted) and set(keys) == set(wanted), 'missing or duplicated definitions: ' + str(path))
    return ast.Module(body=picked, type_ignores=[])


def static_sources():
    """Verify executable hash bindings and parse selected source nodes without executing them."""
    contents = verified_sources()
    selected = {}
    for path, names in EXTRACT.items():
        body = definitions(WORK / path, contents[path], names)
        compile(body, str(WORK / path), 'exec', dont_inherit=True)
        selected[path] = list(names)
    for path in (JOB, WORKER, ALT):
        compile(contents[path], str(WORK / path), 'exec', dont_inherit=True)
    pinned = literal(contents['w63/code/bench63.py'], 'PINS')
    ensure(all(BASE_HASHES['repo/' + key] == h for key, h in pinned.items()), 'historical PINS changed')
    return contents, selected


def load_bench():
    """Real controller only. No selector, detector, training data or test registry imported."""
    ensure(os.name == 'nt' and not sys.flags.optimize and sys.flags.isolated and sys.flags.no_site
           and sys.dont_write_bytecode and sys.flags.utf8_mode, 'use CPython -I -B -S -X utf8')
    ensure(sys.version.split()[0] == ABI['312'] and Path(sys.executable).resolve() == PY12.resolve(), 'controller CPython')
    ensure(Path(os.environ['PY10']).resolve() == PY10.resolve() and
           Path(os.environ['ROOT_PROJECT']).resolve() == ROOT and
           Path(os.environ['WORK63']).resolve() == WORK / 'w63', 'use Session64.ps1')
    data, chosen = static_sources()

    def module(name, key):
        path = WORK / key
        obj = importlib.util.module_from_spec(importlib.util.spec_from_file_location(name, str(path)))
        exec(compile(data[key], str(path), 'exec', dont_inherit=True), vars(obj))
        return obj

    def include(key, scope):
        body = definitions(WORK / key, data[key], EXTRACT[key])
        exec(compile(body, str(WORK / key), 'exec', dont_inherit=True), scope)

    base = {'__name__': 'benchmark_protocol'}
    include(FIXTURE, base)
    scenarios = {'__name__': 'bench62', 'baseline': SimpleNamespace(**base)}
    include(SCENARIOS, scenarios)
    ns = dict(__file__=str(CODE / 'bench63.py'), __name__='bench63', CODE=CODE, ROOT=ROOT,
              PLANS=WORK / 'w63/plans', Path=Path, sys=sys, os=os, datetime=datetime,
              hashlib=hashlib, statistics=statistics, json=json, re=re,
              earlier=module('bench_worker62', WORKER), timed=module('job63', JOB).timed,
              bench62=SimpleNamespace(**scenarios))
    for key in COMMON:
        include(key, ns)
    result = SimpleNamespace(**ns)
    pins = result.pin()
    ensure(pins['program'] == BASE_HASHES['w63/code/bench63.py'] and pins['job'] == BASE_HASHES[JOB]
           and pins['extra'] == BASE_HASHES[ALT] and pins['ops'] == BASE_HASHES['w63/code/ops63.py'],
           'historical pin mismatch')
    return result, {'pins': pins, 'nodes': chosen,
                    'verified': {path: digest(b) for path, b in data.items()},
                    'ops_plan': result.OPS, 'python': {k: BASE_HASHES[k] for k in ('PY10', 'PY12')}}
