"""Post-comparison attribution only. Reads the existing synthetic test per Python."""
from pathlib import Path
from collections import Counter
from hashlib import sha256
import json
import math
import runpy
import struct
import sys

D = runpy.run_path('check49.py')
G = D['modules'].__globals__
sfx = G['SUFFIX']
G['verify']('end')
dump,load = G['dump'], G['load']
tested = load('test'+sfx+'.json')
assert tested['result'] == 'pass'


def capture():
    G['modules']()
    buf = bytearray()
    discrete = sha256()
    rows = []
    call = G['same']
    walk = G['walk']
    def trace(a,b):
        if isinstance(a,float):
            buf.extend(struct.pack('!d',a))
        elif not isinstance(a,(list,tuple,dict,set)):
            discrete.update(repr(a).encode('utf8'))
            discrete.update(b'\0')
        return walk(a,b)
    def same(label,a,b):
        off = len(buf)//8
        call(label,a,b)
        rows.append([label,off,len(buf)//8])
    G['walk'], G['same'] = trace,same
    for action in ('grammar','evidence','token_tests','counts'):
        G[action]()
    digest = sha256(buf).hexdigest()
    assert digest == tested['float_sha256'] == G['fp'].hexdigest()
    assert dict(G['tests']) == tested['comparisons']
    probe = {}
    inputs = [k/1024. for k in range(1,2050)] + [float(k) for k in range(1,146)]
    for label in ('log2','log','log1p','sqrt','exp'):
        fn = getattr(math,label)
        vec = [fn(k) for k in inputs]
        probe[label] = sha256(b''.join(struct.pack('!d',v) for v in vec)).hexdigest()
    with open('trace'+sfx+'.bin','xb') as f:
        f.write(buf)
    result = dict(float_sha256=digest,discrete_sha256=discrete.hexdigest(),rows=rows,
        probe=probe, crossed_against=sha256(Path('test'+sfx+'.json').read_bytes()).hexdigest())
    print(digest,result['discrete_sha256'],probe,flush=True)
    dump('trace'+sfx+'.json',result)


def compare():
    l,r = load('trace310.json'), load('trace312.json')
    assert l['rows'] == r['rows']
    def values(s):
        raw = Path('trace'+s+'.bin').read_bytes()
        assert sha256(raw).hexdigest() == load('trace'+s+'.json')['float_sha256']
        return [v for v, in struct.iter_unpack('!d',raw)]
    x,y = values('310'), values('312')
    bad,counts,peak,first = Counter(),Counter(),{},{}
    for label,lo,hi in l['rows']:
        counts[label]+=hi-lo
        for pos in range(lo,hi):
            if x[pos].hex()!=y[pos].hex():
                bad[label]+=1
                peak[label]=max(peak.get(label,0.),abs(x[pos]-y[pos]))
                first.setdefault(label,[pos,x[pos].hex(),y[pos].hex()])
    result = dict(total=len(x),count_by_label=dict(counts),differ_by_label=dict(bad),
          peak_by_label=peak, first_difference=first,
          discrete_same=l['discrete_sha256']==r['discrete_sha256'],
          probe_same={k:l['probe'][k]==r['probe'][k] for k in l['probe']})
    dump('cross-summary.json',result)
    print(result,flush=True)


if __name__=='__main__':
    {'capture':capture,'compare':compare}[sys.argv[1]]()
