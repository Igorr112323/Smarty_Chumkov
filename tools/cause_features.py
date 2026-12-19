"""Prepare only C/val and inner predictions here. T accessed in cause_final."""
import gzip,json
from pathlib import Path
from tools.claim_study import examples
from tools.decision_trace import caches
from tools.recovery_study import views
from tools.decision_bench import scores
from spanver.cause_rank import context
from spanver.v7_inputs import nested_graph

def data():
    rows=examples()
    return rows,caches(rows),scores(rows[:551],'train')+scores(rows[551:],'val')

def prepare_all(data,records):
    rows,tables,sem=data
    result={}
    for d in records:
        i=d['i']
        assert i not in result
        r=rows[i]
        result[i]=context(r['model_output'],r['document_text'],tables[i],d,sem[i])
    return result

def source(k):
    blocks=[]
    for j in range(3):
        blocks.extend(json.loads(Path(f'out/cause-{k}-{j}.json').read_text('utf8')))
    return blocks

def main():
    raw=data()
    for k in range(5):
        for tag in ['c','v']:
            z=prepare_all(raw,views(k,tag))
            # Store in order. Each observation contains only its own input and A predictions.
            with gzip.open(f'out/cause-features-{k}-{tag}.gz','wt',encoding='utf8',compresslevel=1) as f:
                json.dump(z,f,ensure_ascii=False,separators=(',',':'))
            print(k,tag,len(z),flush=True)
if __name__=='__main__':
    main()
