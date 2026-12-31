"""Before data. All gate configurations, generated parameters and made-up input only."""
from assess65 import stable,rule53
import numpy as np
from pair import pair65 as t
from anchor import check65 as z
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
    return ((n//3,2*n//3),tuple((.22+i*.15,.15+i*.18,.73-i*.13,.48,.18+i*.18) for i in range(4)))
def run():
    original=t.context
    extra=adv.profiles
    check=z.prev.inspect
    menu=z.menu()
    assert len(menu)==len(set(menu))==26746
    try:
        t.context=fake
        adv.profiles=profiles
        z.prev.inspect=pretend
        cases=checks=0;seen=set();arms=set()
        for a,d in [
             ('Второй навес строят из дерева. Дорожка идёт от дома к саду.','Перед верандой расположена лестница со светильником.'),
             ('В офисе выставка. На афише сменили дату. Курс открыт.','В офисе выставка. В зале горит красная лампа.'),
             ('На вторник заказали 75 билетов.','На вторник заказали 72 билета.'),
             ('Специалисты подготовили проект. Задание поставят утром. Проект утвердят в среду.','Складские запасы отгрузят после пересчёта.'),
             ('Проект по развитию парка направили в комитет.','В комитет направили проект по развитию парка.'),
             ('Чистая копия.','Чистая копия.'),
             ('Длительное наблюдение. '*200,'В ожидании новой задачи.')]:
            n=len(a)
            q=[(3,n//2+3)]
            for score in (-3.,.6):
                x=synthetic_fast(a,d,score)
                for raw in ([],[t.ev.span(1,n-1,.42,'entity')]):
                    for ctx in [((), 'keep',.33),(q,'keep',None),([(0,0),(n-4,n-1)],'keep',.74),
                                ((), 'clear',.27),(q,'add',.73)]:
                        weights=(x,ctx)
                        st=z.Evidence(raw,a,d,weights)
                        seen.add(st.kind)
                        grid=z.grid(raw,a,d,encode,fast=weights,prepared=st)
                        assert grid.shape==(26746,25)
                        assert st.use(z.BASE)==rule53.transform(raw,a,d)
                        assert st.use(z.PRIOR)==t.wid.restore(raw,a,d,t.SEED,fast=x)
                        assert st.use(z.PAIRED)==t.Evidence(raw,a,d,weights).use(adv.PARAM)
                        assert st.use(z.KNOWN)==z.prev.prev.restore(raw,a,d,z.prev.CONTROL,fast=weights)
                        assert st.use(z.CHECKED)==z.prev.restore(raw,a,d,z.CORE,fast=weights)
                        arms.add(st.branch)
                        for i,v in enumerate(menu):
                            pred=stable(st.use(v),a)
                            assert grid[i].tolist()==encode(pred),(i,v)
                            if i in (0,1,2,1017,26745):assert pred==z.restore(raw,a,d,v,fast=weights)
                            checks+=1
                        cases+=1
        assert cases==140 and checks==3744440
        assert seen=={'left','right','both','none','stop'},seen
        left=t.wid.output
        try:
            a='Экспедиция взяла палатки и припасы. Лодку погрузили на телегу.'
            d='Экспедиция взяла палатки и телегу.'
            raw=[t.ev.span(0,len(a)-1,.67,'entity')]
            x=synthetic_fast(a,d,-3.)
            weights=(x,([(5,18)],'keep',.22))
            assert t.wid.restore(raw,a,d,t.SEED,fast=x)
            assert z.Evidence(raw,a,d,weights).kind=='both'
            t.wid.output=lambda st,param:[]
            state=z.Evidence(raw,a,d,weights)
            assert state.kind=='right' and state.branch==1
            arms.add(state.branch)
            agrid=z.grid(raw,a,d,encode,fast=weights,prepared=state)
            for i,v in enumerate(menu):
                pred=stable(state.use(v),a)
                assert agrid[i].tolist()==encode(pred)
                if i in (0,1,2,1017,26745):assert pred==z.restore(raw,a,d,v,fast=weights)
                if i>=5:
                    k,t0=z.RIGHT[v[1]]
                    u=state.u
                    value=(u,(u+state.p)/2,(u+.22)/2,(state.v3+.22)/2)[k]
                    assert pred==(state.Q if k<0 or value>=t0 else [])
                checks+=1
        finally:
            t.wid.output=left
        assert checks==3771186
        print('anchor',cases+1,checks,sorted(seen),sorted(arms))
        assert arms=={-1,0,1,2},arms
    finally:
        t.context=original
        adv.profiles=extra
        z.prev.inspect=check
if __name__=='__main__':run()
