"""Make P0/P1 and synthetic size cases. Does not run a detector."""
from pathlib import Path
import random,sys,os
HOME=Path(__file__).resolve().parent
sys.path.insert(0,str(HOME))
from pack64 import *
import exe64
AREA=HOME/'link-artifacts'
def extra_sources():
    # Independent coefficients in named functions exercise realistic bytecode storage.
    rng=random.Random(640)
    lines=['def proposal(x):','    return x','']
    for k in range(300):
        lines+=['def score_%03d(x):'%k,
              '    q=x[%d] * (%.16g) + (%.16g)'%(k%15,rng.uniform(-2,2),rng.uniform(-1,1)),
              '    return q if q<0.0 else q * (%.16g)'%rng.random(),'']
    return '\n'.join(lines).encode()
def negative():
    cases=[
       {'spanver/plugin64.py':b'from .bad64 import f\n'},
       {'spanver/plugin64.py':b'from .helper64 import f\n','spanver/helper64.py':b'from .plugin64 import g\n'},
       {'spanver/plugin64.py':b'from .product import _resources\n'},
       {'spanver/plugin64.py':b'from .product import *\n'},
       {'spanver/plugin64.py':b'def f():\n    global z\n    z=1\n'},
       {'spanver/plugin64.py':b'def f():return __file__\n'},
       {'spanver/plugin64.py':b'def f():return _rt64_factory_0\n'},
       {'spanver/plugin64.py':b'from . import h1\n','spanver/h1.py':b'from __future__ import annotations\nx=2\n'}]
    for idx,x in enumerate(cases):
        try:link64.records(x)
        except link64.Unsupported:continue
        raise AssertionError(idx)
    return len(cases)
def main():
    cap=task_limits()
    check_plan()
    assert not AREA.exists()
    plugin={'plugin64.py':read(HOME/'linkmock/plugin64.py'),'digits64.py':read(HOME/'demo/digits64.py')}
    model=json.loads(read(HOME/'demo/model.json'))
    theta=json.loads(read(HOME/'demo/theta.json'))
    write(AREA/'registration.json',receipt(dict(plan=link64.PLAN,program=shafile(Path(__file__).resolve()),
          linked=shafile(HOME/'link64.py'),pack=shafile(HOME/'pack64.py'),negative=negative(),memory=cap())))
    for mode in ('P0','P1'):
        data,meta=make_zip(plugin,model,theta,'MOCK-64',demo=True,mode=mode)
        location=AREA/mode/'standard'
        app=emit(location,data,meta)
        assert exe64.validate(location,meta['zip'])['demo']
        no_byte=AREA/mode/'portable'/'app'
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            for member in z.namelist():
                if member.endswith('.pyc') or member=='SHA256SUMS.txt':continue
                write(no_byte/member,z.read(member))
        assert not list(no_byte.rglob('*.pyc'))
        print(mode,meta['zip'],meta['zip_bytes'],meta['link'],flush=True)
    expanded=dict(plugin)
    expanded['stress64.py']=extra_sources()
    expanded['plugin64.py']=b'from .stress64 import proposal\n'+expanded['plugin64.py']
    rng=random.Random(64)
    values=[rng.uniform(-1,1) for _ in range(10800)]
    cases=[]
    for n in (5400,10800):
        large=dict(model,weights=values[:n])
        for mode in ('P0','P1'):
            packet,meta=make_zip(expanded,large,theta,'LAYOUT-MOCK-64',demo=True,mode=mode)
            item=dict(mode=mode,weights=n,bytes_source=sum(map(len,expanded.values())),bytes_weights=meta['model_bytes'],
             zip_bytes=len(packet),spare=CAP-len(packet),eligible=meta['zip_pass'],attempts=meta['attempts'])
            cases.append(item)
            write(AREA/('size-%d-%s.json'%(n,mode)),receipt(meta))
            print(item,flush=True)
    write(AREA/'capacity.json',receipt(dict(variants=cases,memory=cap(),executed=False)))
if __name__=='__main__':main()
