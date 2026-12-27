"""Illustrative CPU probes, separate from all official fixtures and acceptance inputs."""
from pathlib import Path
import sys,os,time,math,re,cProfile,pstats,json
sys.path.insert(0,str(Path(os.environ['ROOT_PROJECT'])))
W=Path(os.environ['WORK63'])
import ground63 as base,monotone63 as mon,density63 as density,style63 as style
from spanver.share_calibration import estimate

def make(n,delta):
    words=[]
    size=0
    places=['приёмной зоне','дальнем зале','тёплом боксе','холодном цехе','закрытом ангаре']
    types=['Ведомость','Книга','Форма','Этикетка','Карточка','Опись','Строка']
    i=7
    while size<n:
        b=f'{types[i%len(types)]} №{i} лежала в {places[i%len(places)]} рядом с ящиком {5*i+delta}. '
        c=f'Утром весы показали {i*7+delta} кг, а вечером мастер снял показания и закрыл склад. '
        words.extend((b,c))
        size+=len(b)+len(c);i+=1
    return ''.join(words)[:n]
def run_old(a,d,theta):
    result=[]
    nt=0
    for b in base.prepare(a,d):
        data,ch=density.data(a,b,theta)
        result.extend(density.decide(data,['A',1,.675,.25,0]))
        nt+=len(ch)
    score,meta=estimate(a,d)
    return nt,len(result),score

def timed(fn,name,points,theta,folder):
    report=[]
    for n,m in points:
        a=make(n,2);d=make(m,0)
        cpu=time.process_time()
        start=time.perf_counter()
        rec=fn(a,d,theta)
        t=time.perf_counter()-start
        proc=time.process_time()-cpu
        print(name,n,m,round(t*1000,2),round(proc*1000,2),rec,flush=True)
        report.append(dict(a=n,d=m,result=list(rec),time=t,cpu=proc))
    c=cProfile.Profile()
    c.runcall(fn,make(45000,2),make(7000,0),theta)
    table=pstats.Stats(c).stats
    hot=[]
    for (path,line,f),record in sorted(table.items(),key=lambda x:-x[1][2])[:25]:
        nc,cc,own,agg,callers=record
        hot.append([Path(path).name,line,f,cc,own,agg])
    print('hot',[(h[2],round(h[4],4)) for h in hot[:7]],flush=True)
    (folder/(name+'.json')).write_text(json.dumps(dict(python=sys.version,samples=report,hot=hot),
                  ensure_ascii=False,indent=2),encoding='utf8')
def main():
    theta=json.loads((W/'A/training.json').read_bytes())['training']['v70']['theta']
    folder=W/'engineering'
    folder.mkdir(exist_ok=True)
    points=[(960,1024),(1024,5200),(12000,4500),(45000,7000),(1200,44000),(210000,210000)]
    tag=sys.version.split()[0]
    if len(sys.argv)==1:timed(run_old,'original-'+tag,points,theta,folder)
    else:
        import importlib
        f=importlib.import_module(sys.argv[1])
        timed(f.run,sys.argv[1]+'-'+tag,points,theta,folder)
if __name__=='__main__':main()
