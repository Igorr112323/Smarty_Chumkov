"""Isolated external validation diagnostics. No T labels read or used."""
import json
from pathlib import Path
import numpy as np
from tools.claim_study import check,compact
from tools.check_ranks import read
from spanver.compact_claims import span

def emit(items):
    return [span(l,r,p) for l,r,p in items]

def rule(items,policy,cut):
    whole,*local=items
    if policy=='whole' or not local:
        return emit([whole]) if whole[2]>=cut else []
    best=sorted([x for x in local if x[2]>=cut],key=lambda x:-x[2])
    if policy=='one':
        return emit(best[:1])
    if policy=='all':
        return emit(best)
    bad=sum(x[1]-x[0]+1 for x in best)
    length=sum(x[1]-x[0]+1 for x in local)
    if bad>=length*.6 and whole[2]>=cut:
        return emit([whole])
    if policy=='contrast' and max(x[2] for x in local)-min(x[2] for x in local)<.40:
        return emit([whole]) if whole[2]>=cut else []
    return emit(best[:2])

def scores(rows,name):
    entries=[json.loads(x) for x in Path(f'out/ground-{name}.jsonl').read_text('utf8').splitlines()]
    assert [r['pair_id'] for r in rows]==[x[0] for x in entries]
    return [x[1] for x in entries]

def main():
    val=read('val')
    sem=scores(val,'val')
    log={}
    for method in ('whole','one','all','split','contrast'):
        for cutoff in (.50,.80,.95):
            m=check(val,[rule(x,method,cutoff) for x in sem])
            log[f'{method}-{cutoff}']=m
            print(method,cutoff,compact(m))
    Path('out/decision-bench.json').write_text(json.dumps(log,indent=2)+'\n','utf8')
if __name__=='__main__':
    main()
