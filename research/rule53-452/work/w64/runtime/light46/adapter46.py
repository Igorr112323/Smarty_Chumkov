"""L46. Relabel only the exact XGO-5 control branch. No change of the algorithm."""
from pathlib import Path
import sys,ast,zlib
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from project46 import *
DEPS={'project46.py':'9a85b74272a05056637c8f244a816b83027ba5b61ebcf9106e558ef36c48c01c'}
def changes(previous,current):
    for k,v in (('NAME','name'),('MODEL_SHA','model_packed'),('NUMERIC_SHA','model_json')):
        yield k+' = '+repr(previous[v])+'\n',k+' = '+repr(current[v])+'\n'
    prefix="if tuple(model['recipe']) != "
    yield prefix+repr(tuple(parent.RECIPE['L38']))+':',prefix+repr(tuple(RECIPE['L46']))+':'
    yield 'Expected XGJ-799 recipe','Expected XGO-5 recipe'
def substitute(source,pairs):
    text=source.decode('utf-8')
    original=text
    for a,z in pairs:text=one(text,a,z)
    reverse=text
    for a,z in reversed(pairs):reverse=one(reverse,z,a)
    assert reverse==original and reverse.encode('utf8')==source
    return text.encode('utf-8')
def sources(program,plugin,previous,current,option):
    assert option=='product'
    assert previous['name']=='TECH-XGJ-799' and current['name']=='TECH-XGO-5'
    assert previous['product']==b.sha(program) and previous['plugin']['spanver/plugin64.py']==b.sha(plugin)
    result={'spanver/product.py':substitute(program,list(changes(previous,current))),
            'spanver/plugin64.py':substitute(plugin,[('Public XGJ-799 interface.','Public XGO-5 interface.')])}
    for path,data in result.items():compile(data,path,'exec',dont_inherit=True,optimize=0)
    assert b'def _adjust_factory64()' in result['spanver/product.py']
    return result
def restore(old,new):
    previous=json.loads(zlib.decompress(old))
    current=json.loads(zlib.decompress(new))
    assert current['model']['recipe']==RECIPE['L46']
    original=dict(current,name=previous['name'],model=dict(current['model'],recipe=parent.RECIPE['L38']))
    assert exact_json(original)==exact_json(previous)==zlib.decompress(old)
    assert exact_json(current)==zlib.decompress(new)
