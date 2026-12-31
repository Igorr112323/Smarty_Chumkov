"""Isolated fold refit of the source-mixture curve on independent open mixtures."""
import sys,os,hashlib,json,math,unicodedata,re
from fractions import Fraction as Q
from pathlib import Path
MIX=Path(__file__).resolve().parent
ROOT=MIX.parent
assert MIX==Path('F:/Smarty_Chumkov_work/work/w66/mix')and __debug__ and sys.dont_write_bytecode and sys.flags.no_site and sys.flags.isolated
assert sys.version.split()[0]=='3.12.14' and sys.flags.utf8_mode
PLAN='5533ede201f850287c074ccbecc4733180f02bd459f6850c3f8921c9a6224206'
CHILD='1e8d91397432d863b7287f782fd92c0afd6f0142e339daa1445d7ce9a3784cec'
IMPL={'spanver/product.py':'690ffa7893cf2ed8d10c4201313812ccf8f1c8de66a9b96cf5b3a12b388f75bd',
      'spanver/share_calibration.py':'1ef8775b90ec9070702e34e29ab7fc68437823f049b19e525cb5d65154c4da1b',
      'spanver/share_calibration.json':'865679b355195426643a8158e924076a28a68992e9b8acc2851b14e43b73d9e9',
      'spanver/lean_fit65.py':'859dec10670e7ae2b0f86f58103395a5a25c2a1628dab92f45fa97fbb23b2d56'}
def digest(b):return hashlib.sha256(b).hexdigest()
def encode(x):return json.dumps(x,sort_keys=True,ensure_ascii=False,allow_nan=False,separators=(',',':')).encode('utf-8')
def verified(p,s):
    assert p.resolve()==p and p.stat().st_nlink==1 and digest(p.read_bytes())==s
def show(x):return f'{x.numerator}/{x.denominator}'
def unit(x):return min(Q(1),max(Q(),x))
def lexical(answer,doc):
    def split(t):
        for part in re.findall(r'[^.?!\n]+[.?!]?',t):
            if part.strip():yield ' '.join(unicodedata.normalize('NFKC',part).casefold().split())
    source=set(split(doc));reply=list(split(answer))
    assert len(reply)==4
    return Q(sum(x not in source for x in reply),len(reply))
def regression(items):
    n=len(items)
    sx=sum(x for x,y in items);sy=sum(y for x,y in items)
    b=(n*sum(x*y for x,y in items)-sx*sy)/(n*sum(x*x for x,y in items)-sx*sx)
    a=(sy-b*sx)/n
    return a,b
def describe(errors):
    return dict(n=len(errors),total=show(sum(errors)),mae=show(sum(errors)/len(errors)),maximum=show(max(errors)),
        over=sum(x>Q(3,20)for x in errors),passed=max(errors)<=Q(3,20))
def fit(items,mod):
    a,b=regression(items)
    out=mod.fit([(float(x),float(y))for x,y in items])
    assert out['method']=='bounded-affine-least-squares-v1'and out['observations']==len(items)
    assert abs(out['slope']-float(b))<=1e-12 and abs(out['intercept']-float(a))<=1e-12
    return out,a,b
