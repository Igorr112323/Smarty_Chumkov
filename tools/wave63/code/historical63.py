"""Only the archived, public 150-pair arrays, version 62. No model execution."""
from single63 import *
from continuity63 import source
from common62 import val_components
from review63 import REVIEW
def old(values):
    previous=Path(os.environ['BASE62'])/'evidence/validation.json'
    evidence=read(previous)
    assert evidence['coords_sha']==BACKUP==sha(REFERENCE)
    kept=('compact','rule53','D-P-25858')
    sequences=unpack(REFERENCE)
    assert len(sequences)==67
    out={}
    memo=[recount63.evidence(v) for v in values]
    for name in kept:
        pts=sequences[name]
        assert len(pts)==len(values)==150
        table=evaluate(values,list(map(mockup,pts)))
        stored=evidence['metrics'][name]
        counts=recount63.total([func(c) for func,c in zip(memo,pts,strict=True)])
        assert counts==total25(table)==total25(stored)
        recount63.verify_levels(table,counts)
        recount63.verify_levels(stored,counts)
        if name!='D-P-25858':
            match=read(RUN/'audit/baseline.json')['val'][name]
            assert total25(match)==counts
            assert match['type_correct']==stored['type_correct']
        out[name]=dict(coords=digest(pts),total=counts,type_correct=stored['type_correct'],type_matches=counts[8])
    return lock(REVIEW/'open150_previous.json',dict(utc=now(),source=sha(Path(__file__)),coordinates=BACKUP,
        published=sha(previous),baseline=sha(RUN/'audit/baseline.json'),replay=sha(RUN/'audit/replay62.json'),
        components=len(val_components(values)),metrics=out))
if __name__=='__main__':
    docset=source()[1]
    report=old(docset)
    print('independent open validation controls',report['components'],len(docset))
    for name,row in report['metrics'].items():print(name,row['total'],row['type_correct'],row['type_matches'])
