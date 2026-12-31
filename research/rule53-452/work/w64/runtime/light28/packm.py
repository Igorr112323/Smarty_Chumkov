"""Identical L28A encoder and verification rules for M6, with no release step."""
import sys,json
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from pack import l,b,HOME,twice,emit,exe
from reach import graph
SOURCE=HOME/'m6-artifacts/XM-3127/M6/standard'
AREA=HERE/'m/XM-3127/M6/standard'
SHA='88b888f89abbb9be868f3634afdfe280c2ae7bc8fdb675dc19b5d04feac5ba15'
def main():
    usage=l.task_limits()
    b.check()
    assert b.shafile(HERE/'encode.cjs')=='018b70fccaa878d7dd19bec3560a062519ef92b0dd6da511c604e6711985a1f6'
    assert b.shafile(HERE/'pack.py')=='b083b33a0c563d6b452fd2eead62e2b6fa11cdb08a0c66224e261cf10b404abf'
    raw=b.read(SOURCE/b.PACKED)
    assert b.sha(raw)==SHA and len(raw)==594866
    meta=exe.validate(SOURCE,SHA)
    assert meta['name']=='TECH-XM-3127' and meta['demo']
    files,old=l.original(raw)
    g=graph(files,old)
    assert g['unit']==json.loads(b.read(HERE/'graph.json'))['unit']
    b.write(HERE/'m/graph.json',b.receipt(g))
    out,final=twice(raw,meta)
    members=emit(AREA,out,final)
    smaller=sum(row['packed']<old[k][0] for k,row in members.items())
    assert all(b.read(SOURCE/'app'/k)==b.read(AREA/'app'/k)==v for k,v in files.items())
    log=dict(original=SHA,sha256=final['zip'],previous=len(raw),bytes=len(out),
             gain=len(raw)-len(out),headroom=b.CAP-len(out),member_count=len(files),smaller=smaller,
             identical_members=True,identical_rebuild=True,exe_preflight=True,exe_built=False,
             manifest=final['manifest'],receipt=b.shafile(AREA/'receipt.json'),job=usage(),
             scope=b.shafile(HERE/'plan-m.md'),program=b.shafile(Path(__file__)))
    b.write(HERE/'m/build.json',b.receipt(log))
    print(log)
if __name__=='__main__':main()
