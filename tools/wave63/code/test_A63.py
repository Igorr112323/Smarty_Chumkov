"""Independent synthetic invariants. No acceptance inputs, no corpus IDs."""
import random, re, math, itertools
from fitA63 import *
rng=random.Random(630042)
def attention():
    n=0
    theta=[rng.uniform(-2,2) for _ in range(10)]
    for ds,ans in [
        ('три древних дома стоят на холме','три древних дома стоят на холме и на холме'),
        ('## 101\n','слова и числа 2,33'),
        ('кот кот спит кот кот кот','кот кот кот кот спит спит'),
        ('Кирпичи кирпичи кирпич','Кирпичи отгружены партиями.'),
        ('...','жук на доске. птица в небе')]:
        cache={}
        d=[runtime._norm(x,cache)[2] for x in runtime._HDR.sub('\n',ds).split()]
        tokens=[runtime._norm(x,cache)[2] for x in ans.split()]
        lm=[x for b in runtime.prepare(ans,ds) for x in b['lm']]
        features=runtime.channels(lm,theta)
        assert len(tokens)==len(features)==len(re.findall(r'\S+',ans))
        for i,h in enumerate(tokens):
            pre=tokens[:i]
            groups=[]
            for source,depth in [(d,0),(d,1),(d,2),(pre,0),(pre,1)]:
                groups.append([source[j] for j in range(depth,len(source))
                               if depth==0 or i>=depth and pre[-depth:]==source[j-depth:j]])
            assert list(lm[i][:5])==list(map(len,groups))
            assert list(lm[i][5:10])==[xs.count(h) for xs in groups]
            weights=[(1.,0,1./65536)]
            for k,xs in enumerate(groups):
                for token in xs:
                    weights.append((math.exp(theta[k]+theta[k+5]/(1+len(xs)))/len(xs),int(k<3),int(token==h)))
            norm=sum(w for w,_,_ in weights)
            q=sum(w*p for w,m,p in weights)/norm
            copy=sum(w*m*p for w,m,p in weights)/norm/q
            z=sum(w*c for w,c,p in weights)/norm
            v=-sum(w/norm*math.log(w/norm) for w,_,_ in weights)
            ent=v/math.log(len(weights)) if len(weights)>1 else 0.
            for calc,exp in zip(features[i],(ent,z,lm[i][-1],-math.log(q),copy)):
                assert math.isclose(calc,exp,rel_tol=1.e-10,abs_tol=1.e-10)
            n+=1
        test=np.asarray(theta)
        fn=problem(lm)
        value,grad=fn(test)
        assert abs(value-.5*(test@test)-sum(f[3] for f in features))<1e-10
        for j in range(10):
            step=np.eye(10)[j]*1e-5
            assert abs((fn(test+step)[0]-fn(test-step)[0])/(2e-5)-grad[j])<1e-7
    print('attention, numerical derivatives',n,flush=True)
def proposals():
    for _ in range(400):
        length=rng.randint(1,14)
        pos=0
        bounds=[]
        for i in range(length):
            h=pos+rng.randint(1,5)
            bounds.append((pos,h,pos*5,h*5-2,rng.random()<.2))
            pos=h
        vals=[rng.randint(0,8)/8 for i in range(length)]
        mask=[x>=.5 and not b[4] for x,b in zip(vals,bounds)]
        regions=runtime.regions(bounds,vals,.5)
        def utility(x):
            a,b=x
            return (sum((vals[k]-.5)*(bounds[k][1]-bounds[k][0]) for k in range(a,b+1)),
                    bounds[b][1]-bounds[a][0],-a)
        allowed=[(i,j) for i in range(length) for j in range(i,length) if mask[i] and mask[j]
                 and not any(x[4] for x in bounds[i:j+1])]
        assert {k for l,h in regions[0] for k in range(l,h+1)}=={k for k,x in enumerate(mask) if x}
        assert all(not any(x[4] for x in bounds[i:j+1]) for groups in regions for i,j in groups)
        if not allowed:
            assert regions==((),(),(),())
        else:
            assert regions[3]==(max(allowed,key=utility),)
            assert regions[1]==(max(regions[0],key=utility),)
    print('intervals',400,flush=True)
def reference_grid():
    a='Шесть уток плавали. Потом они улетели. Тюльпан расцвёл ранней весной.'
    d='Шесть уток плавали. Ранним утром птицы уснули.'
    row=dict(pair_id='unit',model_output=a,document_text=d,spans=[dict(start=19,end=38,type='number')])
    blocks=list(runtime.prepare(a,d))
    vals=[{k:(rng.random(),rng.random(),tuple(rng.random() for u in b['bounds'])) for k in 'ERX'} for b in blocks]
    out=row_grid(table(row),blocks,vals)
    reference={}
    for j,x in enumerate(MENU):
        p=coords(blocks,vals,x)
        if p not in reference:reference[p]=contribution(row,p)
        assert tuple(out[j])==reference[p]
    print('gate, candidates, source evaluator',len(MENU),flush=True)
def selection():
    state=np.random.default_rng(4482)
    for n in range(18):
        x=state.integers(0,320,size=(2,100,25),dtype=np.int32)
        if n%2==0:x*=0
        for k in 'SWM':
            for f in [True,False]:
                assert pick(x,k,f)==pick(x,k,f,fast=False)
    print('rank checked against full rational',108,flush=True)
def streaming():
    a=('Весна. Осень! ' + ' ' .join(['лес']*120)+'\n')*7
    d='Лес растёт у реки. Река впадает в море!'
    blocks=list(runtime.prepare(a,d))
    assert [p for b in blocks for p in b['coords']]==[(m.start(),m.end()-1) for m in re.finditer(r'\S+',a)]
    assert all(r-l<=96 for b in blocks for l,r,_,_,_ in b['bounds'])
    assert max(map(lambda x:len(x['lm']),blocks))<=256
    assert [q[3] for b in blocks for q in b['lm']]==list(range(len(a.split())))
    print('streaming',len(a.split()),flush=True)
if __name__=='__main__':
    attention();proposals();reference_grid();selection();streaming()
    print('PASS',flush=True)

