"""Generate input-only claim scores for train/val using Horizon-Labs/hallucination-guard-small.
Pinned ONNX revision de598b4cc414e19b3572160b1aa02e874a5b6a82."""
import json
from time import perf_counter
from pathlib import Path
from spanver.ground_score import Ground
from tools.check_ranks import read

def main():
    net=Ground('out/ground')
    source='Новый поезд прибыл в Москву вечером 15 октября 1985 года.'
    print('unsupported probability: exact and changed',
        net.score(source,source),net.score(source,source.replace('1985','2015')),flush=True)
    train=[r for r in read('train') if r['source_dataset'] in ('gold_v3','mfava_train_v3')]
    start=perf_counter()
    for tag,rows in [('val',read('val')),('train',train)]:
        dest=Path(f'out/ground-{tag}.jsonl')
        prev=dest.read_text('utf8').splitlines() if dest.exists() else []
        with dest.open('a',encoding='utf8') as f:
            for j,r in enumerate(rows):
                if j<len(prev):
                    assert json.loads(prev[j])[0]==r['pair_id']
                    continue
                pred=list(net.claims(r['model_output'],r['document_text']))
                print(json.dumps([r['pair_id'],pred]),file=f,flush=True)
                if j%50==0 or j+1==len(rows):
                    print(tag,j+1,round(perf_counter()-start,1),flush=True)
if __name__=='__main__':
    main()
