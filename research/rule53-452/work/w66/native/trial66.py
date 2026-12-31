"""No execution of application code. Check graph and trial ZIP and fail closed."""
from pathlib import Path
import sys,hashlib
HERE=Path(__file__).resolve().parent
assert sys.flags.no_site and sys.flags.isolated and __debug__ and sys.dont_write_bytecode
sys.path.insert(0,str(HERE))
from double66 import *
def reject(fn):
    try:fn()
    except (RuntimeError,ValueError,KeyError,AssertionError,FileNotFoundError,TypeError):return 1
    raise AssertionError('bad input accepted')
def main():
    sys.addaudithook(guard)
    environment();controls();builder()
    info=[('fullO','2c9d8bb5e4015beb67b030a297bdbb541201014b3d7468c2803dbda9343e6e5c','097a5f716f35cac8f001d44d4dbd06ed827080a1e4bbf8450c9485cbcca11bf3'),
          ('fullV','a4a932d90fa822077cbb200bed95e7d4f536c2d916f074ed22bffd288237f004','ab74945b8883b2daa9dd8bb92e9a5d5781debdafbe09d4ffe5ee128bc845ab8f')]
    result={};rejections=0
    for name,zh,rh in info:
        loc=W/'shipment/synthetic/s01'/name/'1/expanded'
        r,mem,files,blob,app=records(loc,zh,rh)
        need(reject(lambda:load_input(loc,zh,rh))==1,'no synthetic builds')
        graph=program_map(files,content(ENTRY,pinned(ENTRY)))
        assert graph['resources']['spanver/learn66.json']==r['model']
        rejections+=reject(lambda:unpacked(blob,dict(mem,unknown='0'*64)))
        rejections+=reject(lambda:unpacked(blob,{**mem,INDEX:'0'*64}))
        rejections+=reject(lambda:unpacked(blob,{n:v for n,v in mem.items()if n!=RULE}))
        rejections+=reject(lambda:records(loc,zh,'0'*64))
        rejections+=reject(lambda:records(loc,'0'*64,rh))
        rejections+=reject(lambda:records(loc,zh,'1'*64))
        rejections+=reject(lambda:program_map({n:v for n,v in files.items()if n!='spanver/relation66.py'},content(ENTRY,pinned(ENTRY))))
        rejections+=reject(lambda:program_map({n:v for n,v in files.items()if n!='spanver/learn66.json'},content(ENTRY,pinned(ENTRY))))
        result[name]=dict(graph=stamp(graph),sources=len(graph['sources']),required=len(graph['required']),assets=len(graph['resources']),zip=zh)
    ensure_no_app()
    print(result,rejections)
    assert rejections==16
    print('Checksums',emit(HERE/'technical.json',dict(utc=now(),controls=controls(),proof=result,runtime=sys.version.split()[0],
         script=H(local(Path(__file__))),negatives=rejections,rejectSynthetic=2,exe_created=False)))
if __name__=='__main__':main()
