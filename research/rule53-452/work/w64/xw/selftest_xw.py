"""Synthetic stand-alone checks. Does not import data64, flow64 or any fitted state."""
from pathlib import Path
import sys,math,json,hashlib,re
D=Path(__file__).resolve().parent
if not __debug__ or not sys.flags.isolated or not sys.flags.no_site or not sys.dont_write_bytecode:
    raise RuntimeError('Use isolated Python with -I -B -S')
sys.path.insert(0,str(D/'transport'))
from spanver import xw64 as r
from spanver import motifs64 as m
assert Path(r.__file__).resolve()==D/'transport/spanver/xw64.py'

def summary(doc,a):
    p=r.prep64(doc,a)
    return r.describe64(doc,a,p)

def toy():
    def head(c):return [[],[],[c]]
    probs={k:[[(j*(q+1)*17+h*11)%997-498 for j in range(c*v)]
            for h,(c,v,b) in enumerate(m.LAYOUT)] for q,k in enumerate(m.TASKS)}
    return dict(theta=[0.]*10,conditional=[[.02]*10,[-.01]*10],
        heads={k:head((i-1)*.1) for i,k in enumerate(('E','H','R'))},
        whole=head(-.3),hist=((0,1,.15),(4,8,.30),(7,11,.30),(11,12,.25)),
        forest={'W':(-.2,[])},laws=probs,xw={k:head(.2*(i-1)) for i,k in enumerate('ABJHW')})

def test():
    doc='В комнате рос клевер. Потом за окном запел дрозд.'
    text='Клевер вырос в комнате. Снаружи запел дрозд, а дерево распустилось.'
    assert summary(doc,text)==summary('## 3838\n'+doc,text)==summary('## demo-294781\r\n'+doc,text)
    assert summary('Он насчитал 197 чашек.','Вчера 192 чашки.')==summary('Он насчитал 885 чашек.','Вчера 467 чашки.')
    assert summary('Груши лежали в ящике.','Груши есть.')==summary('Сливы лежали в ящике.','Сливы есть.')
    cases=[(doc,text),(doc,'В комнате рос красивый тюльпан. А на дворе цвёл клевер!'),
           ('Сцена пуста, занавес поднят.','Вечером город замер. Кто-то играл на скрипке.\nДвижение на мосту почти прекратилось.')]
    model=toy();seen=0
    assert len(r.BASES)*len(r.GATES)*len(r.BORDERS)*len(r.MODES)==8976
    dig=hashlib.sha256()
    for d,a in cases:
        storage=r.prep64(d,a);stories=r.describe64(d,a,storage)
        assert len(stories)==1
        for ev in stories[0][0]:
            assert all(0<=v<c*t for v,(c,t,_) in zip(ev,m.LAYOUT,strict=True))
        pair,e=storage[0][0]
        sample=r.xm.sample64(a,pair,e,model)
        assert sample==r.sample_channels(a,pair,e,model)[0]
        profiles,op=r.generate64(a,storage,stories,model)
        features,obs=r.text_features(sample,stories[0],model)
        assert [len(features[k]) for k in ('A','B','J','W')]==[24,28,62,37]
        assert all(type(x)==int for col in features.values() for x in col)
        for base in r.BASES:
            for mode in range(len(r.MODES)):
                for cut in (-100.,.70,100.):
                    for border in r.BORDERS:
                        recipe=(base,mode,cut,border)
                        active=r.active_model(model,recipe)
                        check=r.xm.sem_apply(r.one64(sample,stories[0],active),op)
                        assert check==r.decide64(profiles,op,recipe)
                        dig.update(repr(check).encode())
                        seen+=1
        for j in r.BORDERS:
            recipe=(15,j,.70,j)
            compact=r.active_model(model,recipe)
            got=r.infer64(d,a,compact)
            with_extra,f=r.infer_features64(d,a,compact)
            assert got==with_extra==r.decide64(profiles,op,recipe)
            assert len(f)==len(a.split()) and all(len(z)==5 and all(math.isfinite(x) for x in z) for z in f)
    for d,a in [('',text),(doc,''),('', ' '),('Зерно.','\n'.join(['Пароход в озере.']*101))]:
        compact=r.active_model(model,(12,13,.68,10))
        out,f=r.infer_features64(d,a,compact)
        assert out==r.infer64(d,a,compact)
        assert len(f)==len(re.findall(r'\S+',a))
        assert all(0<=x<=y<len(a) for x,y in out)
    for d,a in [(doc,'q'*4097),('d'*65537,text)]:
        try:r.infer64(d,a,compact)
        except ValueError as ex:assert 'Q-18651' in str(ex)
        else:raise AssertionError('Missing long-route indication')
    assert seen==4752
    print('Synthetic XW checks',sys.version.split()[0],seen,'calls, digest',dig.hexdigest())
if __name__=='__main__':test()
