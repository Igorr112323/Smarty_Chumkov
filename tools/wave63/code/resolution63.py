"""Aggregate localization audit. No examples or typed data are included."""
from common63 import *
from continuity63 import source
from fitA63 import labels
import lean63 as lean
from collections import defaultdict,Counter
def iou(a,b):
    return max(0,min(a[1],b[1])-max(a[0],b[0])+1)/max(1,max(a[1],b[1])-min(a[0],b[0])+1)
def run(g,rows):
    stats=defaultdict(Counter)
    for (row,props),u in zip(g,rows,strict=True):
        a=row['model_output']
        unit,portion=props
        for gold in row['spans']:
            ref=gold['start'],gold['end']
            def one(regions):return max((iou(z,ref) for z in regions),default=0.)
            full=ref[0]==0 and ref[1]==len(a)-1
            key='full' if full else 'partial' if portion<1. else 'multi'
            def add(k,score):stats[key][k]+=int(score>=.5)
            add('n',1.);add('detected',float(bool(u)));add('any_iou',one(u))
            add('coverage',any(2*(min(r,ref[1])+1-max(l,ref[0]))>=ref[1]+1-ref[0] for l,r in u))
            add('unit_overlap',one([(l,t) for i,j,l,t,skip in unit]))
            add('unit_equal',any(ref==(l,t) for _,_,l,t,_ in unit))
            add('same_start',any(x[0]==ref[0] for x in u));add('same_end',any(x[1]==ref[1] for x in u))
    return dict(stats)
def main():
    g,_,_,splits,_,_=source()
    data=[]
    for row in g:
        blocks=list(lean.prepare(row['model_output'],row['document_text']))
        assert len(blocks)==1
        item=blocks[0][0]
        data.append((row,(item['bounds'],labels(item,row)[0][1])))
    out={}
    for s in ('Q','W','X'):
        lock_=read(RUN/s/'lock.json')
        coords=unpack(RUN/s/'coords.z')
        for idx in lock_['frozen']+['nested']:
            z={name:run(data,coords[name+'.T'][str(idx)]) for name in splits}
            if idx==lock_['chosen']['S'] or idx=='nested':
                print(s,idx,[a['partial'] for a in z.values()],flush=True)
            out[s+'-'+str(idx)]=z
    lock(RUN/'audit'/'resolution.json',dict(source=sha(Path(__file__)),utc=now(),stats=out,
          caution='per-gold existence, no one-to-one or precision assertion'))
if __name__=='__main__':main()
