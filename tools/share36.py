"""Local synthetic validation. The EXE must already be serving on 127.0.0.1:18766."""
import hashlib
import json
import random
from pathlib import Path
from statistics import mean
from tools.calibrate_ai_share import mixtures, sentences, pick, interleave, SHARES
from tools.controlled35 import ask, PAIRS
from tools.share35 import describe
from tools.replay34 import development
from spanver.share_calibration import fit, predict, estimate, copy_novelty

OUT = Path('out/series36')
SEEDS = range(36_000, 36_012)


def sample(rows, role):
    """Resample the original pools. Repetitions are not independent documents."""
    source = sorted(rows, key=lambda r:hashlib.sha256(r['pair_id'].encode()).hexdigest())
    blocks = 12 if role=='train' else 6
    base = mixtures(rows,role)
    for group in range(blocks):
        pool=source[group::blocks]
        original=base[group*5:(group+1)*5]
        doc=original[0]['document']
        answers=[s for r in pool for s in sentences(r['model_output'])]
        documents=sentences(doc)
        n=len(original[0]['components'])
        for x in original:
            yield group,0,x['share'],doc,[c['text'] for c in x['components']]
        for seed in SEEDS:
            for i,k in enumerate(SHARES):
                rng=random.Random(10000*seed+10*group+i)
                want=int(k*n)
                mixed=interleave(pick(documents,n-want,rng),pick(answers,want,rng))
                yield group,seed,k,doc,[text for _,text in mixed]


def evaluate(thresholds, rows, role):
    for group,seed,target,doc,units in sample(rows,role):
        text='\n'.join(units)
        value,meta=estimate(text,doc)
        raw=meta['ai_share_raw']
        if role=='val':
            result,_=ask(text,doc)
            assert result['ai_share']==value and result['meta']['ai_share_raw']==raw
        yield dict(group=group,seed=seed,target=target,raw=raw,estimate=value,units=len(units),
                   refit=predict(raw,payload=thresholds) if thresholds else None)


def mask_check():
    pairs=[x.split('|') for x in PAIRS.splitlines()]
    assert len(pairs)==24
    output={}
    for key,copy in [('reworded',False),('copy_first',True)]:
        rows=[]
        for k in range(6):
            units=pairs[4*k:4*k+4]
            doc=' '.join(x for x,_ in units)
            for mask in range(16):
                # Select all subsets once, including the empty/full endpoints.
                answer=' '.join(y if mask&(1<<i) and not (i==0 and copy) else x
                                for i,(x,y) in enumerate(units))
                value=ask(answer,doc)[0]['ai_share']
                assert value==estimate(answer,doc)[0]
                rows.append(dict(group=k,mask=mask,target=mask.bit_count()/4,estimate=value))
        output[key]=describe(rows)
    return output


def run():
    _,val,_=development()
    train=[json.loads(s) for s in Path('out/data/train.jsonl').read_text('utf8').splitlines()]
    a=list(evaluate(None,train,'train'))
    def refit(pool):
        return fit([(item['raw'],item['target']) for item in pool])
    base=refit([u for u in a if not u['seed']])
    enlarged=refit([u for u in a if u['seed']])
    print('fit',base,enlarged,flush=True)
    b=list(evaluate(enlarged,val,'val'))
    result={'train_fit':base,'train_extended_fit':enlarged,'training':a}
    for k,ext in [('original',False),('extended',True)]:
        records=[u for u in b if bool(u['seed'])==ext]
        result[k]=describe(records)
        result[k]['refit_mae']=mean(abs(u['refit']-u['target']) for u in records)
        result[k]['sum_error']=sum(abs(u['estimate']-u['target']) for u in records)
        print(k,len(records),result[k]['mae'],result[k]['refit_mae'],result[k]['exact'],flush=True)
    result.update(mask_check())
    for k in ['reworded','copy_first']:
        print(k,result[k]['n'],result[k]['mae'],result[k]['exact'],flush=True)
    (OUT/'mixture.json').write_text(json.dumps(result,indent=1),'utf8')


if __name__=='__main__':
    run()
