"""Before data. All gate configurations, generated parameters and made-up input only."""
from assess65 import stable,rule53
import numpy as np
from pair import pair65 as t
from extend import neighbor65 as z
from advice import panel65 as adv
def encode(vals):
    result=[len(vals)]
    for h in vals:result.extend([h['start'],h['end'],round(h['risk']*1000000),round(h['confidence']*1000000),
                         ('number','temporal','contradiction','entity','scope','omission','unsupported_addition').index(h['type'])])
    return result+[0]*(25-len(result))
def synthetic_fast(a,d,n):
    whole,units=t.dual.evidence(a,d)
    nlocal=len(units[0][-1]) if units else len(t.ev._FAST_PARAMS[-1])
    return [(v,)+(0.,)*(len(whole)-1) for v in (n,n-1.5,n-1)]+[(n-.5,)+(0.,)*(nlocal-1)]
def fake(a,d,model):
    return model
def profiles(a,d,model):
    q,op,c=model
    return q,op,c,(q,)*6,(c,.21,.4,.9,.95,.2)if c is not None else (),(q,)*3,q
def pretend(st,model):
    q,op,c=model
    if len(q)>1:return None
    n=len(st.a)
    return ((0,n//4),tuple((.26+i*.15,.19+i*.11,.10+i*.20,.20,.15+i*.18) for i in range(4)))
def run(force):
    original_method=z.prev.prev.Evidence.use
    def supply(st,param):
        if force and st.kind!='stop' and tuple(param)==z.prev.CONTROL:return [st.piece(0,len(st.a)//4)]
        return original_method(st,param)
    original=t.context
    extra=adv.profiles
    check=z.prev.inspect
    reg=z.last.indicators
    def synthetic(st,model):
        n=len(st.a)
        spans=((0,n//4),(0,n-1),(0,n//2),(n//2,n-1))
        return spans,(((.2,.6,.4),(.52,.65,.82),(strength,.5,.2),(.3,-.4,.2)),((.28,.35,.5),(.45,.33,.69),(-.18,.2,.4),(.31,.4,.71)))
    assert z.last.eligible((0,4),(0,9),(0,11))==(True,True,True,False,True)
    assert z.last.eligible((0,3),(0,9),(0,11))==(True,False,True,False,True)
    assert z.last.eligible((0,11),(2,5),(0,11))==(True,False,False,True,True)
    assert [z.last.effects((.5,.25,0.))[j]for j in (0,2,3,4)]==[.5,.5625,.625,.5]
    menu=z.menu()
    assert len(menu)==len(set(menu))==871
    try:
        z.prev.prev.Evidence.use=supply
        t.context=fake
        adv.profiles=profiles
        z.prev.inspect=pretend
        sents=[(0,2,.2),(4,7,.6),(9,11,.3)]
        assert z.new_support((4,11),(4,7),sents,12)==((True,True,True),.3,.6)
        assert z.new_support((5,11),(4,7),sents,12) is None
        assert z.new_support((3,8),(4,7),sents,12) is None
        assert z.new_support((0,11),(4,7),sents,12)==((True,False,True),.2,.6)
        assert z.scores((.5,.25,.75))==(.5,.5625,.6875,.8125)
        z.last.indicators=synthetic
        live=0;changes=0;retained=0
        cases=checks=0;seen=set()
        for strength in (.4,.85):
            for a,d in [
                 ('Второй навес строят из дерева. Дорожка идёт от дома к саду.','Перед верандой расположена лестница со светильником.'),
                 ('В офисе выставка. На афише сменили дату. Курс открыт.','В офисе выставка. В зале горит красная лампа.'),
                 ('На вторник заказали 75 билетов.','На вторник заказали 72 билета.'),
                 ('Специалисты подготовили проект. Задание поставят утром. Проект утвердят в среду.','Складские запасы отгрузят после пересчёта.'),
                 ('Проект по развитию парка направили в комитет.','В комитет направили проект по развитию парка.'),
                 ('Чистая копия.','Чистая копия.'),
                 ('Длительное наблюдение. '*200,'В ожидании новой задачи.')]:
                n=len(a)
                q=[(0,n//4)]
                for score in (-3.,.6):
                    x=synthetic_fast(a,d,score)
                    for raw in ([],[t.ev.span(1,n-1,.42,'entity')]):
                        for ctx in [((), 'keep',.33),(q,'keep',None),([(0,0),(n-4,n-1)],'keep',.74),
                                    ((), 'clear',.27),(q,'add',.73)]:
                            weights=(x,ctx)
                            st=z.Evidence(raw,a,d,weights)
                            seen.add(st.kind)
                            grid=z.grid(raw,a,d,encode,fast=weights,prepared=st)
                            assert grid.shape==(871,25)
                            assert st.use(z.BASE)==rule53.transform(raw,a,d)
                            assert st.use(z.PRIOR)==t.wid.restore(raw,a,d,t.SEED,fast=x)
                            assert st.use(z.PAIRED)==t.Evidence(raw,a,d,weights).use(adv.PARAM)
                            assert st.use(z.KNOWN)==z.prev.prev.restore(raw,a,d,z.prev.CONTROL,fast=weights)
                            assert st.use(z.CHECKED)==z.prev.restore(raw,a,d,z.last.CORE,fast=weights)
                            assert st.use(z.MOVED)==z.last.restore(raw,a,d,z.CONTROL,fast=weights)
                            assert st.use(z.GUARDED)==z.fixbound.restore(raw,a,d,z.SCOPE,fast=weights)
                            if st.expand65:live+=1
                            for i,v in enumerate(menu):
                                pred=stable(st.use(v),a)
                                assert grid[i].tolist()==encode(pred),(i,v)
                                if i in (0,1,2,490,870):assert pred==z.restore(raw,a,d,v,fast=weights)
                                if v[0]>=0:
                                    assert len(pred)==len(st.keep65)
                                    if pred!=st.keep65:
                                        new,=adv.coords(pred);old,=adv.coords(st.keep65)
                                        assert new[0]<=old[0]<=old[1]<=new[1] and old!=new
                                        assert all(pred[0].get(k)==st.keep65[0].get(k)for k in ('risk','confidence'))
                                        changes+=1
                                    else:retained+=1
                                checks+=1
                            cases+=1
        assert cases==280 and checks==243880
        assert seen=={'left','right','both','none','stop'},seen
        print('extend',force,cases,checks,sorted(seen),live,changes,retained)
        if force:assert live>0 and changes>0 and retained>0
        else:assert retained>0
    finally:
        z.prev.prev.Evidence.use=original_method
        t.context=original
        adv.profiles=extra
        z.prev.inspect=check
        z.last.indicators=reg
if __name__=='__main__':run(False);run(True)
