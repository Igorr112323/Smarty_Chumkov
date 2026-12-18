"""CI-only open-event audit around the complete PUBLIC P44 fixture process.

Data/control scope: JSON/JSONL/CSV, archives, model/config weights and cache
files. Interpreter and installed/code modules excluded. This is Python audit
coverage, not an OS/kernel or subprocess sandbox; never use this fixture script
as a protected-data runner. Logs contain public fixture/model paths only.
"""
import hashlib, json, os, re, runpy, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
sys.path[:0]=[str(ROOT),str(ROOT/'tools')]
resultdir=(ROOT/'out/p47-fixture').resolve();resultdir.mkdir(parents=True,exist_ok=True)
fd=os.open(resultdir/'data-open-journal.jsonl',os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
# All these roots refer only to public source/config/fixture or newly created
# model artifacts. In particular no general data/ directory is permitted.
fixture=(ROOT/'tests/fixtures/p42-public-held.jsonl').resolve()
repo_sources=[(ROOT/'docs/reports/held-provenance.json').resolve(),(ROOT/'docs/reports/p26-source-preflight.json').resolve(),(ROOT/'data/v7_engineering_pilot_002_plan.json').resolve(),fixture]
roots=[(ROOT/'out/p44-fixture').resolve(),(ROOT/'out/p26-inference').resolve(),Path('/tmp/p43-encoder').resolve()]
code_roots=[(ROOT/'tools').resolve(),(ROOT/'spanver').resolve()]
python_roots=[Path(sys.base_prefix).resolve(),Path(sys.prefix).resolve()]
watched={'.json','.jsonl','.csv','.bin','.safetensors','.pt','.onnx','.gz','.zip','.model','.txt','.incomplete','.cache'}
counts={'data_opens':0,'val_opens':0,'denials':0,'by_kind':{}}
seen=set()

def record(body):
    os.write(fd,(json.dumps(body,sort_keys=True,ensure_ascii=True)+'\n').encode());os.fsync(fd)

def below(path,root):
    try:path.relative_to(root);return True
    except ValueError:return False

def hook(event,args):
    if event!='open' or not args:return
    raw=args[0]
    if isinstance(raw,int) or not isinstance(raw,(str,bytes,os.PathLike)):return
    p=Path(os.fsdecode(raw)).resolve()
    # Libraries and code modules are outside control, as directed; an explicit
    # model data source remains in scope even when under a runtime prefix.
    if any(below(p,r) for r in python_roots) and not any(below(p,r) for r in roots):return
    if any(below(p,r) for r in code_roots) and p.suffix.lower() in {'.py','.pyc','.so'}:return
    is_data=p.suffix.lower() in watched or any(below(p,r) for r in roots)
    if not is_data:return
    name=p.name.lower()
    if re.search(r'(^|[-_])val([._-]|$)',name) or any(x.lower() in {'val','validation'} for x in p.parts):
        counts['denials']+=1;record({'event':'ABORT-val','path':str(p)});raise PermissionError('VAL input denied')
    allowed=(p in repo_sources or any(below(p,r) for r in roots) or any(below(p,r) for r in code_roots))
    if not allowed:
        counts['denials']+=1;record({'event':'ABORT-outside-allowlist','path':str(p)});raise PermissionError('data open outside allowlist')
    counts['data_opens']+=1;seen.add(str(p));record({'event':'data-open','path':str(p),'mode':str(args[1]) if len(args)>1 else None})

record({'event':'fixture-intent','scope':'public synthetic only; Python audit hook; model data and paths'})
sys.addaudithook(hook)
try:
    runpy.run_path(str(ROOT/'tools/p44_three_arm_fixture.py'),run_name='__main__')
    result={'scope':'public synthetic full process, Python audit only; interpreter/libraries/code excluded',
      **counts,'unique_data_paths':len(seen),'all_observed_in_allowlist':True,
      'no_protected_held_access':True,'production_ready':False,
      'limit':'Not kernel/subprocess/native open interception; not a production HELD loader.'}
    record({'event':'fixture-complete',**result})
    print('::notice title=P47-Data-Journal-Fixture::'+json.dumps(result,separators=(',',':')))
finally:os.close(fd)
