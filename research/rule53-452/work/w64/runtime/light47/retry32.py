"""Initial L47 build under a separate processor mask. No timing."""
from pathlib import Path
import sys,traceback
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import build47b as g
from limit32 import task_limits
if __name__=='__main__':
    assert __debug__ and len(sys.argv)==1
    usage=task_limits()
    try:
        assert g.b.read(HERE/'limit32.py')==g.b.read(HERE.parent/'budget128.py').replace(b'128',b'32').replace(b'Processor 7',b'Processor 5')
        row,info=g.a.active('L47')
        print('L47 exact active',len(g.a.exact_json(row)),info['active'],g.a.GATE,usage(),flush=True)
        status=g.build('L47','retry')
        print('verified','L47',status['placement'],status['sha256'],status['receipt'],usage(),flush=True)
        g.b.write(HERE/'retry/L47/resource.json',g.b.receipt(dict(used=usage(),files={n:g.b.shafile(HERE/n)for n in ('build47b.py','retry32.py','limit32.py','mask32.md')})))
    except Exception:
        g.b.write(HERE/'retry-L47-failure.txt',traceback.format_exc().encode('utf8'))
        raise
