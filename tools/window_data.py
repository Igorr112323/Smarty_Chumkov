"""Create input-only features. No fitted weights or cross-example statistics."""
import json
from pathlib import Path
from spanver.support_windows import features
from spanver.v7_inputs import lineage_index, input_keys
from tools.check_ranks import read

def data():
    train, val = read('train'),read('val')
    gold = [r for r in train if r['source_dataset'] in ('gold_v3','mfava_train_v3')]
    aux = [r for r in train if r['source_dataset'] not in ('gold_v3','mfava_train_v3')]
    assert len(gold)==551 and len(val)==150 and len(aux)==2033
    return gold+val+aux

def isolation(rows):
    train = rows[:551]+rows[701:]
    keys = lineage_index(train)
    return [keys[r['pair_id']] if i<551 or i>=701 else input_keys(dict(r,split='train'))
            for i,r in enumerate(rows)]

def main():
    rows = data()
    with Path('out/windows.jsonl').open('w',encoding='utf8') as file:
        for j,r in enumerate(rows):
            g,t = features(r['model_output'],r['document_text'])
            print(json.dumps((r['pair_id'],g,t),separators=(',',':')),file=file)
            if j in (550,700) or j%500==0:
                file.flush()
                print('cached',j+1,flush=True)
    keys = isolation(rows)
    val = set().union(*keys[551:701])
    print('val overlaps',sum(bool(k & val) for k in keys[:551]),sum(bool(k & val) for k in keys[701:]))

if __name__=='__main__':
    main()
