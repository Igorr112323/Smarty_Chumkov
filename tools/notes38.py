"""Free-form supplementary Russian documents written for development.

Distinct from the 100 and 72 diagnostic records. No use of their content or
scores for model selection. The split here uses only a document signature
and keeps all paraphrases in one group. The 3 collections are independent.
"""
from __future__ import annotations
from collections import defaultdict,Counter
from tools.corpus38 import protections,signature,digest,write_obj,D,get,pack
from tools.data_quality import document_keys
from tools.synth38 import edit_result
from tools.rusample38 import PRIOR
from spanver.fact38 import checksum,segments

def build():
    from tools import letters38,journal38,briefs38
    blocked=protections()
    for key in (*PRIOR,'russian','russianval'):
        for r in get(key):
            blocked.update(document_keys(r)|{signature(r['document_text']),signature(r['model_output'])})
    used=set()
    notes={'notes':[],'notesval':[]}
    authors={}
    for src in (letters38,journal38,briefs38):
        collection=src.__name__.split('.')[-1]
        candidate=list(src.rows())
        assert len(candidate)==54
        groups=defaultdict(list)
        for r in candidate:groups[signature(r['document_text'])].append(r)
        assert len(groups)==18
        authors[collection]=dict(sha256=checksum(src.__file__),groups=len(groups),n=len(candidate))
        for j,doc in enumerate(sorted(groups,key=lambda sig:digest('chapters38/'+sig))):
            bucket='notes'if j<12 else'notesval'
            subset=groups[doc]
            assert sorted([len(r['spans'])for r in subset])==[0,1,2]
            assert doc not in used
            used.add(doc)
            for r in subset:
                a,d=r['model_output'],r['document_text']
                assert len(list(segments(a)))>=2 and len(d)>450
                assert not (document_keys(r)|{doc,signature(a)})&blocked
                assert signature(a)not in used
                used.add(signature(a))
                coords=[]
                for s in r['spans']:
                    l,h=s['start'],s['end']
                    assert 0<=l<=h<len(a)and a[l:h+1].strip()
                    coords.append((l,h,'unsupported_addition'))
                # One C1 unit may contain more than one original annotation.
                # Keep exactly the same set handling as the public converter.
                row=edit_result(dict(domain=collection,document_text=d),a,coords,'written-Russian-C1')
                if row is None:raise ValueError('overlapping converted intervals '+collection+' '+str(j))
                notes[bucket].append(row)
    result={}
    for k,rows in notes.items():
        rows.sort(key=lambda r:digest('case38/'+r['model_output']))
        info=pack(k,rows)
        print(k,info['n'],info['positives'],info['spans'],flush=True)
        result[k]=info
    assert len(notes['notes'])==108 and len(notes['notesval'])==54
    write_obj(D/'writing.json',dict(method='54 original fictional documents, 3 extended independent rewrites per document. Written and annotated by model agents. Not independently validated by humans. C1 harmonization. No external texts.',
        split='Within each collection sort normalized document signatures by SHA-256(chapters38/ + signature). First 12 documents for training, remaining 6 for supplementary validation.',
        train='notes',validation='notesval',by_author=authors,script=checksum(__file__),outputs=result))
if __name__=='__main__':build()
