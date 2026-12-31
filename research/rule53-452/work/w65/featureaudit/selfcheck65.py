"""Only local arithmetic and in-memory toys. Never imports a packaged product or other tests."""
from contextlib import contextmanager
from math import log,exp,isclose
from pathlib import Path
import re
import sys
import io
import json
import zipfile

HOME=Path(__file__).resolve().parent
sys.path.insert(0,str(HOME))
import reference65 as r
import audit_features65 as cli
sys.path.pop(0)
from reference65 import require as check

# Independent test double. Regex segmentation and closed-form grouping,
# contrasted with character positions, normalized probabilities and dot products.
RX=re.compile(r'\d+(?:[.,]\d+)?|[a-zа-яё]+',re.I)
HEAD=re.compile('^##[ \t][^\n]*\n',re.M)


def prep(d):
    return RX.findall(HEAD.sub('',d).casefold().replace('ё','е'))


def mean(features):
    return [sum(f[i] for f in features)/len(features) if features else 0. for i in range(5)]


def toy(a,d):
    docs=prep(d)
    roots=list(map(r.basis,docs))
    pairs=list(zip(roots,roots[1:]))
    previous=None

    def row(w,s,paired):
        groups=(docs.count(w),roots.count(s),sum(root[:4]==s[:4] for root in roots))
        p,q,z=groups
        weights=[count*exp(score) for count,score in
                 zip((p,q-p,z-q,len(docs)-z,1),(9,6,3,0,6),strict=True)]
        total=sum(weights)
        h=log(total)-sum(x*y for x,y in zip((9,6,3,0,6),weights,strict=True))/total
        return h,1-weights[-1]/total,sum(int(v>0) for v in groups)/3,int(not q),int(paired)

    absent=row(None,'_',False)
    details=[]
    by_token=[]
    for part in re.finditer(r'\S+',a):
        vecs=[]
        for m in RX.finditer(part.group()):
            w=m.group().casefold().replace('ё','е')
            s=r.basis(w)
            vector=row(w,s,(previous,s) in pairs)
            details.append((part.start()+m.start(),vector,len(w),w[0].isdigit(),m.group()[0].isupper()))
            previous=s
            vecs.append(vector)
        by_token.append((part.start(),part.end()-1,mean(vecs) if vecs else absent))
    return len(docs),details,by_token


class Fixture:
    SCHEMA=r.SCHEMA
    FEATURE_NAMES=r.NAMES

    def __init__(self):
        self.frame=None

    def iter_words(self,a,d):
        return iter(toy(a,d)[1])

    def iter_tokens(self,a,d):
        return iter(toy(a,d)[2])

    def summary(self,a,d):
        items=list(self.iter_tokens(a,d))
        return dict(tokens=len(items),token_feature_means=mean([x[2] for x in items]),
                    token_feature_schema=self.SCHEMA)

    @contextmanager
    def alignment_scope(self,a,d):
        self.frame=[a,d,None]
        try:
            yield
        finally:
            self.frame=None

    def _bound65(self,a,d):
        return self.frame if self.frame and self.frame[0] is a and self.frame[1] is d else None

    def _aligned65(self,a,d,align):
        if self.frame[2] is None:
            self.frame[2]=align(a,d)
        return self.frame[2]

    def align(self,a,d):
        return toy(a,d)[:2]

    def verify(self,a,d,*,backend):
        check(bool(a.strip() and d.strip()),'public.whitespace')
        return dict(meta=dict(backend=backend,rule_variant='test-double',
             answer_len=len(a),doc_len=len(d),offsets='unicode-zero-based-inclusive',**self.summary(a,d)))


