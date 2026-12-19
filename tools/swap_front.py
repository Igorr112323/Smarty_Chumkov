"""Display-only Pareto summaries. Never import this module from training or inference."""
import csv,gzip,itertools
from tools.swap_audit import OUT,save

def load(tag):
    path=OUT/f'21-{tag}-t.csv'
    f=path.open('rt',encoding='utf8') if tag=='line' else gzip.open(str(path)+'.gz','rt',encoding='utf8')
    with f:
        for row in csv.DictReader(f):
            row['family']=tag
            yield row
def main():
    groups={}
    pareto=[]
    for group,series in [('old',['line','curve']),('new',['reserve'])]:
        samples=list(itertools.chain.from_iterable(map(load,series)))
        candidates=[]
        for p in samples:
            f=float(p['span_F1']);x=float(p['token_FPR'])
            a,b,c=(int(p[k]) for k in ('TP','FP','FN'))
            assert a+c==213 and abs(2*a/(2*a+b+c)-f)<1e-10
            assert abs(x-int(p['tFP'])/13338)<1e-10
            if min(float(p['token_F1']),float(p['answer_F1']))<.5 or max(float(p['answer_FPR']),float(p['candidate_FPR']))>.40:
                continue
            candidates.append(dict(row=p,x=x,y=f,raw=[a,b,c],step=a>74 and b<=111))
        candidates.sort(key=lambda d:(d['x'],-d['y'],d['raw'][1]))
        stats=dict(total=len(samples),non_token_limits=len(candidates))
        for subset in ('all','step'):
            pool=[c for c in candidates if subset=='all' or c['step']]
            prev=-1.
            part={}
            for z in pool:
                if z['y']<=prev:
                    continue
                prev=z['y']
                pareto.append(dict(series=group,subset=subset,**z['row']))
                for goal in [.40,.41,.42,.43,.44,.45,.50]:
                    if z['y']>=goal and str(goal) not in part:
                        part[str(goal)]=[z['x'],z['y'],z['raw']]
                if z['x']<=.35:
                    part['best']=[z['x'],z['y'],z['raw']]
                part['free']=[z['x'],z['y'],z['raw']]
            stats[subset]=part
        groups[group]=stats
    with (OUT/'21-front.csv').open('w',encoding='utf8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(pareto[0]),lineterminator='\n')
        w.writeheader();w.writerows(pareto)
    save('tradeoff',groups)
    print(len(pareto),groups['new']['step']['best'])
if __name__=='__main__':
    main()
