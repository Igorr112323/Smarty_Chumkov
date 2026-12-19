"""Compute features from document and answer only, before any gold labels are consulted."""
import json,gzip
from pathlib import Path
from tools.pivot_prepare import rows,store,OUT
from spanver.pivot_features import extract,language
def main():
    seen=set()
    for tag in ('muserc','danetqa'):
        with gzip.open(OUT/f'prec-{tag}.jsonl.gz','rt',encoding='utf8') as f:
            seen.update(json.loads(x)['document_text'] for x in f)
    lm=language(sorted(seen))
    path=Path('tools/pivot_lm.json.gz')
    with gzip.GzipFile(str(path),'wb',mtime=0) as f:
        f.write(json.dumps(lm,ensure_ascii=False,separators=(',',':')).encode())
    print(len(seen),lm['total'],len(lm['uni']),len(lm['bi']),path.stat().st_size,flush=True)
    nli=[json.loads(l) for l in (OUT/'prec-nli.jsonl').read_text('utf8').splitlines()]
    out=[]
    for i,r in enumerate(rows()):
        assert r['pair_id']==nli[i][0]
        out.append(extract(r['model_output'],r['document_text'],nli[i][1],lm))
    assert all({k:len(v) for k,v in t.items()}=={k:len(v) for k,v in out[0][0].items()} for t,p in out)
    store('features',out)
    print(len(out),{k:len(v) for k,v in out[0][0].items()})
if __name__=='__main__':
    main()