def anchors():
    check([r.basis(x) for x in ('годы','множествами','люди','время','млн','кг','две','лет','лето')]==
          ['год','множеств','люд','врем','1000000','килограмм','2','год','лето'],'stem')
    check(list(r.tokens(' 🧷а\tb\u202fx_y\r\n'))==[(1,2),(4,4),(6,8)],'positions')
    check(list(r.words('a4.2.5.Жё/١,٠ ₇'))==[(0,'a'),(1,'4.2'),(5,'5'),(7,'Жё'),(10,'١,٠')],'words')
    check(r.plain_document('## А\r\n##\tБ\n## без LF')=='## без lf','header')
    check(r.attention([])==(0.,0.) and r.attention([6])==(log(2),.5),'outside')
    check(isclose(r.attention([9])[1],1/(1+exp(-3)),abs_tol=1e-15,rel_tol=0),'logit9')
    check(isclose(r.attention([0,0])[1],2/(2+exp(6)),abs_tol=1e-15,rel_tol=0),'logit0')
    check(isclose(r.attention([3])[1],1/(1+exp(3)),abs_tol=1e-15,rel_tol=0),'logit3')
    q=r.coordinates('сфера')
    check([r.cosine(q,r.coordinates(word)) for word in ('сфера','сферой','сферометр','гном')]==
          [1.,2/3,1/3,0.],'cosine')
    count,lex,toks,means,_=r.reference('а ☼ b/c', 'а b c')
    check(count==3 and [item[1][-1] for item in lex]==[0,1,1] and
          [item[2][-1] for item in toks]==[0,0,1] and means[-1]==1/3,'carry')
    count,lex,toks,means,_=r.reference('а/b c', 'а b c')
    check(toks[0][2][-1]==.5 and means[-1]==.75,'two-means')
    check(r.reference('ı İ!','')[1][1][2]==2 and r.reference('ı İ!','')[2][1][:2]==(2,3),
          'unicode-normalized')
    check(r.reference('a §','')[3]==(0.,0.,0.,1.,0.),'emptysource')
    check(r.reference('','скоба')[3]==(0.,)*5,'emptyanswer')
    return 14


def rejects(fn,*args,expected=None):
    try:
        fn(*args)
    except (r.Mismatch,ValueError) as exc:
        if expected:
            check(str(exc)==expected,'wrong-rejection')
        return 1
    raise AssertionError('accepted-tampering')


def negatives():
    c=r.Compare()
    tests=0
    zero=(0.,)*5
    c.vector('eps',zero,(r.EPS,0,0,0,0))
    for j,name in enumerate(r.NAMES):
        v=list(zero)
        v[j]=2*r.EPS
        tests+=rejects(c.vector,'port',zero,v,expected='feature.'+name)
    for v in (float('inf'),float('nan'),True):
        tests+=rejects(c.vector,'port',zero,[0,0,0,0,v],expected='feature.finite')
    tests+=rejects(c.vector,'port',zero,[0]*4,expected='feature.shape')
    k,w,t,m,_=r.reference('a/b ♧ c','a b c')
    tests+=rejects(c.whitespace,'tok',t,t[::-1],expected='token.coordinate')
    tests+=rejects(c.whitespace,'tok',t,t[:-1],expected='token.count')
    tests+=rejects(c.whitespace,'tok',t,[(0,3,t[0][2]),*t[1:]],expected='token.coordinate')
    tests+=rejects(c.lexical,'lex',w,[(0,w[0][1],2,False,False),*w[1:]],expected='word.metadata')
    tests+=rejects(c.lexical,'lex',w,w[1:],expected='word.count')
    meta=dict(token_feature_schema=r.SCHEMA,tokens=len(t),token_feature_means=list(m))
    tests+=rejects(c.summary,'summ',m,len(t),dict(meta,tokens=4),expected='summary.schema')
    tests+=rejects(c.summary,'summ',m,len(t),dict(meta,token_feature_schema='x'),expected='summary.schema')
    meta['token_feature_means'][-1]+=0.001
    tests+=rejects(c.summary,'summ',m,len(t),meta,expected='feature.paired')
    class Changed(Fixture):
        def align(self,a,d):
            n,x=super().align(a,d)
            return n+1,x
    class Uncached(Fixture):
        def _aligned65(self,a,d,align):
            return align(a,d)
    for fake,why in ((Changed(),'word.document_count'),(Uncached(),'cache.reuse'),
                     (Fixture(),'api.identity')):
        variant='test-double' if why!='api.identity' else 'wrong'
        tests+=rejects(r.exercise,fake,fake,fake.verify,variant,expected=why)
    return tests


# This is a non-executable syntax fixture. Only ast.parse ever sees its body.
TEXT=b"""def verify(answer,document):
 if backend == 'compact':
  from .feat65 import summary
  with alignment_scope(answer,document):
   select()
   transform()
   estimate()
   route()
   attach()
   result['meta'].update(summary(answer,document))
"""


