"""One pass, synthetic answer/document strings only. Do not run with any files from corpora."""
import os,sys,json,hashlib,math
from pathlib import Path
def sha(x):return hashlib.sha256(x).hexdigest()
p=Path.cwd().resolve()
assert sys.version.split()[0]=='3.10.11' and sys.flags.isolated and sys.flags.no_site and sys.flags.dont_write_bytecode
assert __debug__ and p.drive==Path(os.environ['TEMP']).drive=='F:'
assert sha(Path(sys.executable).read_bytes())==sys.argv[1]
def guard(evt,args):
    if evt.startswith('socket.') or evt in ('os.remove','os.rename','os.system','subprocess.Popen','os.mkdir','os.rmdir'):
        raise RuntimeError('offline, read only')
    if evt=='open':
        path,mode,flags=args
        assert not flags&(os.O_RDWR|os.O_CREAT|os.O_WRONLY|os.O_TRUNC|os.O_APPEND)
        if isinstance(path,str) and Path(path).suffix.lower() in ('.dat','.zlib','.json','.npz','.jsonl','.b85','.bin','.z','.csv'):
            assert Path(path).resolve().is_relative_to(p)
sys.addaudithook(guard)
sys.path.insert(0,str(p))
from spanver.product import verify
assert Path(sys.modules['spanver.product'].__file__).resolve()==p/'spanver/product.py'
for msg in sys.stdin.buffer:
    pair=json.loads(msg)
    assert len(pair)==2 and all(type(x) is str for x in pair)
    a,d=pair
    entry=verify(a,d,backend='compact')
    m=entry['meta']
    m.pop('elapsed_ms')
    assert m['answer_len']==len(a) and m['doc_len']==len(d) and m['backend']=='compact'
    assert m['n_spans']==len(entry['spans'])
    assert all(0<=entry[name]<=1 for name in ('ai_share','answer_risk'))
    for x in entry['spans']:
        l,h=x['start'],x['end']
        assert 0<=l<=h<len(a) and x.get('text',a[l:h+1])==a[l:h+1]
    out=json.dumps(entry,sort_keys=True,ensure_ascii=False,allow_nan=False,separators=(',',':')).encode()
    sys.stdout.buffer.write(out+b'\n')
    sys.stdout.buffer.flush()
