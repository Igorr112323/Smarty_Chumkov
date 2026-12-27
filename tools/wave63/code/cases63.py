"""Run sealed, data-free, protocol boundary cases against the exact public reference and a portable excerpt."""
from pathlib import Path
import sys,os,ast,hashlib,subprocess,json,datetime
sys.path.insert(0,str(Path(__file__).resolve().parent))
from collect63 import w,r,k,copy,ev,put,filehash,read
area=w/'publication/protocol'
program=w/'code/intervals63.py'
names=('_intersection','_covers','gold_coverage_counts','one_to_one_counts','ratio','_f1','_block','metrics')
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def item(path,value):
    with path.open('xb') as f:f.write(json.dumps(value,sort_keys=True,indent=2).encode()+b'\n')
def functions():
    original=r/'tools/rule39.py'
    assert filehash(original)==read(ev/'audit/open.json')['approved']['tools/rule39.py']
    text=original.read_text('utf-8')
    tree=ast.parse(text)
    pieces=[ast.get_source_segment(text,node) for node in tree.body if isinstance(node,ast.FunctionDef) and node.name in names]
    assert len(pieces)==8
    raw=('\n\n\n'.join(pieces)+'\n').encode()
    assert b'HELD' not in raw and b'load_rows' not in raw and b'open(' not in raw
    out=k/'source/protocol/coverage.py'
    put(out,raw)
    return filehash(out)
def launch():
    assert __debug__ and sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode
    cfg=read(ev/'audit/open.json')['approved']
    for n in ('spanver/evaluate.py','spanver/protocol_candidates.py','tools/rule39.py'):
        assert cfg[n]==filehash(r/n)
        if n.startswith('spanver/'):assert cfg[n]==filehash(k/'source/compact'/n)
    check=functions()
    py10=Path(os.environ['PY10'])
    registration=area/'registration.json'
    item(registration,dict(utc=now(),plan=filehash(area/'plan.md'),program=filehash(program),code=filehash(Path(__file__)),
          formula=cfg['tools/rule39.py'],strict=cfg['spanver/evaluate.py'],universe=cfg['spanver/protocol_candidates.py'],
          excerpt=check,independent=filehash(w/'code/recount63.py'),py312=filehash(Path(sys.executable)),py310=filehash(py10)))
    print('Registered',filehash(registration),flush=True)
    results=[]
    for target,exe,path in [('repo',Path(sys.executable),r),('kit',py10,k/'source/compact')]:
        result=subprocess.run([str(exe),'-I','-B','-S','-X','utf8',str(program),target,str(path),str(w/'code')],
                              stdout=subprocess.PIPE,cwd=area,timeout=240,check=True)
        data=json.loads(result.stdout)
        item(area/(target+'.json'),data)
        print(target,data['exhaustive'],data['explicit'],filehash(area/(target+'.json')),flush=True)
        results.append(data)
    assert results[0]==results[1]
    item(area/'complete.json',dict(utc=now(),registration=filehash(registration),original=filehash(area/'repo.json'),
        extracted=filehash(area/'kit.json'),cpu=['3.12.14','3.10.11'],equal=True))
    print('Sealed',filehash(area/'complete.json'))
if __name__=='__main__':launch()
