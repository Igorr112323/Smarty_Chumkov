"""Independent UTF-8 and integer interval checks. No model, label updates or network."""
from collections import Counter
from pathlib import Path
import hashlib,gzip,json
OUT=Path('out')
def describe(rows):
    spans=[s for r in rows for s in r['spans']]
    sizes=sorted(s['end']-s['start']+1 for s in spans)
    assert len({r['pair_id'] for r in rows})==len(rows)
    for r in rows:
        a=r['model_output']
        assert r['clean']==(len(r['spans'])==0)
        prev=-1
        for s in r['spans']:
            l,h=s['start'],s['end']
            assert prev<l<=h<len(a) and a[l:h+1]==s['text']
            prev=h
    q=[sizes[int(p*len(sizes))] for p in (.25,.5,.75)]
    return dict(pairs=len(rows),clean=sum(r['clean'] for r in rows),
                answers=len({r['model_output'] for r in rows}),documents=len({r['document_text'] for r in rows}),
                spans=len(spans),types=Counter(s.get('type_src') for s in spans),quartiles=q,
                short=sum(x<=15 for x in sizes),long=sum(x>=100 for x in sizes),
                invalid=0)
def main():
    result={}
    total=[]
    combined=hashlib.sha256()
    for tag in ('rag','tydi','rbr','anah','ruf','own','long'):
        payload=gzip.decompress((OUT/f'prec-{tag}.jsonl.gz').read_bytes())
        sha=hashlib.sha256(payload).hexdigest()
        ref=json.loads((OUT/f'prec-{tag}-stats.json').read_text('utf8'))
        assert sha==ref['sha256']
        rows=list(map(json.loads,payload.splitlines()))
        r=describe(rows)
        assert r['pairs']==r['answers']==ref['accepted'] and r['spans']==ref['spans']
        result[tag]=dict(r,sha256=sha)
        if tag in ('own','long'):
            total.extend(rows);combined.update(payload)
    result['new']=dict(describe(total),distinct_original_documents=len({r['source_document_sha256'] for r in total}),
                       sha256=combined.hexdigest())
    assert result['new']['pairs']==result['new']['answers']
    print(result['new'])
    (OUT/'20-qc.json').write_text(json.dumps(result,indent=1)+'\n','utf8')
if __name__=='__main__':
    main()