def fixture_bytes(*,unsafe=False,stale=False):
    content={n:b'# no code' for n in cli.CORE.union(cli.LINKS.values())}
    content.update({'README.txt':b'fixture','spanver/product.py':TEXT,
                    'spanver/a/b.py':b'# note','spanver/empty.zlib':b''})
    if unsafe:
        content['spanver/../x.py']=b''
    content.pop('SHA256SUMS.txt')
    content['SHA256SUMS.txt']=b''.join((cli.digest(b)+'  '+name+'\n').encode()
        for name,b in sorted(content.items()) if not stale or name!='README.txt')
    stream=io.BytesIO()
    with zipfile.ZipFile(stream,'w') as z:
        for n,b in sorted(content.items()):
            z.writestr(zipfile.ZipInfo(n),b,compress_type=zipfile.ZIP_DEFLATED)
    blob=stream.getvalue()
    pins={n:cli.digest(b) for n,b in content.items()}
    members=r.encode(pins)
    receipt=r.encode(dict(zip=cli.digest(blob),zip_ok=True,bytes=len(blob),margin=600000-len(blob),
        members=cli.digest(members),files=len(pins),mode='test',
        recipe=dict(fold='full',method='rule53-test',route='test'),
        **{k:pins[n] for k,n in cli.LINKS.items()}))
    return (blob,receipt,members,cli.digest(blob),cli.digest(receipt))


def container():
    check(cli.tag_ok('example-1a') and not any(map(cli.tag_ok,
        ('','nul','COM1','./x','../x','A:','a/b','a.b','a b',r'a\b'))),'path')
    check(cli.inspect_verify(TEXT)['summary_import']=='feat65','layout1')
    check(cli.inspect_verify(TEXT.replace(b'feat65',b'evidence34'))['summary_import']=='evidence34','layout2')
    tests=rejects(cli.inspect_verify,TEXT.replace(b'route()',b'estimate()'),expected='verify-order')
    tests+=rejects(cli.inspect_verify,TEXT.replace(b"'meta'",b"'answer'"),expected='verify-summary')
    data=fixture_bytes()
    files,method,info=cli.unpack(*data)
    check(method=='rule53-test' and info['files']==len(files),'toy-receipt')
    blob,receipt,members,hz,hr=data
    for i in range(3):
        bad=list(data)
        bad[i]+=b' '
        tests+=rejects(cli.unpack,*bad,expected='external-sha' if i<2 else 'receipt')
    tests+=rejects(cli.unpack,*fixture_bytes(unsafe=True),expected='members')
    tests+=rejects(cli.unpack,*fixture_bytes(stale=True),expected='manifest-map')
    original=json.loads(receipt)
    for key,v,reason in (('code','0'*64,'members'),('files',0,'members'),
            ('zip_ok',False,'receipt'),('bytes',0,'receipt'),('margin',0,'receipt'),
            ('recipe',dict(original['recipe'],fold='part'),'recipe')):
        changed=r.encode(dict(original,**{key:v}))
        tests+=rejects(cli.unpack,blob,changed,members,hz,cli.digest(changed),expected=reason)
    tests+=rejects(cli.obj,b'{"a":1,"a":2}',expected='duplicate-key')
    return tests


def main():
    check(HOME==cli.EXPECTED==Path.cwd() and sys.flags.isolated and sys.flags.no_site and
          sys.flags.dont_write_bytecode and sys.flags.utf8_mode,'context')
    seal=(HOME/'controller.json').read_bytes()
    facts=cli.obj(seal)
    check(facts['registration']==cli.REGISTRATION==cli.digest((HOME/'registration.json').read_bytes()),
          'registration')
    check(set(facts['files'])=={'audit_features65.py','reference65.py','selfcheck65.py'} and all(
          cli.digest((HOME/f).read_bytes())==h for f,h in facts['files'].items()),'controller')
    with cli.offline(HOME):
        positive=anchors()
        negative=negatives()
        transport=container()
        fake=Fixture()
        summary=r.exercise(fake,fake,fake.verify,'test-double')
        check(not any(m=='spanver' or m.startswith('spanver.') for m in sys.modules),'forbidden')
    print(r.encode(dict(status='PASS',mode='synthetic-in-memory-only',
           controller=cli.digest(seal),python='.'.join(map(str,sys.version_info[:3])),
           manual_checks=positive,arithmetic_mutations_rejected=negative,
           packaging_mutations_rejected=transport,comparison=summary)).decode())


if __name__=='__main__':
    main()
