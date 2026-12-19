"""Recreate the reviewed training set from pinned CSV, the index and the guide."""
from pathlib import Path
import hashlib,json
from tools.mass_annotate import compose,stable,valid
from tools.mass_source import BASE,digest
from tools.mass_qc import second

def main():
    source=[json.loads(s) for s in (BASE/'mass-source.jsonl').read_text('utf8').splitlines()]
    approved=Path('tools/mass_training.json').read_bytes()
    expected=json.loads(approved)
    selected=json.loads(Path('tools/mass_sources.json').read_text('utf8'))['selected']
    docs=set()
    result=[]
    for k,kind,ids,donor in selected:
        assert k not in docs
        docs.add(k)
        d,qa=source[k]
        if donor is not None:
            assert donor not in docs and kind=='valid_refusal'
            docs.add(donor)
            qa=source[donor][1]
        qa=[f for f in qa if f[0] in ids]
        assert len(qa)==len(ids)
        r=compose(d,qa,kind)
        if donor is not None:
            r['question_source_sha256']=digest(source[donor][0])
        assert second(r['document_text'],r['query_text'],r['model_output'],qa)==r['spans']
        if stable('spacing'+d)%4:
            r['model_output']=r['model_output'].replace('\n',' ')
            for z in r['spans']:
                z['text']=z['text'].replace('\n',' ')
        assert valid(r)
        result.append(r)
    blob=''.join(json.dumps(r,ensure_ascii=False,separators=(',',':'))+'\n' for r in result).encode()
    assert len(result)==expected['pairs'] and hashlib.sha256(blob).hexdigest()==expected['sha256']
    target=BASE/'mass-train.jsonl'
    if target.exists():
        assert target.read_bytes()==blob
    else:
        target.write_bytes(blob)
    (BASE/'mass-approved.json').write_bytes(approved)
    print('verified',len(result),'pairs',len(docs),'sources',expected['sha256'])
if __name__=='__main__':
    main()
