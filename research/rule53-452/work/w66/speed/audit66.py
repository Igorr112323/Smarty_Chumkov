"""Read-only cross-check of generated modules, observations and static tables."""
import sys,re,json,ast,hashlib,importlib
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
sys.path.insert(0,str(HERE/'candidate'))
from tables66 import origin, UNITS, occurrences, sha
from stage66b import apply

def load(n):return json.loads((HERE/n).read_bytes())
def main():
    for row in load('registration.json'):assert sha((HERE/row['Name']).read_bytes())==row['Hash'].lower()
    files=origin()
    changes=load('build.json')['changed']
    for k,v in files.items():
        assert sha((HERE/'candidate'/k).read_bytes())==changes.get(k,[None,sha(v)])[1]
    compared=0
    for name in UNITS:
        src=files['spanver/'+name+'.py'].decode()
        patterns=occurrences(src)
        mod=importlib.import_module('spanver.'+name)
        for exp,(_,op,p,f,args) in zip(mod._rx66,patterns,strict=True):
            assert exp==re.compile(p,f)
            compared+=1
    from spanver import entry63 as e
    original=ast.literal_eval(files['spanver/entry63.py'].decode().splitlines()[3].split('=',1)[-1])
    assert e.CONSTANTS==original
    for i,(f,(p,*_)) in enumerate(original):
        assert e._bind(i,p,f)==re.compile(p,f)
        compared+=1
    assert compared==90
    from spanver import evidence34 as ev
    a,d='Доклад опубликован вчера.', 'В понедельник вышел отчёт.'
    import contextvars
    with ev.alignment_scope(a,d):
        try:
            with ev._post66(a,d):
                active=ev._math66.get()
                active['test']=(a,d)
                with ev._post66(a,d):
                    assert ev._math66.get() is not active
                assert ev._math66.get() is active
                ctx=contextvars.copy_context()
                raise RuntimeError
        except RuntimeError: pass
    assert not active and not ctx.run(ev._math66.get) and ev._math66.get() is None
    assert ctx.run(ev._active65.get).answer is None and ev._active65.get() is None
    print(sys.version.split()[0],e._abi66(),compared,'patterns and context OK')
    if sys.version_info[:2]!=(3,12):return
    assert all((HERE/'candidate'/k).read_bytes()==v for k,v in apply(files).items() if k!='SHA256SUMS.txt')
    assert apply(dict(reversed(list(files.items()))))==apply(files)
    for key in changes:
        if key=='SHA256SUMS.txt':continue
        try:apply({**files,key:files[key]+b' '})
        except ValueError:pass
        else:raise AssertionError(key)
    rows=[]
    for tag in ('310','312'):
        left,right=(load(f'develop-{tag}-{r}-checks-0.json')['checks']for r in ('origin','candidate'))
        assert left==right==left[::-1] and len(left)==184
        for i in range(4):
            both=[]
            for r in ('origin','candidate'):
                def check(prefix,mode):
                    t=load(f'{prefix}-{tag}-{r}-{mode}-{i}.json')
                    assert t['sha']==left[i][1] and t['preloaded']==['spanver','spanver.locate','spanver.module','spanver.types']
                    assert len(t['warm'])==3
                    return t
                trial=check('compare','plain')
                if tag=='312':
                    for mode in ('import','profile'):check('baseline' if r=='origin' else 'trial',mode)
                both.append(trial)
            rows.append([tag,i,*[round(t['cold_ms'],3) for t in both],*[round(t['median'],3) for t in both]])
    print('Case ordering and parity passed')
    for row in rows:print(*row)
if __name__=='__main__':main()