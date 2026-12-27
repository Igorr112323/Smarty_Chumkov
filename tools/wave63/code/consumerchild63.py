"""Offline synthetic call of ordinary evaluate_pairs. No split is loaded or resolved."""
from pathlib import Path
import sys,os,json,hashlib
from collections import Counter
root=Path.cwd().resolve()
assert __debug__ and sys.flags.isolated and sys.flags.no_site and sys.flags.dont_write_bytecode
assert sys.version.split()[0]=='3.10.11' and root.drive.upper()=='F:'
measure=json.loads(sys.stdin.buffer.read())
allow=measure['allow']
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
prefix=root/'spanver'
events=Counter()
reads=Counter()
def tracer(key,argv):
    if key.startswith('socket.') or key.startswith('subprocess.') or key in ('os.remove','os.rename','os.system','os.mkdir','os.rmdir'):
        raise RuntimeError('Isolated calculation')
    if key=='open':
        name,mode,flags=argv
        if flags&(os.O_WRONLY|os.O_RDWR|os.O_CREAT|os.O_TRUNC|os.O_APPEND):
            raise RuntimeError('Read-only calculation')
        if isinstance(name,(str,bytes)):
            p=Path(os.fsdecode(name))
            if p.suffix.lower() in ('.json','.zlib','.dat','.b85','.bin','.z','.jsonl','.txt','.npz','.safetensors','.onnx','.csv','.yaml','.yml'):
                p=p.resolve()
                assert p.parent==prefix and p.name in allow
                reads[p.name]+=1
sys.addaudithook(tracer)
sys.path.insert(0,str(root))
from spanver import evaluate,module,product
for name,obj in [('evaluate',evaluate),('module',module),('product',product)]:
    assert Path(obj.__file__).resolve()==prefix/(name+'.py')
assert evaluate.verify is module.verify and evaluate.verify is not product.verify
rows=measure['rows']
assert len(rows)==1536 and all(set(r)=={'model_output','document_text','spans'} for r in rows)
results=[]
codes={module.verify.__code__:'module',product.verify.__code__:'product'}
def profile(frame,event,value):
    if event=='return' or event=='call':
        code=frame.f_code
        if code in codes:
            label=codes[code]
            events[label+'_'+event]+=1
            if event=='call':
                p=frame.f_locals
                assert p['question'] is None and p['answer']==rows[len(results)]['model_output'] and p['document']==rows[len(results)]['document_text']
            if event=='return':
                results.append([[int(x['start']),int(x['end'])] for x in value['spans']])
reads.clear()
sys.setprofile(profile)
try:meter=evaluate.evaluate_pairs(rows)
finally:sys.setprofile(None)
assert len(results)==1536
print(json.dumps(dict(events=dict(events),opened=dict(reads),coordinates=results,
              counters={z:{t:meter[z].get(t) for t in ('tp','fp','fn','tn')} for z in
              ('span_level','token_level','pair_existence','fragment_candidate_level')},
              outside=meter['fragment_candidate_level']['out_of_universe_predictions'],n=meter['n_pairs'],
              hashes=measure['hashes'],py=sys.version.split()[0]),sort_keys=True,separators=(',',':')))
