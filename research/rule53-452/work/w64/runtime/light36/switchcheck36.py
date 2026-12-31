"""Numerical equivalence of the entirety of k=1 on hand-written and random invented inputs."""
from pathlib import Path
import sys,hashlib,random,importlib.util,struct,math,json,subprocess,ast
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import project36 as ge
import project33 as a
from project33 import b
from budget128 import task_limits,local_env
def fixture():
    examples=[
       ('',''),('42 • 3','1,65'),('🎵🚜','мотор едет'),('Кот','Кот Рыжий мех'),
       ('## K-9\n## T-23\r\n🍆 Один старый погрузчик','🍆 Один новый автокар\n № 8.'),
       ('ё Ӗ K abc123def 𝟙к Отправили груз','Театр на проспекте abc123def не закрывается'),
       ('ⒶÀ² ٥б 界 п123 3 л/ч','KKKЁ Ёёё Åй Ё Kлуч № 1'),
       ('## 27\nЗИМОЙ шёл мелкий дождь. Шёл снег.','ЗИМОЙ шёл мелкий дождь. Шёл снег.'),
       ('Лес и лес 🌲 '*83,'Кафе и роща № 9. '*60),('a'*65536,'b'*4096),
       ('АБВГДЕЁЖЗИЙКЛМНОПРСТУФХЦЧШЩЪЫЬЭЮЯ ABCDEFGHIJKLMNOPQRSTUVWXYZ',
       'qwertyuiop фывапролджэ ячсмитьбюё.'),
    ]
    rng=random.Random(571223)
    for i in range(67):
        alpha='бгдшифйЛЁоАбaGKЯx🪐🍒. ,\r\n\tαψ№𝟙𝟚９９２-'
        n1,n2=[rng.randrange(45,450)for _ in range(2)]
        examples.append(tuple(''.join(rng.choices(alpha,k=n)) for n in (n1,n2)))
    return examples
def refs(ground):
    name='control'
    sys.path.insert(0,str(ground.parent))
    spec=importlib.util.spec_from_file_location(name,ground/'__init__.py',submodule_search_locations=[str(ground)])
    mod=importlib.util.module_from_spec(spec)
    sys.modules[name]=mod
    spec.loader.exec_module(mod)
    from control import xgd64,xz64,coding64,xm64
    return xgd64,xz64,coding64,xm64
def tests(q,gd,z,code,xm):
    model=a.active('L33')[0]
    head=model['xz'][1]
    digest=hashlib.sha256()
    counts=dict(examples=0,positions=0,unique=0,values=0,decisions=0,positive=0,activate=0,deactivate=0,edges=0)
    def packed(values):return struct.pack('<%dd'%len(values),*values)
    witness=[]
    for index,(d,text) in enumerate(fixture()):
        expected=code.evidence(d,text)
        got=q.evidence33(d,text,xm.clean_document)
        unroll=got[0]+got[1]
        assert len(unroll)==40 and packed(unroll)==packed(expected[0]+expected[1]),(index,'coding')
        digest.update(packed(unroll))
        witness.append([hashlib.sha256(repr((d,text)).encode()).hexdigest(),unroll,[]])
        counts['examples']+=1
        counts['values']+=40
        for src in (xm.clean_document(d),text):
            raw=q._texts33(src)[0]
            for keys,prefix,gram in q._grams33(raw):
                counts['positions']+=len(keys)
                counts['unique']+=len(gram)
        for g in (-1.,.49,.55,.689,.70,math.nextafter(.70,-1.),math.nextafter(.70,1.),.714,.831,.88,.997,1.7):
            for w in (0.,.125,1./3,.5,.83,1.):
                x=q.vector33(got,g,w)
                assert x==z.vector(1,expected,(),g,w)
                item=z.compute(g,1,w,expected,(),head,True)
                active,possible,s,prior,offset=item
                assert prior==q.prior33(g)
                assert packed(offset)==packed(q._offset33(x,s,head))
                first=gd._take(active,possible,gd._value(item,.25,w)[2],2,0)
                second=z.choose(item,a.RECIPE['L34'])
                assert q._take33(g,offset)==first and q._take34(g,offset)==second
                counts['decisions']+=2
                counts['positive']+=first+second
                counts['activate']+=first and not active
                counts['deactivate']+=(not first and active)+(not second and active)
                counts['values']+=62
                digest.update(packed(x+prior+offset))
                witness[-1][2].append(hashlib.sha256(packed(x+prior+offset)).hexdigest())
    for g in (.55,.72):
        init=g>=.7
        s=-1 if init else 1
        prior=z.prior(g)
        for target in (0.,-.08,.05):
            vary=(target*s-prior[0])/.25
            for x in (math.nextafter(vary,-math.inf),vary,math.nextafter(vary,math.inf)):
                offset=(x,-prior[1]/.25,0.,0.,0.)
                item=(init,True,s,prior,offset)
                assert q._take33(g,offset)==gd._take(init,True,gd._value(item,.25,0.)[2],2,0)
                assert q._take34(g,offset)==z.choose(item,a.RECIPE['L34'])
                counts['edges']+=2
            offset=((target-prior[0])/.85,0.,0.,0.,0.)
            assert q._take34(g,offset)==z.choose((init,True,s,prior,offset),a.RECIPE['L34'])
            counts['edges']+=1
    assert counts['positive'] and counts['activate'] and counts['deactivate']
    return dict(digest=digest.hexdigest(),counts=counts,witness=witness,
           log2=[math.log2(1./(i+.5))for i in range(1,401)],norm=hashlib.sha256(json.dumps([a[2]for a in witness]).encode()).hexdigest())
