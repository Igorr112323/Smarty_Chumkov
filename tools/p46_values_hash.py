"""Canonical value SHA for separately captured public synthetic fixtures."""
import hashlib,json,math,sys
from pathlib import Path
assert len(sys.argv)==3

def leaves(v,p=()):
    if isinstance(v,dict):
        return [x for k in sorted(v) for x in leaves(v[k],p+(str(k),))]
    if isinstance(v,list):
        return [x for i,value in enumerate(v) for x in leaves(value,p+(str(i),))]
    if isinstance(v,(float,int)) and not isinstance(v,bool):
        if not math.isfinite(v):raise ValueError('nonfinite feature')
        # User-normalized numeric value; no IDs, candidate text or metadata.
        return [(p, format(float(v),'.17g'))]
    return []

out={}
for label,path in (('p43',sys.argv[1]),('p44',sys.argv[2])):
    data=json.loads(Path(path).read_text()); values=[v for _,v in leaves(data)]
    encoded=json.dumps(values,ensure_ascii=True,separators=(',',':')).encode()
    out[label]={'sha256':hashlib.sha256(encoded).hexdigest(),'scalar_count':len(values)}
print('::notice title=P46-Values-Only-Hashes::'+json.dumps(out,separators=(',',':')))
