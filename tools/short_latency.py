"""Additional small-input workload with distinct sentences, no extra dependencies."""
import json
from pathlib import Path
from time import perf_counter
from spanver.module import verify

def text(shift):
    rows=[f'В городе номер {i} завод выпустил {i+shift} деталей в {1990+i} году. ' for i in range(25)]
    return ''.join(rows)[:1000]

def main():
    d=text(50)
    rows={}
    for name,a in [('equal',d),('changed_numbers',text(52))]:
        assert len(a)==len(d)==1000
        times=[]
        for _ in range(6):
            t=perf_counter()
            result=verify(a,d)
            times.append(round(perf_counter()-t,6))
        rows[name]=dict(cold_or_first=times[0],warm=times[1:],max_warm=max(times[1:]),spans=len(result['spans']))
    print(json.dumps(rows))
    Path('out/short.json').write_text(json.dumps(rows,indent=2)+'\n','utf8',newline='\n')

if __name__=='__main__':
    main()
