"""Isolated first and subsequent loads. Produces no numbers from the model itself."""
import sys,time
begin=time.perf_counter_ns
assert __debug__ and sys.flags.no_site and sys.flags.isolated and sys.flags.dont_write_bytecode
s=begin()
from pathlib import Path
import hashlib,json,zlib
HOME=Path(__file__).resolve().parent
sys.path.insert(0,str(HOME))
from decimals64 import _unpack64,exact_json
stop=begin()
path=Path(sys.argv[1]).resolve()
assert HOME in path.parents
packed_sha,raw_sha,exact_sha=sys.argv[2:]
def run():
    t0=begin()
    b=path.read_bytes()
    t1=begin()
    if hashlib.sha256(b).hexdigest()!=packed_sha:raise ValueError('Wrong packed model')
    t2=begin()
    raw=zlib.decompress(b)
    t3=begin()
    if hashlib.sha256(raw).hexdigest()!=raw_sha:raise ValueError('Wrong content')
    t4=begin()
    cfg=_unpack64(raw)
    t5=begin()
    if hashlib.sha256(exact_json(cfg)).hexdigest()!=exact_sha:raise ValueError('Wrong values or key order')
    return [t1-t0,t2-t1,t3-t2,t4-t3,t5-t4,t5-t0]
samples=[run() for _ in range(10)]
print(json.dumps({'python':sys.version.split()[0],'import_ns':stop-s,
    'ns_columns':['file','sha_compressed','deflate','sha_content','parse','full'],
    'first':samples[0],'repeat':samples[1:],'exact':True}))
