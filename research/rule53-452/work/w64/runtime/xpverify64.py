"""XP-specific equivalence checks against unmodified forest evaluation."""
import math
def supplemental(actual,xp,original):
    head=original['forest']['W']
    source=dict(original,forest={'W':head})
    checked=0
    tested=0
    leaves=[set() for _ in head[1]]
    def assert_direct(x):
        nonlocal checked
        assert actual._eval64(x,head).hex()==xp._eval(x,head).hex()
        for bag,(tests,scores) in zip(leaves,head[1],strict=True):
            where=0
            for j,cut in tests:where=where*2+int(x[j]>cut)
            bag.add(where)
        checked+=1
    for base in ((0,)*103,tuple(i*401-5000 for i in range(103))):assert_direct(base)
    for tests,scores in head[1]:
        for j,cut in tests:
            for pos in (math.nextafter(cut,-math.inf),cut,math.nextafter(cut,math.inf)):
                x=[0]*103
                x[j]=pos
                assert_direct(tuple(x))
            tested+=1
    assert tested==144 and checked==434
    changes=active=chosen=0
    for size in (1,2,3,6,11,12,13,23,35):
        bounds=[(j,j+1,3*j+5,3*j+6,False) for j in range(size)]
        events=[]
        m=(0.,False,False,(),(),())
        local=tuple(.45+((j+1)%7)/14. for j in range(size))
        loc=tuple(.5+((j+2)%8)/16. for j in range(size))
        raw=(bounds,m,(),local,(loc,),events,(),())
        compact=(bounds,m,local,loc,events)
        whole=xp.xm._whole(raw)
        on=tuple(xp.xm.cost.action(raw,1,1,True))
        assert whole==actual._whole(compact)
        assert on
        for x in ((0,)*103,tuple(i*401-5000 for i in range(103))):
            old=xp.xm._logit(x,original['whole'])
            w=xp._eval(x,head)
            score=(old+w)*.5
            expected=xp._new((raw,.7,x),original,whole,score,(7,))[0]
            answer=actual._new64((compact,.7,x),source,on,whole)
            assert answer==expected
            chosen+=int(answer!=on)
            changes+=int(score!=old)
            active+=1
    assert active==18 and changes>0
    return dict(nodes=tested,vectors=checked,branches=sum(map(len,leaves)),possible=4*len(leaves),
        fully_seen_trees=sum(len(s)==4 for s in leaves),decisions=active,scored=changes,selected_changes=chosen)
