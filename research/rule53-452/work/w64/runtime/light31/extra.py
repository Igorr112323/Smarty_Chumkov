"""Small direct proof of the positive one-action branch and failure-safe model projection."""
from pathlib import Path
import sys,json,copy
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
def worker():
    import probe as t
    compact=t.p._linked_plugin64()._xx64()
    count=0
    for text in ('Смена','🚚','123','роспись','𝟚𝟛'):
        doc='Ни одного совпадения.'
        coords=[(0,len(text)-1)]
        bounds=[(0,1,0,len(text)-1,False)]
        pair=(dict(coords=coords,bounds=bounds),[t.xx.ground._norm(text,{})])
        evidence=(0.,False,False,(),(),())
        state1=(bounds,evidence,None,None,None,(),None,None)
        state2=(bounds,evidence,None,None,())
        base=tuple(coords)
        ref=t.xx.record(text,pair,t.xx._support(doc))
        options,spans=t.xx._options(state1,ref,((base,True),)*3)
        context=[doc,None]
        got=compact.profile(text,pair,state2,base,t.model,context)
        assert options[2]==got[0][2]==(0,) and spans==got[1]==(base,)
        assert not got[2] and context[1] is None
        assert compact.decision(got,t.model['recipe'])==base
        count+=1
    rejected=0
    for i in range(6):
        model=copy.deepcopy(t.full)
        if i==0:model['locator'][0][0].pop()
        elif i==1:model['locator'][1][1][1][0][8]=float('inf')
        elif i==2:model['locator'][1][1][1][1].append(0.)
        elif i==3:model['locator'][0][1][1][0][1]=False
        elif i==4:model['recipe'][1]=0
        else:model['forest']['W'][1].pop()
        try:t.a.project_xx(model)
        except ValueError:rejected+=1
        else:raise ValueError(i)
    print(json.dumps(dict(single_option=count,refused=rejected)))
def outer():
    import test as c
    cap=c.task_limits()
    folder,h=c.BUNDLES['L31']
    data=HERE/folder/'L31/selected.json'
    selected=json.loads(c.b.read(data))
    assert h==selected['sha256']
    area=HERE/selected['path']
    c.exe.validate(area,h)
    results={}
    for version,py in c.b.CPYTHONS.items():
        for kind in ('standard','portable'):
            value=c.run(py,area.parent/kind/'app',[str(Path(__file__).resolve()),'test'])
            assert value=={'single_option':5,'refused':6}
            results[version+'-'+kind]=value
    report=dict(job=cap(),program=c.b.shafile(Path(__file__)),probe=c.b.shafile(HERE/'probe.py'),
                anchor=c.b.shafile(data),tests=results)
    c.b.write(HERE/'audit-a/extra.json',c.b.receipt(report))
    print(c.b.shafile(HERE/'audit-a/extra.json'),results)
if __name__=='__main__':worker() if sys.argv[1:]==['test'] else outer()