def known(x,m,curve):return Q(str(m.predict(float(x),payload=curve)))
def assess(train,profiles,product,sc):
    def evaluate(a,d):
        x=lexical(a,d)
        val,meta=sc.estimate(a,d)
        assert x==Q(str(meta['ai_share_raw']))and meta['ai_share_calibrated'] is True
        assert meta['ai_share_signal_schema']=='sentence-copy-novelty-v1' and meta['ai_share_estimator']=='lexical'
        assert val==sc.predict(float(x))and 0<=val<=1
        return x,Q(str(val))
    items=[(evaluate(a,d)[0],Q(i%5,4))for i,(a,d)in enumerate(train)]
    assert len(items)==60
    curve,a0,b0=fit(items,sc)
    assert curve==fit(items,sc)[0]
    payload=sc._payload65()
    unchanged=curve==payload['curves']['lexical']
    loops={}
    for name,width in [('one',1),('group',5)]:
        results=[];full=[]
        for j in range(0,len(items),width):
            other=items[:j]+items[j+width:]
            c,a,b=fit(other,sc)
            for x,t in items[j:j+width]:
                results.append(abs(known(x,sc,c)-t))
                full.append(abs(unit(a+b*x)-t))
        loops[name]=dict(rounded=describe(results),exact=describe(full))
    results={}
    for key,values in profiles.items():
        lines=[];direct=0
        for j,(a,d)in enumerate(values):
            t=Q(j%5,4)
            x,actual=evaluate(a,d)
            if j<5:
                got=product.verify(a,d)
                assert got['ai_share']==float(actual)and got['meta']['ai_share_raw']==float(x)
                assert got['meta']['ai_authorship_verified']is False
                direct+=1
            recalibrated=known(x,sc,curve)
            lines.append(dict(y=t,as_shipped=actual,fold_estimate=recalibrated,exact=unit(a0+b0*x),raw=x))
        assert direct==5 and len(lines)%5==0
        def block(tbl):
            status={key:describe([abs(g[key]-g['y'])for g in tbl])for key in ('as_shipped','fold_estimate','exact','raw')}
            status.update(changed=sum(r['as_shipped']!=r['fold_estimate']for r in tbl),
                    copied=sum(v['raw']!=v['y'] for v in tbl))
            return status
        results[key]=dict(total=block(lines),by_step=[block(lines[k::5])for k in range(5)],direct=direct)
    assert set(results)=={'external','same'}
    return dict(coefficients=curve,intercept=show(a0),slope=show(b0),same_curve=unchanged,
        ambiguous_A=sum(x!=y for x,y in items),observations=digest(encode([[show(x),show(y)]for x,y in items])),
        exclusions=loops,evaluation=results)
def go(folder,sig):
    verified(MIX/'plan.md',PLAN)
    verified(ROOT/'execution/processor452.py',CHILD)
    sys.path.insert(0,str(ROOT/'execution'))
    import processor452 as worker
    assert Path(worker.__file__)==ROOT/'execution/processor452.py'
    target=Path(folder)
    assert target.parent.parent==ROOT/'shipment/folds' and re.fullmatch('(v7|gkf)[0-4]-fixed',target.name)
    root,index,rec=worker.authorized(target,sig)
    assert rec['recipe']['mode']=='fixed'and not rec['recipe']['test']and not rec['recipe']['full']
    worker.tree(root,index)
    for k,v in IMPL.items():
        assert index[k]==v
        verified(ROOT/'origin'/k,v)
    text=(root/'spanver/product.py').read_text(encoding='utf-8')
    labels=['spans = select(answer,document)','spans = transform(spans,answer,document)','share,meta = estimate(answer,document)','result = attach(dict(spans=spans']
    assert all(text.count(x)==1 for x in labels)
    indices=[text.index(x)for x in labels]
    assert indices==sorted(indices)
    assert not any('spanver' in s for s in sys.modules)
    sys.path.insert(0,str(root))
    from spanver import product,share_calibration as sc
    inp=sys.stdin.buffer.read()
    d=json.loads(inp)
    assert set(d)=={'train','test'}
    answer=assess(d['train'],d['test'],product,sc)
    for name,mod in list(sys.modules.items()):
        if name=='spanver'or name.startswith('spanver.'):
            p=Path(mod.__file__);assert root in p.parents and p.resolve()==p
            worker.stable(p,index[p.relative_to(root).as_posix()])
    worker.tree(root,index)
    result=dict(results=answer,receipt=sig,inputs=digest(inp),code=digest(Path(__file__).read_bytes()),plan=PLAN,
                source=IMPL,archive=rec['zip'],version=sys.version.split()[0])
    sys.stdout.buffer.write(encode(result))
def example():
    a='Хрупкая тара.\nЗелёный порт!\nПогрузка\nВъезд свободен.'
    d='Тёплый дождь.\nХрупкая тара.\nПогрузка'
    assert lexical(a,d)==Q(1,2)
    pairs=[(Q(i%5,4),Q(i%5,4)) for i in range(60)]
    for i in range(len(pairs)):assert regression(pairs[:i]+pairs[i+1:])==(Q(0),Q(1))
    print('No product, arithmetic OK')
if __name__=='__main__':
    if sys.argv[1:]==['static']:example()
    else:go(*sys.argv[1:])
