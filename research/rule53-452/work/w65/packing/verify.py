"""All portable contexts in memory only, no loading of any corpus."""
import json,hashlib,sys,zlib,os
from pathlib import Path
U=Path(__file__).resolve().parent.parent
D=U/'packing'
def H(b):return hashlib.sha256(b).hexdigest()
def sh(p):return H(p.read_bytes())
def read(p):return json.loads(p.read_bytes())
def serial(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def run():
    assert U==Path('F:/Smarty_Chumkov_work/work/w65') and Path(os.environ['TEMP']).drive=='F:'
    assert __debug__ and sys.flags.isolated and sys.dont_write_bytecode and sys.flags.no_site
    assert sh(D/'registration.json')=='cfee3a73322631604e7ba7620ce07b3a566878b67c9afceabab6d2aaf9901650'
    reg=read(D/'registration.json')
    assert sh(D/'plan.md')==reg['plan']
    for n,h in reg['inputs'].items():assert sh(U/n)==h
    sys.path.insert(0,str(U))
    from lossless import codec65 as codec
    assert codec.PROFILE==(2,3,2,2) and Path(codec.__file__).resolve()==U/'lossless/codec65.py'
    full=read(U/'package/portable/i7/copy-1/receipt.json')['recipe']['raw_context']
    receipt=read(U/'lossless/complete.json')
    assert receipt['raw']==full
    data=[]
    for fold in [s+str(j)for s in ('v7','gkf')for j in range(5)]+['full']:
        row={};reg0={}
        for stage in ('gfit','credit','ridge'):
            path=U/stage/'a1'/fold
            assert sh(path/'complete.json')==read(path.parent/'complete.json')['proof'][fold]
            record=read(path/'complete.json')
            reg0[stage]=record
            if stage=='gfit':
                assert sh(path/'active.json')==record['active'] and record['prior_equal']
                row=read(path/'active.json')
                assert serial(row)+b'\n'==(path/'active.json').read_bytes()
            else:
                assert record['fit']==reg0['gfit']['fit_rows'] and record['gp']==reg0['gfit']['active']
                assert record['prior_equal'] and record['fit_twice']
                assert sh(path/'weights.json')==record['weights']
                if stage=='ridge':
                    assert record['credit']==reg0['credit']['weights']
                field=stage+'65'
                assert field not in row
                row[field]=read(path/'weights.json')
                assert serial(row[field])+b'\n'==(path/'weights.json').read_bytes()
            raw=serial(row)
            previous=zlib.compress(raw,9)
            blob=codec.encode(raw)
            assert codec.encode(bytes(bytearray(raw)))==blob
            if fold=='full'and stage=='credit':assert H(raw)==full and H(blob)==receipt['packed']
            out=codec.decode(blob,H(blob),H(raw),len(raw))
            assert raw==out and json.loads(out)==row
            pack=zlib.compress(blob,9)
            assert zlib.decompress(pack)==blob and zlib.decompress(previous)==raw
            data.append(dict(fold=fold,model=stage,raw=H(raw),size=len(raw),packed=H(blob),bytes=len(blob),
                             origin=len(previous),zip=len(pack)-6,save=len(previous)-len(blob)))
    assert len(data)==33
    decision=all(r['save']>5000 for r in data if r['fold']=='full' and r['model']!='gfit')
    print(json.dumps(dict(sha=H(serial(data)),model='L65a' if decision else 'zlib',n=len(data),savings=[r['save']for r in data[-3:]],details=data),separators=(',',':')))
if __name__=='__main__':run()
