"""Read the four earlier JSON encodings of C under the same exact audit plan."""
from replay import *
import replay
def legacy(group):
    assert group in LEGACY
    z=W/group
    dc=read(z/'lock.json');m=read(z/'menu.json')['menu'];training=read(z/'training.json')
    assert h(z/'training.json')==dc['training'] and h(z/'start.json')==dc['start'] and h(z/'menu.json')==dc['menu']
    inps={group+'/'+q:h(z/q) for q in ['plan.md','registration.json','start.json','menu.json','training.json','lock.json','fit_'+group+'.py']}
    out={}
    for s in PANELS:
        path=z/'grid'/(s+'-C.json')
        assert h(path)==training['grid'][s]
        inps[group+'/grid/'+path.name]=h(path)
        a=read(path)
        assert len(a)==5 and all(len(x)==len(m) for x in a)
        assert all(len(q)==25 and all(type(t)==int for t in q) for cell in a for q in cell)
        out[s]=[[tuple(row) for row in block] for block in a]
    return inps,out,m,dc
def run():
    mode,tag=sys.argv[1:]
    if mode=='verify':return replay.main()
    assert mode in ('test','audit') and re.fullmatch('set[0-9]{2}[a-z]?',tag)
    assert h(P/'plan.md')==read(P/'registration.json')['plan']=='a406309c41d0be2ac5c28e44ef85f9b725478ac9c20e1299c9fa84ff38d30552'
    assert h(P/'replay.py')=='a4ad216b15c2d6bb149dd61350b26032c4474cb1ba7e5ffda6df2c321ca71f86'
    pins={p.relative_to(W).as_posix():h(p) for p in [Path(__file__),P/'plan.md',P/'registration.json',P/'replay.py',W/'review/plan.md',W/'plan.md']}
    groups=sorted(LEGACY)
    cases={}
    for group in groups:
        refs,grid,menu,dec=legacy(group)
        assert all(tuple(menu[int(i)])==tuple(v) for i,v in dec['definitions'].items())
        cases[group]=grid,menu,dec
        pins.update(refs)
    if mode=='test':
        print('json matrix ok',len(pins),list(cases))
        return
    folder=P/tag
    folder.mkdir(exist_ok=False)
    start=save(folder/'start.json',dict(utc=now(),pins=pins,groups=groups))
    summary={};reports={};fail=[]
    totals=dict(alternatives=0,eligible=0,examined=0,discrepancies=0,exact_ties=0,cell_vectors=0,checked_sums=0,definitions=0)
    for group,(grid,menu,dec) in cases.items():
        info=checkgrid(group,grid,grid,scope(group,menu),menu,dec)
        if info['discrepancies']:fail.append(group)
        stat={k:(len(info[k]) if k=='discrepancies' else info[k]) for k in totals}
        summary[group]=stat
        for k,x in stat.items():totals[k]+=x
        reports[group]=save(folder/(group+'.json'),dict(group=group,utc=now(),start=start,**info))
        print(group,len(menu),stat['exact_ties'],stat['discrepancies'],now(),flush=True)
    for path,sig in pins.items():assert h(W/path)==sig,path
    complete=save(folder/'complete.json',dict(utc=now(),start=start,answers=reports,totals=totals,summary=summary,differences=fail,
                                             train_grid_only=True,observations_read=False))
    print('completed',tag,complete,totals)
    assert not fail,fail
if __name__=='__main__':run()
