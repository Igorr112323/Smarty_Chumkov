"""Synthetic verification of the statistical code, decisions, active weights and information boundaries."""
from pathlib import Path
import sys,math,hashlib,itertools
if not __debug__ or not sys.flags.isolated or not sys.flags.no_site or not sys.dont_write_bytecode:
    raise RuntimeError('Use isolated Python with -I -B -S')
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D/'transport'))
from spanver import xz64 as r
from spanver import coding64 as cd
assert Path(r.__file__).resolve()==D/'transport/spanver/xz64.py'

def naive(src,tgt,online=False):
    raw=cd._PREFIX+tgt
    losses=[[],[],[],[]]
    for i,symbol in enumerate(tgt):
        donor=tgt[:i] if online else src
        data=cd._PREFIX+donor
        prob=(sum(ch==symbol for ch in donor)+.5)/(len(donor)+.5*59)
        losses[0].append(-math.log2(prob))
        for j,(size,alpha) in enumerate(((2,6.),(5,3.),(9,1.5)),1):
            query=raw[9+i-size:10+i]
            hits=0;seen=0
            for k in range(len(donor)):
                u=data[9+k-size:10+k]
                hits+=u==query
                seen+=u[:-1]==query[:-1]
            prob=(hits+alpha*prob)/(seen+alpha)
            losses[j].append(-math.log2(prob))
    return tuple(math.fsum(v)/len(v) for v in losses)

def check_coding():
    for a,b in [('Мята и роза, и снова мята.','Роза и мята, а рядом дуб.'),
                ('Я я я','я'),('ABCAaaaaA','Аbca'),('а','а а а а')]:
        src=cd.texts(cd.words(a));target=cd.texts(cd.words(b))
        direct=cd._transfer(src,target[0])[0]
        test=naive(src[0],target[0])
        alt=naive(src[1],target[0])
        assert max(abs(u-v) for u,v in zip(test,direct[:4]))<1.e-12
        assert max(abs(alt[i]-test[i]-direct[i+3]) for i in (1,2,3))<1.e-12
        assert max(abs(u-v) for u,v in zip(cd._self(target[0])[0],naive(b'',target[0],True)))<1.e-12
    doc='Под сосной было сухо. Потом начиналась тропа.'
    ans='Тропа огибала сосну и уходила к реке.'
    assert cd.evidence(doc,ans)==cd.evidence('## 927\n'+doc,ans)==cd.evidence('## Test-523\n'+doc,ans)
    assert cd.evidence('Шум 38 дерева.','Поют 486 птиц.')==cd.evidence('Шум 500 дерева.','Поют 91345 птиц.')
    assert cd.evidence('',ans)==((0.,)*16,(0.,)*24)

def toy(record):
    def head(c):return [[],[],[c]]
    law=[[((j+11)*17+h*13)%643-321 for j in range(c*v)] for h,(c,v,b) in enumerate(r.mf.LAYOUT)]
    def switch(n):
        vec=lambda s:[[(j%7-3)*s*.003/(h+1) for j in range(n+1)] for h in range(5)]
        return ([0.]*n,[1./4096.]*n,vec(1),vec(-1))
    rank=[.2]*len(record[1][0])
    n=len(r.xx.design(record,rank)[0])
    ln=([0.]*n,[1.]*n,[.02]*n)
    loc=(rank,(ln,ln))
    return dict(theta=[0.]*10,conditional=[[.02]*10,[-.01]*10],
        heads={k:head((i-1)*.1) for i,k in enumerate(('E','H','R'))},
        whole=head(-.3),hist=((0,1,.15),(4,8,.30),(7,11,.30),(11,12,.25)),
        forest={'W':(-.2,[])},law=law,xz=[switch(n) for n in (22,52,66,52,14)],locator=(loc,loc))

def main():
    check_coding()
    menu=r.menu64();n=0;h=hashlib.sha256()
    assert len(menu)==len(set(menu))==8106 and r.SPEED in menu
    cases=[('В комнате рос клевер. За окном запел дрозд.','Клевер вырос в комнате. Во дворе запел дрозд, а дерево распустилось.'),
           ('Сцена пуста, занавес поднят.','Вечером город замер. Кто-то играл на скрипке.\nДвижение на мосту почти прекратилось.'),
           ('Чай и мята.','У дороги зацвёл клевер.'),
           ('Книга на полке.','Книга на полке.')]
    for doc,answer in cases:
        storage=r.prep64(doc,answer)
        stories,coding=r.describe64(doc,answer,storage)
        blocks,op,records=storage
        model=toy(records[0])
        pair,ev=blocks[0]
        sample=r.xm.sample64(answer,pair,ev,model)
        assert sample==r.sample_channels(answer,pair,ev,model)[0]
        profiles,_=r.generate64(answer,storage,(stories,coding),model)
        old,old_op=r.xx.generate64(answer,storage,model)
        assert r.xx.decide64(old,old_op,r.XX_RECIPE)==r.decide64(profiles,op,menu[3])
        for z in range(3):
            assert r.xx.decide64(old,old_op,(z,-1,0,0,0,0,0))==r.decide64(profiles,op,menu[z])
        features=r.text_features(sample,stories[0],coding,op,model)
        assert [len(t) for t in features]==[22,52,66,52,14] and all(type(v)==int for t in features for v in t)
        for j in range(6,len(menu),2):
            xp=r.decide64(profiles,op,menu[j])
            xx=r.decide64(profiles,op,menu[j+1])
            assert bool(xp)==bool(xx)
            h.update(repr((xp,xx)).encode());n+=1
        for recipe in menu[:6]+[r.SPEED]+menu[6::173]:
            active=r.active_model(model,recipe)
            result=r.decide64(profiles,op,recipe)
            scalar=r.one64(sample,pair[0]['coords'],stories[0],coding,op,records[0],active)
            assert r.xm.sem_apply(scalar,op)==result
            assert r.infer64(doc,answer,active)==result
            same,channels=r.infer_features64(doc,answer,active)
            assert same==result and len(channels)==len(answer.split())
            assert all(len(z)==5 and all(math.isfinite(u) for u in z) for z in channels)
    sample=r.active_model(model,r.SPEED)
    for doc,answer in [('',cases[0][1]),(cases[0][0],' '),('Листья.','\n'.join(['Текст на бумаге.']*100))]:
        out,v=r.infer_features64(doc,answer,sample)
        assert out==r.infer64(doc,answer,sample) and len(v)==len(answer.split())
    for doc,answer in [('','a'*4097),('a'*65537,'t')]:
        try:r.infer64(doc,answer,sample)
        except ValueError as e:assert 'Q-18651' in str(e)
        else:raise AssertionError('No long-route signal')
    assert n==16200
    print('XZ synthetic',sys.version.split()[0],n,'XP and XX availability comparisons',h.hexdigest())
if __name__=='__main__':main()
