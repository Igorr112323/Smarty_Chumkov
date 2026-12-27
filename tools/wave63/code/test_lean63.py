"""Cross-implementation equivalence test covering all 551 open training pairs."""
from common63 import *
import ground63 as base,lean63,monotone63 as c,density63 as f
from profile63 import make
def run():
    assert plan('engineering')=='9da7c28efb6e4efc7e5d7da4ffc1307ff91a9cea1a15396fea0ead0b2f7c1841'
    g,v,t,p=registry()
    theta=read(RUN/'A/training.json')['training']['v70']['theta']
    cli=[('7','7'),('микро','## 193\n'),('Договор истёк. Выплаты не согласованы.','Договор истёк. Выплаты согласованы.'),
         ('а'*30000,'я'*24000),('План. В зале №5 спят коты. Вчера','## 43\nЦены на нефть.\r\nПлан. В зале №5 спят коты.\n')]
    cli.extend((make(n,2),make(m,0)) for n,m in [(960,1024),(1024,5200),(12000,4500),(45000,7000),(1200,44000),(210000,210000)])
    cases=[(r['model_output'],r['document_text']) for r in g]+cli
    report=dict(utc=now(),tr=len(g),artificial=len(cli),tokens=0,blocks=0,numerical_differences=0,
                input_sha=sha(CODE/'lean63.py'),test=sha(Path(__file__)),python=sys.version.split()[0])
    h=hashlib.sha256()
    for a,d in cases:
        nt=0
        for original,(new,rows) in zip(base.prepare(a,d),lean63.prepare(a,d),strict=True):
            assert all(new[k]==original[k] for k in new)
            data,old=f.data(a,original,theta)
            replay,ch=lean63.data(a,new,rows,theta)
            assert ch==old and data==replay
            assert c.design(a,original,ch,True)==lean63.design(a,new,ch,rows,True)
            for name in ['C','F']:
                lockdoc=read(RUN/name/'lock.json')
                for key in lockdoc['frozen']:
                    recipe=lockdoc['definitions'][str(key)]
                    if name=='F':assert f.decide(replay,recipe)==f.decide(data,recipe)
            assert all(len(row)==5 and all(math.isfinite(x) for x in row) for row in ch)
            h.update(jbytes((data,ch)))
            nt+=len(old)
            report['blocks']+=1
        assert nt==len(a.split())
        report['tokens']+=nt
    report['values_sha']=h.hexdigest()
    lock(RUN/'engineering/lean-test.json',report)
    print(report,flush=True)
if __name__=='__main__':run()
