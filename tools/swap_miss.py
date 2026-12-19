"""Descriptive missed-region audit only, no training and no parameter selection."""
import csv
from tools.swap_audit import OUT,metrics,read,active,overlap,save,rows
from tools.swap_check import SERIES
from tools.swap_eval import Meter,check,compare
from tools.swap_curve import bags_for

def main():
    data=rows()
    meter=Meter(data)
    records={int(x['i']):x for x in csv.DictReader((OUT/'21-fp.csv').open(encoding='utf8')) if float(x['max_iou'])>0}
    assert len(records)==26
    approved={r['plan'] for r in csv.DictReader((OUT/'21-results.csv').open(encoding='utf8'))
              if int(r['eligible']) and int(r['TP'])>74 and int(r['FP'])<=111}
    fixes={i:[] for i in records}
    for name in SERIES:
        for plan,coords in read(OUT/f'21-{name}-coords.json').items():
            for i in records:
                j=int(records[i]['gold_j'])
                _,matches=meter.one(i,tuple(map(tuple,coords[i])))
                if j in matches:
                    fixes[i].append(name+'/'+plan)
    table=[]
    for k,i,z,c,t,f,a in metrics('t'):
        if i not in records:
            continue
        r=records[i]
        gold=data[i]['spans'][int(r['gold_j'])]
        edge=gold['start'],gold['end']
        rank=sorted(c,key=lambda x:x['rank0'],reverse=True)
        hit=next(((j,x['margin']) for j,x in enumerate(rank,1) if overlap(x['lr'],edge)>=.5),('',''))
        details=[*edge,*hit,len(fixes[i]),len(approved.intersection(fixes[i])),' '.join(fixes[i])]
        table.append([r[key] for key in ('fold','i','cause','max_iou','start','end','left_delta','right_delta')]+details)
    with (OUT/'21-near.csv').open('w',encoding='utf8',newline='') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow('fold i cause IoU start end left_delta right_delta gold_start gold_end rank margin fixed_any fixed_step plans'.split())
        w.writerows(sorted(table,key=lambda x:-float(x[3])))
    out=dict(overlap=len(fixes),fixed_any=sum(bool(x) for x in fixes.values()),
             fixed_step=sum(bool(approved.intersection(x)) for x in fixes.values()),
             eligible_step=len(approved),margins={})
    for part in ('v','t'):
        bags=bags_for(meter,part)
        ref=check(part,bags,meter,'f')
        series={}
        for gap in (.01,.02,.05,.10):
            for signals in (0,2,3):
                decisions=[]
                for k,i,z,c,t,f,a,opts in bags:
                    r=active(c)
                    if not f and opts and -gap<=r['margin']<0 and r['signals']>=signals:
                        decisions.append([r['lr']])
                    else:
                        decisions.append(f)
                m,h=meter.measure(bags,decisions,True)
                series[str(gap)+'/'+str(signals)]=compare(m,h,ref)
        out['margins'][part]=series
    save('proximity',out)
    print({k:v for k,v in out.items() if k!='margins'})
if __name__=='__main__':
    main()
