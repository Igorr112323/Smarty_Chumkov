"""Keep variant selection on external validation. Calibrate costs on C only."""
from pathlib import Path
from collections import defaultdict
import json
from tools.cause_dev import (load_views,examples,threshold,score,predict,evaluate,combine)
from tools.recovery_study import tune,choose
from spanver.cause_compete import compete

MODES=('switch','recover','multi','joint','posterior','relative')

def main():
    rows=examples()
    rec=defaultdict(list)
    for k in range(5):
        c=load_views(k,'c')
        v=load_views(k,'v')
        h=json.loads(Path(f'out/cause-heads-{k}.json').read_text('utf8'))
        for g in list(c.values())+list(v.values()):
            score(g,h)
        before=predict(v,threshold(c,rows),{})
        for name in MODES:
            cal=[compete(g,name) for g in c.values()]
            val={i:compete(g,name) for i,g in v.items()}
            for cap in (.26,.30):
                t=tune(rows,list(c),cal,cap,.35)
                after={i:choose(s,t) for i,s in val.items()}
                r=evaluate(rows,v,after,before)
                r.update(cut=t)
                rec[name+'-'+str(cap)].append(r)
    stats={name:combine(arr) for name,arr in rec.items()}
    print([(n,round(s['mean'],4),s['raw'][:3]) for n,s in sorted(stats.items(),key=lambda it:-it[1]['mean'])])
    Path('out/cause-compete.json').write_text(json.dumps(dict(results=stats,by_model=rec),indent=1)+'\n','utf8')
if __name__=='__main__':
    main()