def main():
    ge.check()
    tag=sys.argv[1]
    if tag=='inner':
        import switch36 as switch33
        print(json.dumps(tests(switch33,*refs(ge.CORE['L36']))))
        return
    usage=task_limits()
    records={}
    for ver,py in b.CPYTHONS.items():
        out=subprocess.run([str(py),'-B','-I','-S','-X','utf8',str(Path(__file__).resolve()),'inner'],env=local_env(HERE/'scratch'),capture_output=True,timeout=300)
        if out.returncode or out.stderr:raise RuntimeError(out.stderr.decode('utf8','replace')[-1500:])
        records[ver]=json.loads(out.stdout)
        print(ver,records[ver]['digest'],records[ver]['counts'],flush=True)
    wx,wy=[q.pop('witness')for q in records.values()]
    comp=[]
    for j,(ax,ay) in enumerate(zip(wx,wy)):
        if ax!=ay:
            comp.append((j,ax[0]==ay[0],[(k,x,y)for k,(x,y) in enumerate(zip(ax[1],ay[1]))if x!=y][:3],sum(x!=y for x,y in zip(ax[2],ay[2]))))
    print('DIFF',len(comp),comp[:3])
    a0,a1=[q.pop('log2')for q in records.values()]
    samples=[(i,x,y)for i,(x,y)in enumerate(zip(a0,a1),1)if x!=y]
    print('math.log2',len(samples),samples[:3])
    assert all(v[1] and not v[3]for v in comp)
    assert len({q['norm']for q in records.values()})==1
    for q in records.values():
        q['same_raw_cross_abi']=not bool(comp)
        q['source_vs_adapted_exact_on_native_abi']=True
        q['cross_abi_mismatch_cases_before_vector']=len(comp)
        q['log2_example_interpreter_differences']=dict(n=len(samples),first=samples[:3])
        q['max_abs_unrounded_code_difference']=max(abs(x-y)for ax,ay in zip(wx,wy)for x,y in zip(ax[1],ay[1]))
        q['cross_abi_exact_integers_logits_and_decisions']=True
        print('cross',q['norm'],q['max_abs_unrounded_code_difference'])
    b.write(HERE/tag/'coding.json',b.receipt(dict(plan=a.PLAN,records=records,job=usage(),
          helper=b.shafile(HERE/'switch36.py'),test=b.shafile(Path(__file__).resolve()))))
if __name__=='__main__':main()
