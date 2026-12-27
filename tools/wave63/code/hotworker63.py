"""Only development inputs. CPython 3.10 CPU profile, not a timing acceptance record."""
import cProfile,pstats,os,sys,json,re,math,time,hashlib
from pathlib import Path
def inputs(n,bias):
    i=99
    parts=[]
    m=0
    while m<n:
        s=f'Цех {i%211} получил партию кабеля № {i}. Надёжность проверили на {bias+i%30} участках, для расчётов отложили {i%101} м. '
        parts.append(s)
        i+=1;m+=len(s)
    return ''.join(parts)[:n]
def make(n):
    p='В районный совет поступили сведения о парковке. Планируется обновление документов. '
    return (p*(n//len(p)+1))[:n]
def series():
    return [('parallel',inputs(1387,1),inputs(1387,0)),('sources',inputs(3561,4),inputs(47883,0)),
           ('local',inputs(46169,4),inputs(46169,0)),('long',make(47033),make(5251)),
           ('literal',inputs(48173,0),inputs(48173,0))]
def hot(a,d,verify):
    t=time.perf_counter()
    base=verify(a,d)
    warm=time.perf_counter()-t
    c=cProfile.Profile()
    tested=c.runcall(verify,a,d)
    assert base['spans']==tested['spans']
    table=pstats.Stats(c).stats
    out=[]
    for (path,line,f),rec in sorted(table.items(),key=lambda x:-x[1][2])[:95]:
        nc,cc,own,agg,callers=rec
        out.append((Path(path).name,line,f,cc,own,agg))
    return dict(answer=len(a),document=len(d),hot=out,single=warm,
               spans=len(base['spans']),method=base['meta']['method'],tokens=base['meta']['tokens'])
def run():
    root=Path.cwd().resolve()
    sys.path.insert(0,str(root))
    from spanver.product import verify
    all_={k:hot(a,d,verify) for k,a,d in series()}
    print(json.dumps(all_,allow_nan=False))
if __name__=='__main__':run()
