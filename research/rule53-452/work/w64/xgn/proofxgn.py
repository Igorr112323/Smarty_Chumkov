"""Check the leave-one-value-out calculation against a direct exhaustive reference."""
import itertools,json,sys,math
from pathlib import Path
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D/'core'))
assert sys.flags.no_site and sys.flags.isolated and sys.dont_write_bytecode and __debug__
from spanver import slot64 as s

def reference(seq,refs):
    roots={w[1] for w in seq}
    counts={x:sum(x in t for t,_ in refs) for x in roots}
    mass={x:(4 if n<2 else 2 if n<=4 else 1) for x,n in counts.items()}
    present=sum(v for x,v in mass.items() if counts[x])
    peak=max([0]+[sum(mass[x] for x in roots if x in form) for form,_ in refs])
    fracture=(present-peak)/(4+sum(mass.values()))
    out=[]
    for pos,key,sign,group in seq:
        bag=roots-{key}
        den=4+sum(mass[t] for t in bag)
        b=h=y=l=m=p=0
        for values,classes in refs:
            overlap=sum(mass[t] for t in bag if t in values)
            b=max(b,overlap)
            if key in values:
                h=max(h,overlap)
                if sign in values[key]:
                    y=max(y,overlap)
                    continue
                if {x[1:3] for x in values[key]}!={sign[1:3]}:m=max(m,overlap)
                if {x[0] for x in values[key]}!={sign[0]}:p=max(p,overlap)
            if key in values or group in classes:l=max(l,overlap)
        out.append((pos,(b,h,y,l,m,p,den,bool(counts[key]),fracture)))
    return out
def normalized(text):
    cache={};seq=[];loc=[]
    for t in s.ground._TOK.finditer(text):
        seq.append(s.ground._norm(t.group(),cache))
        loc.append((t.start(),t.end()-1))
    return ({'coords':loc},seq)
def main():
    ordinary=('',False,False,'')
    minus=('',True,False,'')
    preposition=('после',False,False,'')
    plain=('plain','')
    number=('quantity','дом')
    keys=[('one',ordinary,plain),('one',minus,plain),('two',ordinary,number),
          ('two',preposition,number),('three',ordinary,number)]
    checks=cases=0
    for mask in range(32):
        refs=[]
        groups=[mask,mask^21,mask^10,mask&13,31-mask,16 if mask%3==0 else 0]
        for g in groups:
            forms={};types=set()
            for j,(r,sig,kind) in enumerate(keys):
                if g>>j&1:
                    forms.setdefault(r,set()).add(sig)
                    if kind!=plain:types.add(kind)
            refs.append((forms,types))
        if mask==0:refs=[]
        post={}
        for q,(a,_) in enumerate(refs):
            for k in a:post.setdefault(k,[]).append(q)
        for length in range(4):
            for query in itertools.product(keys,repeat=length):
                words=tuple((i,*x) for i,x in enumerate(query))
                assert list(s.condition(words,(refs,post)))==reference(words,refs)
                checks+=length;cases+=1
    def trace(doc,answer):
        pair=normalized(answer)
        spans,cols=s.traces(answer,pair,s.source(doc))
        for parts in spans:
            assert [i for l,r in parts for i in range(l,r)]==list(range(len(pair[1])))
        assert len(cols)==11 and all(math.isfinite(k) and 0<=k<=1 for col in cols for k in col)
        return cols
    text='Мост закрыт до пятницы.'
    assert max(map(max,trace(text,text)))==0.
    assert max(trace('Мост закрыт после пятницы.',text)[8])>0.
    assert max(trace('Стороны не подписали договор.','Стороны подписали договор.')[9])>0.
    assert max(trace('Завод выпустил 15 машин. Фермер купил 12 машин.','Завод выпустил 12 машин.')[6])>0.
    assert max(trace('Завод выпустил 15 машин. Фермер купил 12 машин.','Завод выпустил 12 машин.')[1])>0.
    assert max(map(max,trace('',text)))==0.
    long=' '.join(['слово']*151)
    assert len(trace(long,long)[0])==151
    assert not any(n in sys.modules for n in ('torch','scipy','numpy','sklearn'))
    print(json.dumps(dict(python=sys.version.split()[0],tuples=cases,positions=checks,prepositions=True,
           negation=True,number=True,scattered=True,empty=True,sequence=151)))
if __name__=='__main__':main()
