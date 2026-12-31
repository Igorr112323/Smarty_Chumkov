"""Synthetic cost harness. XA makes every interval decision independently of event annotation."""
from . import xa64,sem64

def inspect_components(doc,answer,model):
    intervals,vectors=xa64.infer_features64(doc,answer,model)
    result,semantic_features=sem64.inspect_features64(doc,answer)
    return intervals,vectors,result,semantic_features

def infer_channels64(doc,answer,model):
    intervals,vectors,result,features=inspect_components(doc,answer,model)
    tag,start,high=result
    events=((start,high-1,'contradiction'),) if tag=='add' else ()
    return intervals,events,vectors

def infer64(doc,answer,model):
    return xa64.infer64(doc,answer,model)

def analyze64(doc,answer,model):
    return infer_channels64(doc,answer,model)[:2]
