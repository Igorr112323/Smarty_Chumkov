"""Build the postprocessor carrier twice without importing the application."""
from pathlib import Path
import sys
import zlib
ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
import extract65b as ex

def once(folder):
    original, rules = ex.original()
    data = ex.derived(original, rules)
    out = ex.archive(data)
    members = ex.check_zip(out, data)
    signature = ex.save(folder/ex.PACK, out)
    checksums = {n:ex.save(folder/'src'/n,v) for n,v in members.items()}
    ex.save(folder/'directory.json', ex.encode(checksums))
    assert len(checksums)==96 and len(original)==85
    assert checksums['spanver/web.py']==ex.sha(original['spanver/web.py'])
    info = dict(schema='rule53-carrier.1', input=ex.PROOF, plan=ex.PLAN, parent=ex.PARENT_PLAN,
                unchanged=84, restored_product=True, rules=9, original_members=85, count=len(members),
                python=sys.version.split()[0], zlib=zlib.ZLIB_RUNTIME_VERSION,
                bytes=len(out), zip=signature, cap=600000, margin=600000-len(out),
                manifest=checksums['SHA256SUMS.txt'], directory=ex.sha(ex.encode(checksums)),
                adapter=checksums['spanver/rule53.py'], product=checksums['spanver/product.py'],
                web=checksums['spanver/web.py'], code_nodes=sum(map(len, ex.LINES.values())),
                programs={p:ex.sha((ROOT/p).read_bytes()) for p in ['extract65b.py','build65b.py']},
                supplied_weights_only=True, approved_release=False, verify_executed=False, exe_built=False)
    ex.save(folder/'receipt.json', ex.encode(info))
    return info

def main(label):
    if not __debug__ or sys.version.split()[0]!=ex.ABI[0]:
        raise RuntimeError('Builder requires 3.10.11, unoptimized')
    out = ex.tag(label)
    out.mkdir()
    try:
        ex.save(out/'start.json', ex.encode(dict(plan=ex.PLAN, proof=ex.PROOF, copies=2)))
        a,b = out/'copy-1',out/'copy-2'
        left = once(a)
        right = once(b)
        assert left==right
        for n in (ex.PACK,'receipt.json','directory.json'):
            assert (a/n).read_bytes()==(b/n).read_bytes()
        info=dict(left, identical=True, copies=2, receipt=ex.sha((a/'receipt.json').read_bytes()))
        tag=ex.save(out/'summary.json',ex.encode(info))
        print('Built two equal packages', left['zip'], left['bytes'], 'summary', tag)
    except Exception as err:
        ex.save(out/'failure.json',ex.encode(dict(error=type(err).__name__,line=sys.exc_info()[2].tb_lineno)))
        raise

if __name__ == '__main__':
    main(*sys.argv[1:])
