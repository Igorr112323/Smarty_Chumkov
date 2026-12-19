"""Read-only historical error audit. Never imported during learning or prediction."""
from tools.swap_audit import OUT,read,rows,load,save
from tools.prec_second import suggestions,calibration
from spanver.prec_policy import score
from spanver.claim_policy import overlap
from collections import Counter
import csv,json
from pathlib import Path
def main():
    data=rows()
    old=read(OUT/'22-pool-coords.json')['safe']
    info={}
    for name,kind in [('fp','wide'),('fn','only_cut')]:
        g=Counter();lines=[]
        for r in csv.DictReader((OUT/f'21-{name}.csv').open(encoding='utf8')):
            if r['cause']!=kind:continue
            i,j=int(r['i']),int(r['gold_j' if name=='fp' else 'j'])
            row=data[i];n=len(row['model_output']);golds=[(s['start'],s['end']) for s in row['spans']]
            p=old[i];z=golds[j]
            assert len(p)<=1
            q=overlap(p[0],z) if p else 0.
            if not p:key='silent'
            elif q>=.5:key='hit'
            elif max(overlap(p[0],s) for s in golds)>=.5:key='other_matched'
            elif p[0]==[0,n-1]:key='still_full'
            elif p[0][0]<=z[0]<=z[1]<=p[0][1]:key='inside'
            elif q>0:key='partial'
            else:key='separate'
            g[key]+=1
            max_trim=max(0,min(z[1],p[0][1])-max(z[0],p[0][0])+1)/(z[1]-z[0]+1) if p else 0.
            lines.append(dict(i=i,j=j,status=key,iou=q,gold=z,pred=p,n=n,max_trim_iou=max_trim))
        info[kind]=dict(counts=g,rows=lines)
        print(kind,g,flush=True)
    (OUT/'23-diagnostic.json').write_text(json.dumps(info,indent=1)+'\n','utf8')
    ctrl=read(Path('tools/prec_second_lock.json'))['plans']['cheap-0']
    frozen=read(Path('tools/prec_sixth_lock.json'))['plans']['cost-long']
    assert all(ctrl[k]==v for k,v in frozen.items() if k!='head')
    inputs=load('c')
    caps=(.19,.235,.27,.30,.325,.345)
    for k in range(5):
        block=[(i,z,{'tydi':score(z,p['tydi'])},[u,v]) for f,i,z,p,u,v,*_ in inputs if f==k]
        ts=calibration(data,block,suggestions(block,ctrl),ctrl,caps)
        print(k,[c for c,t in zip(caps,ts) if abs(t-ctrl['cuts'][k])<1.e-10],flush=True)
if __name__=='__main__':main()
