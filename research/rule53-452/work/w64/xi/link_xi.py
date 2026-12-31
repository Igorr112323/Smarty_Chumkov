"""Include the original AA and AE functions, changing imports to their packaged equivalents."""
from pathlib import Path
import sys,os,hashlib
ROOTI=Path(__file__).resolve().parent
W=ROOTI.parent
PORT=ROOTI/'xiportable'
sys.path[:0]=[str(ROOTI),str(W)]
from flow64 import save_bytes,sha,read,now,lock
SRC=Path(os.environ['WORK63'])/'code'
def assemble():
    expected=read(W/'xs/start.json')['transport']
    for name in ['__init__.py','entry63.py','module.py','types.py','locate.py','sem64.py']:
        src=W/'xs/transport/spanver'/name
        assert sha(src)==expected[name]
        save_bytes(PORT/name,src.read_bytes())
    save_bytes(PORT/'xi64.py',(ROOTI/'xi64.py').read_bytes())
    proof={}
    for name in ['dual','proof','cost']:
        p=SRC/(name+'63.py')
        st=p.read_text(encoding='utf8')
        modified=[]
        for line in st.splitlines():
            if line.startswith('import ') and '63 as ' in line:
                dep,symbol=line[7:].split('63 as ')
                if dep in ('proof','dual'):line='from . import '+dep+'64 as '+symbol
                else:line='from .entry63 import _lib_'+dep+' as '+symbol
            modified.append(line)
        data=('\n'.join(modified)+'\n').encode()
        assert '63 as ' not in data.decode()
        dest=PORT/(name+'64.py')
        h=save_bytes(dest,data)
        proof[p.name]=dict(source=sha(p),adapted=h)
    return lock(ROOTI/'link.json',dict(utc=now(),adapted=proof,scripts={p.name:sha(p) for p in sorted(PORT.glob('*.py'))},
            generator=sha(Path(__file__))))
if __name__=='__main__':
    print(assemble())
    from xiportable import xi64 as rt
    print('XI import successful')
