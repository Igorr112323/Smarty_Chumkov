"""Numbers and a consistency check on shared token channels. Engineering only."""
from . import digits64 as _d
from .product import token_rows64,iter_tokens

def infer64(doc,answer,model):
    rows=token_rows64(answer,doc)
    assert rows==tuple((r['start'],r['end'],r['features'],r['risk']) for r in iter_tokens(answer,doc))
    return _d.numeric_intervals(doc,answer,model['minimum'])

def analyze64(doc,answer,model):
    raw=infer64(doc,answer,model)
    return raw,tuple((a,b,'number') for a,b in raw)
