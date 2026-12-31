"""Pinned offline components for the engineering plan. Read no samples."""
from pathlib import Path
import sys,json,random
HOME=Path(__file__).resolve().parent
sys.path.insert(0,str(HOME))
from bundle64 import read,sha,shafile,wrapper,check
from codec64 import PLAN
XC_PLAN='c080443d43b354a2aa600d7d8e3d4d9e5ac53b81bcc5b060aee026dee59e3a1e'
PINS={
 'xb/xb64.py':'c0ce21f9744b03cb60722bc9fe67c3efb47d62872a637104d35a128c9b26c726',
 'xb/models/v70.json':'4b59e6952bc77611fddb6f2ef9b986b568536c5513af46001418d14c1729cbea',
 'xb/menu.json':'f89fc84aa6e73838ddbb1bb023f776f60d44256e62b1d1a8d12ae5975463e807',
 'xc/xc64.py':'654bf07c68b39c28d585641ace73f603d06457b144117e8423567950d505f5fa',
 'xc/models/v70.json':'72b92e10da1c725e6be4be8bf006c4ec9584c1cdb3ba6a68d79aba3cbc6e1d0c',
 'xs/xs64.py':'2e1fd60d77c3b996a291eec29b100a718fe02e96f8e35802e44926faced8c633',
 'runtime/technical-plugin/sem64.py':'561e6d5dffc3c0f56bbad70c8adca43ae469f6a8f2c0e99e4089d809afb2a24b',
 'runtime/technical-plugin/XA-1554.json':'e83c7fba4e8a9a9f9e1732cf8752330128b875f0545e5505f3dd32642535c0a8',
}
def require():
    check()
    assert shafile(HOME/'plan-universal.md')==PLAN
    assert shafile(HOME/'plan-xc.md')==XC_PLAN
def raw_file(n):
    data=read(HOME.parent/n)
    assert sha(data)==PINS[n],n
    return data
def xb():
    require()
    original=json.loads(raw_file('xb/models/v70.json'))
    menu=json.loads(raw_file('xb/menu.json'))['menu']
    assert set(original)=={'g','l','theta'}
    result={}
    for name in ('R','G','E','REG'):
        recipe=[name,0,0.,.4,0]
        assert menu.count(recipe)==1
        subset=dict(original,recipe=menu[menu.index(recipe)])
        for k in ('g','l'):
            subset[k]={a:v for a,v in original[k].items() if a in name}
            assert set(subset[k])==set(name)
        result['XB-'+name]=subset
    return result
def xc():
    require()
    base=json.loads(raw_file('xc/models/v70.json'))
    assert set(base)=={'theta','heads','schema'} and type(base['schema']) is str,'Unexpected XC schema'
    return dict(base,heads={'1':base['heads']['1']},recipe=[1,1,2,0,1,.08])
def xs():
    require()
    return dict(theta=[.1,.2,-.25,.3,-.1,.3,.2,.7,-.4,.4],recipe=[1,0,0.,0.,None,-1])
def codecs():
    extra=xb()
    extra['XA']=json.loads(raw_file('runtime/technical-plugin/XA-1554.json'))
    for n in (5400,10800):
        r=random.Random(64)
        extra['VECTOR-'+str(n)]=dict(theta=xs()['theta'],coefficients=[r.uniform(-1.,1.) for i in range(n)])
    return {k:wrapper.configuration64(model,model['theta'],'TECH-'+k) for k,model in extra.items()}
def inputs():
    b=xb()
    b.update(XS=xs(),XC=xc())
    return b
def plugin(family):
    if family.startswith('XB-'):
        return {'xb64.py':raw_file('xb/xb64.py'),
                'plugin64.py':'from . import xb64\nfrom .xb64 import infer64\n'}
    if family=='XS':
        return {'xs64.py':raw_file('xs/xs64.py'),
                'sem64.py':raw_file('runtime/technical-plugin/sem64.py'),
                'plugin64.py':'from . import xs64\nfrom . import sem64\nfrom .xs64 import infer64\n'}
    if family=='XC':
        return {'xc64.py':raw_file('xc/xc64.py'),
                'plugin64.py':'''from . import xc64
from .xc64 import infer64,infer_features64
def infer_channels64(doc,answer,model):
    spans,values=infer_features64(doc,answer,model)
    return spans,(),values
'''}
    raise ValueError(family)
if __name__=='__main__':
    from budget64 import task_limits
    usage=task_limits()
    print('Approved inputs',[(family,len(plugin(family)),len(model['theta'])) for family,model in inputs().items()])
    print('Codec structures',len(codecs()),usage())
