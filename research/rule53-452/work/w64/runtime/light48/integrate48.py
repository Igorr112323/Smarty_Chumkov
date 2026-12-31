"""Sole external interfaces for L48-A. All calculations remain under the caller's timer."""
import sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import limits48 as s
from limits48 import e,b,c,HOME
PLAN_A='ccf6c478f89bc84387a864833a5a8a9d81c7b79b6400465a09801476e69ef8dd'
CHANGES={'hot50/change50.py':'881cb9f4559044a1fef731d4ad26aed8eb608c4ae46bc11cb659a1cfe3a36d37',
         'hot50/check01/complete.json':'a63e41cffce83d87c6a9c40c3f76270d6fbbd6c04e7a6c5a782b1b3e336ee2f9',
         'hotplug49/change49.py':'e21b02a35aaa11c8aff4cd32673ab2f5dc64bfd96de4136e282e3ded7d22d5a4'}
def check():
    e.pin(HERE/'plan-a.md',PLAN_A)
    e.pin(HERE/'change48.py','234ecdb64b3c3d7a702c2ac5513773a82055240715173e0bbb2e0ed4bc0795d4')
    e.pin(HERE/'limits48.py','f622b3838819266891f4b87917e1d848797e91816430694960f169301afc0c26')
    e.pin(HERE/'export48.py','67ecf7c61f96ac627d2fb902c5c7fd35d4a7049f566148dd0904f9443b7f05fa')
    for path,digest in CHANGES.items():e.pin(HOME/path,digest)
def transform(product:bytes,plugin:bytes)->tuple[bytes,bytes]:
    """Input consists of both restored L47 source files, unminified, UTF-8 LF."""
    check()
    sys.path[:0]=[str(HOME/'hotplug49'),str(HOME/'hot50')]
    import change49,change50
    assert b.sha(plugin)=='9f5f74c11f5fd32ffbb40f31d12552d79e0f24f887249fc525adccc30480d38b'
    h,unchanged=change50.transform(product,plugin)
    assert unchanged==plugin and b.sha(h)=='12ee007fbf06cfcb1dceefc85c076d127081a1a2e102ffcac2428e0f89dc84fa'
    compact=e.pin(e.ROOT/'app'/s.BRIDGE,'18fa79055cb9145b18081a27c364111cfc6b477cea32659e2c81f11492d19de3')
    side=change49.transform(compact.decode('utf8')).encode('utf8')
    assert b.sha(side)=='e90edca7896db15a78717ba275b4fad62deb51fa7ee6ada202270d6908ca8833'
    return c.transform(h,side)
def linked(base):
    p=base[0]
    product,plugin=transform(p['product.py'],p['plugin64.py'])
    return {s.CODE:product,s.BRIDGE:plugin,**s.caches(product)}
if __name__=='__main__':
    usage=s.task_limits()
    assert __debug__
    try:
        base=s.baseline()
        data=linked(base)
        report=s.estimate(base,data)
        e.write('estimates/merged.json',b.receipt(report))
        print(report,usage())
    except Exception:
        import traceback
        e.write('estimates/merged-failure.txt',traceback.format_exc().encode('utf8'))
        raise
