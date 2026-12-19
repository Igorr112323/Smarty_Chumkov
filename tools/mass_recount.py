"""Recount the four fixed coordinate sets without any ML libraries, predictions or tuning."""
from pathlib import Path
from collections import Counter
import csv,json
from tools.cause_verify import count
from spanver.protocol_candidates import candidate_spans

def main():
    out=Path('out')
    docs=[json.loads(s) for s in (out/'data/train.jsonl').read_text('utf8').splitlines()]
    docs=[x for x in docs if x['source_dataset'] in ('gold_v3','mfava_train_v3')]
    with (out/'19-coordinates.csv').open(encoding='utf8') as f:
        table=list(csv.DictReader(f))
    assert len(table)==len(docs)==551 and sum(len(d['spans']) for d in docs)==213
    for j,name in enumerate(['base','data','reserve','combined']):
        expected=json.loads((out/f'mass-final-{max(1,j)}.json').read_text('utf8'))
        ref=expected['micro' if j else 'baseline']
        raw=[[0]*15 for _ in range(5)]
        outside=0
        for i,(d,r) in enumerate(zip(docs,table,strict=True)):
            assert int(r['row'])==i and d['split']=='train'
            pred=[tuple(map(int,x.split('-'))) for x in r[name].split('|') if x]
            assert len(pred)==len(set(pred))
            v,_=count(d,pred)
            pool={(a,b) for a,b,s in candidate_spans(d['model_output'])}
            outside+=len(set(pred)-pool)
            c=Counter()
            for a,b in pool:
                correct=any(2*(min(b,s['end'])-max(a,s['start'])+1)>=
                            max(b,s['end'])-min(a,s['start'])+1 for s in d['spans'])
                c[correct,(a,b) in pred]+=1
            v+=[c[1,1],c[0,1],c[1,0],c[0,0]]
            for m,z in enumerate(v):
                raw[int(r['fold'])][m]+=z
        if j:
            assert raw==expected['folds']
        actual=list(map(sum,zip(*raw)))
        target=[ref[group][k] for group in ('span','token','answer','candidate')
                for k in ('TP','FP','FN','TN') if ref[group][k] is not None]
        assert actual==target and outside==ref['candidate']['outside']
        print(name,actual,'outside',outside)
if __name__=='__main__':
    main()
