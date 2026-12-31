"""Self-test with generated inputs. No file with real questions is read."""
from qpaths64 import *
import qsemantic64 as sem
import bench63
X=Path('runtime/xm-artifacts/XM-3127/U3/standard/spanver-0.4.1.zip')
SHA='31f63f541860dd9c2eeb55b4614ef32354fb2ff70260efa84094286ae0a28916'
def test(tag):
    assert re.fullmatch('[a-z0-9]+',tag)
    target=D/'dry'/tag
    folder=target/'package'
    tid=begin_once(target/'start.json',dict(code=sha(Path(__file__)),helper=sha(D/'qpaths64.py'),
       pins=sem.pin(),zip=SHA,method='synthetic only',distance=len(sem.invented())))
    cfg,meta=unpack64(W/X,SHA,folder)
    assert cfg['model']==read(W/'xm/models/XM-3127.json')
    print('package',meta['name'],meta['entries'],meta['bytes'],now(),flush=True)
    report=sem.measure(sem.invented(),folder,meta['name'],target/'fake',4,2,'synthetic-only')
    print('self-test',report['summary'],flush=True)
    tests={}
    for arm,ver in [('compact310','3.10.11'),('compact312','3.12.14')]:
        proof=dict(arm=arm,method=meta['name'],python=ver,zip=SHA,session=tid)
        cases=list(bench63.cases(arm))
        assert len(cases)==11 and sum(r['section9'] for r in cases)==6
        row=cases[0]
        assert row['answer_chars']==1000 and row['document_chars']==1000
        run=bench63.trial(target/'preview',proof,row,folder,None,True)
        assert run['complete'] and run['stats']['tokens']>0
        tests[arm]=dict(cases=cases,parsed=True,synthetic=True)
        print(arm,'preview verified',len(cases),run['process']['status'],flush=True)
    assert verify_directory(W/X,folder,SHA)==meta['entries']
    lock(target/'finish.json',dict(start=tid,meta=meta,synthetic=report,preview=tests,utc=now()))
if __name__=='__main__':test(sys.argv[1])
