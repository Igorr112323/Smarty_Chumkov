"""Local, label-free feature cache. Only TRAIN gold and validation, no trained weights."""
import json
from pathlib import Path
from tools.claim_study import examples
from spanver.claim_decision import raw_table
from spanver import fresh_ranker as fr

def main():
    dummy = dict(schema=fr.SCHEMA, features=list(fr.FEATURE_NAMES),candidate=dict(baseline=0.,trees=[]))
    with Path('out/decision-cache.jsonl').open('w',encoding='utf8') as f:
        for i,r in enumerate(examples()):
            table = raw_table(r['model_output'],r['document_text'],dummy)
            print(json.dumps([r['pair_id'],table],ensure_ascii=False,separators=(',',':')),file=f)
            if i%100==0 or i==700:
                print('cached',i+1,flush=True)
                f.flush()
if __name__=='__main__':
    main()
