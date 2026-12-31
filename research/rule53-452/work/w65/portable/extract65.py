"""Static extraction. Only verified Python members and ten product resources are admissible."""
import ast
import hashlib
import io
import json
from pathlib import Path, PurePosixPath
import re
import sys
import zipfile

ROOT = Path(__file__).resolve().parent
SRC = ROOT.parent / 'original'
PROOF = 'ec5c98703838db6eb2ae441f64a6aed208af921750481897cdd430a8c4c497f6'
PARENT_PLAN = 'c0241f4b6e5c70e94237b9ca7df17176a10b4d0ea91c811d8c605f8e0e81d8f3'
PLAN = '0c05bccec096e6d1c461bb4e01cc36365589a6c3fd3ca4ede72d877633deb75b'
ABI = ('3.10.11', '3.12.14')
PACK = 'spanver-0.2.3+rule53.zip'
PY = """__init__ __main__ answer_json answer_risk api assertions batched_features boundaries build
candidates claim_evidence claim_inference claims cli compact_claims compiled_encoder compliance
decode detector encoder_adapter ensemble entity_support eval_report evaluate evidence34 exact_forests
fast_features fresh_ranker io_csv io_parquet levers_runtime_v6 lexfeat lexical_v6 local_model
local_ranker locate logic_support lt/__init__ lt/base lt/compat lt/evaluator lt/trainer lt/transformer
model_features model_runtime model_score module multispan pair_verifier pairs precision product
protocol_candidates qc quantized_encoder question_features ragtruth ranker report russian_stem
selective_refinement share_calibration snap span_confidence span_detector split splits stage_train
support_windows token_ranges tree_model types update web""".split()
ASSETS = """boundary_config.json decoder_config.json model_head.json multispan_config.json
precision_config.json ranker_weights.json ranker_weights_v26.zlib share_calibration.json
span_confidence.json type_thresholds.json""".split()
MEMBERS = ['README.txt'] + ['spanver/'+s+'.py' for s in PY] + ['spanver/'+s for s in ASSETS]
# Second extraction, independent of the graph. Positions are in verified source texts.
LINES = {
    'rule42': [31,42,43,63,70],
    'rule42b': [],
    'rule43b': [40,55,56,60,64,65,76,81,110,119],
    'rule44': [47,48,57,58,82,86,90,122,136,140,144],
    'rule46': [44,54,57,71,77,92,96,104],
    'rule47': [48,50,60,79,93,100,127],
    'rule48': [51,53,54,56,*range(58,66),67,68,69,82,86,91,96,107,111,121],
    'rule53': [64,66,67,96,124],
}
ROUTES = {'re', 'math', 'collections', 'tools', 'spanver.support_windows',
          'spanver.russian_stem', 'spanver.protocol_candidates'}
HOOK = b'        spans = select(answer,document)\n'
ADDED = (b'        from .rule53 import transform\n'
         b'        spans = transform(spans,answer,document)\n')
FLAT = b'''"""Exact rule53 post-processing. No post-hook is installed in this baseline."""
from ._rules53.rule53 import transform as _rule53, MERGE_G, MERGE_B


def transform(spans, answer, document, merge_g=MERGE_G, merge_b=MERGE_B, *, after=None):
    result = _rule53(spans, answer, document, merge_g, merge_b)
    if after is None:
        return result
    return after(result, answer, document)
'''

def sha(b):
    return hashlib.sha256(b).hexdigest()

def encode(obj):
    return (json.dumps(obj, ensure_ascii=False, allow_nan=False, indent=2, sort_keys=True)+'\n').encode()

def tag(label):
    if not re.fullmatch('[a-z][a-z0-9-]{0,40}', label):
        raise ValueError('Unexpected output name')
    path = ROOT / label
    if path.resolve() != path or path.parent != ROOT:
        raise ValueError('Unexpected output path')
    return path

def save(path, data):
    assert ROOT in path.resolve().parents and path.resolve() == path
    path.parent.mkdir(exist_ok=True, parents=True)
    with path.open('xb') as out:
        out.write(data)
    assert path.read_bytes() == data
    return sha(data)

def required(path, want):
    if path.resolve() != path or path.is_symlink() or not path.is_file():
        raise ValueError('Regular file required')
    raw = path.read_bytes()
    if sha(raw) != want:
        raise ValueError('Input binding changed')
    return raw

def original():
    if not (__debug__ and sys.flags.isolated and sys.flags.no_site and sys.flags.dont_write_bytecode):
        raise RuntimeError('Use -I -B -S without optimizations')
    assert ROOT == Path('F:/Smarty_Chumkov_work/work/w65/portable')
    assert sys.version.split()[0] in ABI
    required(ROOT/'plan.md', PLAN)
    required(ROOT.parent/'plan.md', PARENT_PLAN)
    binding = json.loads(required(SRC/'proof.json', PROOF))['files']
    assert len(PY)==74 and len(ASSETS)==10 and len(set(MEMBERS))==85
    paths = ['zip023/'+k for k in MEMBERS] + ['work/repo/tools/'+k+'.py' for k in LINES]
    assert len(set(paths)) == 93
    source = {k:required(SRC/k, binding[k]) for k in paths}
    files = {n:source['zip023/'+n] for n in MEMBERS}
    rules = {k:source['work/repo/tools/'+k+'.py'].decode('utf-8') for k in LINES}
    return files, rules

