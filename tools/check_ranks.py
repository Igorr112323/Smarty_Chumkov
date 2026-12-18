"""Diagnostics restricted to development splits. No question, ID or label as input."""
import json
from collections import Counter
from pathlib import Path
from spanver.measurement import hit, match, report, check
from spanver.protocol_candidates import candidate_spans

def read(split):
    assert split in ('train','val')
    rows=[json.loads(line) for line in Path('out/data/'+split+'.jsonl').read_text('utf8').splitlines()]
    assert all(x['split']==split for x in rows)
    return rows

def diagnostic(rows,rankings):
    d=Counter()
    for r,rank in zip(rows,rankings,strict=True):
        a=r['model_output']
        gold=check(r['spans'],a)
        allc=[s[:2] for s in candidate_spans(a)]
        d['gold']+=len(gold)
        d['reachable']+=len(match(allc,gold))
        d['whole']+=len(match([(0,len(a)-1)],gold))
        for k in (1,2,3,5,10):
            d[f'top{k}']+=len(match(rank[:k],gold))
        d['no_hit']+=len(gold)-len(match(rank,gold))
    return dict(d)

def main():
    from spanver.ranker import score_candidates
    rows=read('val')
    stats=report(rows)
    ranks=[]
    for r in rows:
        a=r['model_output']
        c=score_candidates(a,r['document_text'])
        ranks.append([(v['start'],v['end']) for v in sorted(c['rows'],key=lambda v:-v['risk'])])
    stats['rank_diagnostic']=diagnostic(rows,ranks)
    Path('out/baseline.json').write_text(json.dumps(stats,indent=2)+'\n','utf8',newline='\n')
    print(stats)

if __name__=='__main__':
    main()
