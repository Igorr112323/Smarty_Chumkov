from tools.claim_study import examples
from spanver.prec_evidence import tasks,Bilingual
from pathlib import Path
import json,time
def main():
    start=time.time()
    rows=examples()
    model=Bilingual()
    with Path('out/prec-nli.jsonl').open('w',encoding='utf8') as out:
        for i in range(0,len(rows),20):
            blocks=[list(tasks(r['model_output'],r['document_text'])) for r in rows[i:i+20]]
            probs=model.batch([x for b in blocks for x in b])
            k=0
            for r,b in zip(rows[i:i+20],blocks):
                vec=[probs[j:j+3] for j in range(k,k+len(b),3)]
                print(json.dumps([r['pair_id'],vec],separators=(',',':')),file=out)
                k+=len(b)
            assert k==len(probs)
            out.flush()
            print(i,round(time.time()-start,2),flush=True)
if __name__=='__main__':
    main()