def closure(rules):
    tables, nodes = {}, {}
    for name, source in rules.items():
        top = {}
        for node in ast.parse(source).body:
            if isinstance(node, (ast.FunctionDef, ast.ClassDef)):
                top[node.name] = node
            elif isinstance(node, ast.Assign):
                for t in node.targets:
                    if isinstance(t, ast.Name):
                        top[t.id] = node
            elif isinstance(node, (ast.Import, ast.ImportFrom)):
                for a in node.names:
                    top[a.asname or a.name] = node
        tables[name] = top
        nodes[name] = set()
    def walk(mod, key):
        item = tables[mod].get(key)
        if item is None or item in nodes[mod]:
            return
        nodes[mod].add(item)
        for x in ast.walk(item):
            if isinstance(x, ast.Name) and isinstance(x.ctx, ast.Load):
                walk(mod, x.id)
            elif isinstance(x, ast.Attribute) and isinstance(x.value, ast.Name) and x.value.id in tables:
                walk(x.value.id, x.attr)
    walk('rule53', 'transform')
    return {k:sorted(n.lineno for n in v) for k,v in nodes.items()}

def reference(rules):
    out = {'__init__.py': b''}
    for m, text in rules.items():
        lines = text.splitlines(keepends=True)
        index = {n.lineno:n for n in ast.parse(text).body}
        selected = [index[n] for n in LINES[m]]
        for node in selected:
            if isinstance(node, ast.ImportFrom):
                assert node.module in ROUTES
            if isinstance(node, ast.Import):
                assert all(n.name == 're' for n in node.names)
        src = ''.join(''.join(lines[n.lineno-1:n.end_lineno])+'\n' for n in selected)
        for n in ast.walk(ast.parse(src)):
            if isinstance(n, ast.Call) and isinstance(n.func, ast.Name):
                assert n.func.id not in {'open','exec','eval','__import__','compile','input','print'}
        out[m+'.py'] = src.encode('utf-8')
    assert len(out)==9
    return out

def derived(files, rules):
    graph = closure(rules)
    if graph != LINES:
        changed = {k:sorted(set(graph[k]) ^ set(LINES[k])) for k in LINES if graph[k] != LINES[k]}
        raise ValueError('Reference/closure line discrepancy '+repr(changed))
    oracle = reference(rules)
    result = files.copy()
    for name, raw in oracle.items():
        data = raw.replace(b'from tools import rule', b'from . import rule')
        assert data.replace(b'from . import rule', b'from tools import rule')==raw
        assert b'from tools' not in data and b'import tools' not in data
        ast.parse(data)
        result['spanver/_rules53/'+name] = data
    result['spanver/rule53.py'] = FLAT
    k = 'spanver/product.py'
    assert files[k].count(HOOK)==1 and ADDED not in files[k]
    result[k] = files[k].replace(HOOK, HOOK+ADDED)
    assert result[k].replace(ADDED, b'') == files[k]
    assert result[k].index(b'start = time.perf_counter()') < result[k].index(HOOK) < result[k].index(ADDED)
    assert result[k].index(ADDED) < result[k].index(b'share,meta = estimate(') < result[k].index(b'result = attach(')
    assert sum(result[n]==files[n] for n in files)==84
    assert len(result)==95
    ast.parse(FLAT)
    ast.parse(result[k])
    result['SHA256SUMS.txt'] = manifest(result)
    return result

def manifest(files):
    return ''.join(sha(files[k])+'  '+k+'\n' for k in sorted(files) if k!='SHA256SUMS.txt').encode('ascii')

def archive(files):
    dst = io.BytesIO()
    with zipfile.ZipFile(dst, 'w', compression=zipfile.ZIP_DEFLATED) as z:
        for name, body in sorted(files.items()):
            assert name.isascii() and '\\' not in name and ':' not in name
            assert '..' not in PurePosixPath(name).parts and not name.startswith('/')
            info = zipfile.ZipInfo(name, (1980,1,1,0,0,0))
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            info.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(info, body, compresslevel=9)
    return dst.getvalue()

def check_zip(raw, expected):
    assert len(raw)<=600000
    with zipfile.ZipFile(io.BytesIO(raw)) as package:
        assert package.namelist() == sorted(expected)
        assert len(set(n.casefold() for n in package.namelist()))==96
        assert all(x.compress_type==zipfile.ZIP_DEFLATED for x in package.infolist())
        items = {n:package.read(n) for n in expected}
    assert items==expected and items['SHA256SUMS.txt']==manifest(items)
    return items
