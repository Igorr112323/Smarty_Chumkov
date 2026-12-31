"""Self-contained semantic checks. Never import a product package or read a corpus."""
from pathlib import Path
import ast
import hashlib
import json
import os
import re
import sys
import traceback
import zlib

HERE = Path(__file__).resolve().parent
assert HERE == Path('F:/Smarty_Chumkov_work/work/w65/facts')
assert Path(os.environ['TEMP']) == HERE / 'scratch'
assert sys.flags.isolated and sys.flags.dont_write_bytecode and sys.flags.utf8_mode and sys.flags.no_site
assert not sys.flags.optimize and len(sys.argv)==3
ABI = sys.version.split()[0]
assert ABI in ('3.10.11','3.12.14')
variant, batch = sys.argv[1:]
assert re.fullmatch(r'first|r[1-9]\d*',variant) and re.fullmatch(r'[a-z][a-z0-9]+',batch)
SRC = HERE if variant == 'first' else HERE/variant
OUT = HERE/'checks'/batch/ABI
OUT.mkdir(parents=True)
KIND = {'number','temporal','entity','contradiction','scope','omission','unsupported_addition'}


def digest(b):
    return hashlib.sha256(b).hexdigest()


def fixed(file, checksum):
    raw = file.read_bytes()
    assert digest(raw) == checksum, file
    return raw


def jbytes(record):
    return json.dumps(record, allow_nan=False, ensure_ascii=False, sort_keys=True, separators=(',',':')).encode()


def put(name, record):
    data = jbytes(record)+b'\n'
    with (OUT/name).open('xb') as f:
        f.write(data)
    return digest(data)


def main():
    reg = json.loads(fixed(HERE/'registration.json','f2b078117451f6ab5a9ed0592b7f7b6297636d9ede8cd4a43e6ab3abee75a060'))
    fixed(HERE/'plan.md',reg['plan'])
    inputs = json.loads((SRC/'inputs.json').read_bytes())
    fixed(HERE/'check.py',inputs['check'])
    fixed(HERE/'examples.py',inputs['examples'])
    source = fixed(SRC/'facts65.py',inputs['facts'])
    start = put('start.json',dict(abi=ABI,inputs=inputs,variant=variant,registration=digest((HERE/'registration.json').read_bytes())))
    tree = ast.parse(source)
    fns = []
    for n in tree.body:
        if isinstance(n,ast.FunctionDef):
            assert not n.decorator_list
            fns.append(n.name)
        elif isinstance(n,ast.Import):
            assert [a.name for a in n.names] == ['re']
        elif isinstance(n,ast.Assign):
            ast.literal_eval(n.value)
        else:
            assert isinstance(n,ast.Expr) and isinstance(n.value,ast.Constant)
    assert fns == ['evidence'] and not any(isinstance(n,(ast.ImportFrom,ast.Global)) for n in ast.walk(tree))
    space = {'__name__':'facts65'}
    exec(compile(source,'facts65.py','exec'),space)
    infer = space['evidence']
    sys.path.insert(0,str(HERE))
    import examples as ex
    failed = []
    summary = dict(samples=0, matches=0, bounded=0, repeat=0, positive=0, supported=0, defer=0)
    actual, oracle = hashlib.sha256(), hashlib.sha256()
    labels = {}
    for case, marked, document, unsure in ex.cases():
        answer, expected = ex.parse(marked)
        if unsure:
            expected = None
        summary['samples'] += 1
        summary['defer' if expected is None else 'positive' if expected else 'supported'] += 1
        for _,_,label in expected or ():
            labels[label] = labels.get(label,0)+1
        oracle.update(jbytes([case, expected]))
        try:
            out = infer(answer,document)
            if out is not None:
                assert type(out) == tuple
                previous = -1
                for item in out:
                    assert type(item) == tuple and len(item)==3
                    l,h,label = item
                    assert type(l) is type(h) is int and previous<l<=h<len(answer)
                    assert label in KIND and answer[l:h+1].strip()==answer[l:h+1]
                    previous=h
            summary['bounded'] += 1
            assert out == infer(answer,document)
            summary['repeat'] += 1
            actual.update(jbytes([case,out]))
            if out != expected:
                failed.append(dict(case=case, expected=expected, returned=out))
            else:
                summary['matches'] += 1
        except Exception as err:
            failed.append(dict(case=case, error=type(err).__name__,detail=traceback.format_exc()))
    df = zlib.compressobj(9,zlib.DEFLATED,-15)
    packed = df.compress(source)+df.flush()
    assert zlib.decompress(packed,-15)==source
    outcome = dict(abi=ABI,variant=variant,begin=start,inputs=inputs,
                  lexical_labels=labels,stats=summary,errors=failed,
                  actual=actual.hexdigest(),expected=oracle.hexdigest(),
                  source_bytes=len(source),deflate_bytes=len(packed),size_ok=len(packed)<=5000,
                  synthetic=True,passed=not failed)
    h = put('result.json',outcome)
    print(ABI,h,summary,'DEFLATE',len(packed))
    print('failures',len(failed),json.dumps(failed[:9],ensure_ascii=False))
    return 1 if failed else 0


if __name__=='__main__':
    raise SystemExit(main())
