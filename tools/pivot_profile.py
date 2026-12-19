"""Read-only descriptive comparison, not imported from the predictors."""
import csv
from collections import defaultdict
from tools.pivot_prepare import OUT,cache,dump,rows
from tools.cause_verify import count

def main():
    data=rows()
    top={(int(x['i']),int(x['j'])) for x in csv.DictReader((OUT/'21-fn.csv').open(encoding='utf8')) if x['cause']=='only_cut'}
    current=cache('t');features=cache('features');scored=cache('scores-t')['all']
    groups=defaultdict(list)
    for (k,i,p),s in zip(current,scored):
        raw,ok=count(data[i],p['base'])
        x=features[i][0]
        cases=[]
        if ok:cases.append('now_hit')
        if raw[1]:cases.append('now_fp')
        if not p['base'] and not data[i]['spans'] and p['active']:cases.append('silent_clean')
        if not p['base'] and data[i]['spans'] and p['active']:cases.append('silent_error')
        for j in range(len(data[i]['spans'])):
            if (i,j) in top:
                cases.append('top_original')
                cases.append('top_recovered' if j in ok else 'top_missed')
        for g in cases:
            groups[g].append(dict(words=len(data[i]['model_output'].split()),chars=len(data[i]['model_output']),
                margin=p['margin'],original_margin=p['prior_margin'],number_missing=x['bind'][1],name_missing=x['bind'][7],
                lost=x['phrase'][0],adjacent_missing=x['phrase'][2],split=x['phrase'][5],surprise=x['lm'][0],
                surprise_missing=x['lm'][7],focus=x['shape'][12],documents=x['shape'][9],
                answer=s['positive'],global_risk=s['broad'],peak=s['local'],direct=int(not p['active'])))
    out={}
    for g,bag in groups.items():
        out[g]=dict(n=len(bag),**{k:round(sum(r[k] for r in bag)/len(bag),6) for k in bag[0]})
    dump(OUT/'22-profile.json',out)
    for k in ('top_missed','silent_clean','now_hit','now_fp'):print(k,out[k])
if __name__=='__main__':main()
