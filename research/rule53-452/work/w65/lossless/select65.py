"""Apply the registered lexicographic criterion on both Python versions, without comparing any predictions."""
import os
import sys
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from study65 import H,read,write,json,REGISTRATION,RAW,context


def select():
    plans = ['costs-10.json','costs-12.json']
    reports=[json.loads(read(k)) for k in plans]
    assert [r['versions'][0] for r in reports]==['3.10.11','3.12.14']
    assert all(r['registration']==REGISTRATION and r['raw']==RAW and r['controller']==H(read('controller.json'))
               for r in reports)
    ok=[]
    seen=set()
    dropped=0
    for left,right in zip(*(r['trials'] for r in reports),strict=True):
        key=tuple(left['profile'])
        assert left['profile']==right['profile'] and key not in seen
        seen.add(key)
        if (left['blob'],left['synthetic'])!=(right['blob'],right['synthetic']):
            dropped+=1
            continue
        assert left['length']==right['length']
        order=max(left['cost'],right['cost']),left['length'],key
        ok.append((order,left,right))
    assert len(seen)==168 and ok
    order,x,y=min(ok,key=lambda t:t[0])
    return dict(controller=H(read('controller.json')),costs={k:H(read(k)) for k in plans},
                total=len(seen),excluded=dropped,accepted=len(ok),criterion=order,
                python310=x,python312=y,profile=order[2],spec=[r['spec'] for r in reports])


if __name__=='__main__':
    context()
    result=select()
    write('choice.json',result)
    print(json.dumps(result,separators=(',',':'),sort_keys=True))
