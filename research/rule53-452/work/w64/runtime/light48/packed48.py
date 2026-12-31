"""Estimate full compression without writing distribution archives, changing entry63 or running product code."""
import sys,json
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from integrate48 import linked,s,b,e
import v26
CHECK='373fca8400aae45efa08b47bc9647f6e2dde422a79d81e5b80c5d046bf9ba69f'
def physical():
    root=HERE/'v26-results/first'
    control=json.loads(e.pin(root/'complete.json',CHECK))['control']
    return {v26.FILE:e.pin(root/v26.FILE,control['output']),v26.DECODER:e.pin(root/v26.DECODER,control['decoder'])}
def trial():
    base=s.baseline()
    _,original,streams,meta=base
    hot=linked(base)
    cold=physical()
    numbers=[n for n,v in sorted({**hot,**cold}.items())if len(v)>=1500 and n!=v26.FILE]
    wanted={**hot,**cold}
    source=[wanted[n]for n in numbers]
    result=s.encode(source)
    ranked={n:min(len(wanted[n]),s.zlen(wanted[n]),len(stream))for n,stream in zip(numbers,result,strict=True)}
    ranked[v26.FILE]=len(wanted[v26.FILE])
    assert ranked.keys()==wanted.keys()
    origin={n:streams[n][0]for n in ranked}
    delta={n:ranked[n]-origin[n]for n in ranked}
    entry=streams['spanver/entry63.py'][0]
    report={'estimate':'Size change over L47. Budget excludes small manifest and metadata variation. Entry untouched.',
         'previous':origin,'new':ranked,'difference':delta,'length_with_full_entry':596495+sum(delta.values()),
         'entry_budget':600000-596495-sum(delta.values())+entry,'reserve':4096,'physical_sha':CHECK}
    return report
if __name__=='__main__':
    usage=s.task_limits()
    try:
        r=trial()
        r['load']=usage()
        e.write('estimates/packed.json',b.receipt(r))
        print(r)
    except Exception:
        import traceback
        e.write('estimates/packed-failure.txt',traceback.format_exc().encode('utf8'))
        raise
