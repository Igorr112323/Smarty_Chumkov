"""Export exact L47 source with whitespace restored. No model runs."""
import sys,hashlib,json,zipfile
from pathlib import Path
HERE=Path(__file__).resolve().parent
HOME=HERE.parent
PREVIOUS=HOME/'light47'
ROOT=PREVIOUS/'retry/L47/plugin/XGP-196/L47/standard'
SRC='spanver/product.py','spanver/plugin64.py'
ZIP='da6ca4edafdcfb65a63e3aa4e7e582a2000851978a3dd2565b2eb0bceff8fd1e'
META='30909309d3675746b25f067ce65a4d36d590de9677602270c83bb545b3e5db61'
FROZEN='d5d1cb9ad82a9c2e0327d64986d7462aeb4d57dd7a048cd7e7098d3475648356'
def sha(raw):return hashlib.sha256(raw).hexdigest()
def pin(path,required):
    raw=path.read_bytes()
    if sha(raw)!=required:raise ValueError(path)
    return raw
def original():
    pin(HERE/'plan.md',FROZEN)
    pin(HOME/'release45/control-b/summary.json','62eb2b1fbb6de1b8f456a7dd2ae3d90edebf3d1d5cb36db1bd889594e358c698')
    pin(PREVIOUS/'spaces47.py','6d55c48e6a2b33c4247a54944bbad5901856a511ed0a951790d1a90deac60168')
    sys.path[:0]=[str(PREVIOUS),str(HOME)]
    import spaces47
    meta=json.loads(pin(ROOT/'receipt.json',META))
    src=ROOT/'spanver-0.4.1.zip'
    pin(src,ZIP)
    rows={}
    with zipfile.ZipFile(src)as archive:
        for name in SRC:
            raw=archive.read(name)
            assert raw==(ROOT/'app'/name).read_bytes()
            unwrapped=spaces47.recover(raw,meta['l47']['lexical'][name])
            assert unwrapped.endswith(b'\n') and b'\r'not in unwrapped and not unwrapped.startswith(b'\xef\xbb\xbf')
            assert unwrapped.decode('utf8').encode('utf8')==unwrapped
            rows[Path(name).name]=unwrapped
    return rows
def write(file,data):
    path=HERE/file
    assert HERE in path.resolve().parents and path==path.resolve()
    path.parent.mkdir(exist_ok=True,parents=True)
    with path.open('xb')as stream:stream.write(data)
    assert path.read_bytes()==data
if __name__=='__main__':
    sys.path.insert(0,str(HOME))
    from budget128 import task_limits
    stats=task_limits()
    assert __debug__
    items=original()
    report={}
    for key,data in items.items():
        write('reference/'+key,data)
        report[key]=dict(length=len(data),sha=sha(data))
    out=json.dumps(report,sort_keys=True,indent=2)+'\n'
    write('reference/sha.json',out.encode())
    print(out,stats())
