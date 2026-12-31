"""Synthetic smoke for implementation only. No train, reference cache or real judgments."""
from control66 import *
pin(R/'orderfit66b.py','741e9773614751c9bcf4dafcaa4f3318a9a8a257d2c265703e94d4b65ea8dc53')
import orderfit66b as core
import itertools
seg=core.seg
M=core.MENU
def example(j):
    k=j%19;months=['январе','марте','мае','сентябре']
    phrases=[f'В {months[(i+j)%4]} в галерею привезли {93+(i*3+j)%113} картин.'for i in range(1+j%4)]
    d=' '.join(phrases)
    spans=[]
    if k%3:
        phrases[-1]=f'На открытии присутствовали {j+3} скульптора.'
        if j%5==0:phrases[0]='Проданы билеты на балкон.'
        text=' '.join(phrases)
        start=0 if k%3==1 else text.rfind(phrases[-1])
        spans=[dict(start=start,end=len(text)-1,type='unsupported_addition')]
    else:text=d
    if j%7==0:d='Сводка выставочного отдела. '+d
    return dict(pair_id='example-'+str(j),spans=spans,model_output=text,document_text=d)
def fake(x,j):
    if not x:return [[],[]]
    y=x[1]
    out=[]
    for c in range(2):
        rows=[]
        for i,(l,r)in enumerate([(y[0][0],y[-1][1]),*y]):
            rows.append([l,r,[],[[float((j+i+k+c)%5),float((j+1+c)%4),.3]for k in range(3)]])
        out.append(rows)
    return out
def run(tag):
    assert re.fullmatch('s[0-9]+',tag)
    g=[example(j)for j in range(144)]
    f=[seg.encode(y['model_output'],y['document_text'])for y in g]
    pairs=[fake(x,i)for i,x in enumerate(f)]
    def train():return core.learn(g,f,pairs,list(range(116)))
    nets,details=train()
    assert (nets,details)==train()
    print('Reproducible synthetic fit',details)
    cases=list(range(116,144));keys=0;newgrids=0
    corpus=[];checked=set()
    old={'O':[],'V':[dict(start=0,end=5,type='entity',confidence=.72,risk=.5)]}
    for j in cases:
        obs=g[j];w=f[j]
        prior=core.records(obs,w,old,nets,range(len(M)))
        shortcut=core.fallback(obs,w,old)
        probs,rank=seg.scores(w,nets)
        cache={}
        evidence=core.m.independent.evidence(obs)
        for pos in range(len(M)):
            interval=core.m.independent.tos(prior[pos])
            if interval not in cache:
                result=tuple(core.m.contribution(obs,interval))
                assert result==tuple(evidence(interval))and len(result)==25
                cache[interval]=result
            if pos<2:continue
            z,base,b,u,t,h=M[pos]
            src=old[base] if base!='N'else []
            fresh=seg.predict(probs,M[pos],src,seg.locate(w,rank,src,b,u,h))
            assert prior[pos]==(fresh if shortcut is None else shortcut)
            if (j+pos)%37==0:
                assert core.standalone(obs,old,nets,M[pos])==prior[pos]
                newgrids+=1
            checked.add(pos)
            for z in prior[pos]:assert 0<=z['start']<=z['end']<len(obs['model_output'])
            keys+=1
        corpus.append(prior)
    batches=0
    for k in range(0,len(M),9):
        values=[row[k]for row in corpus]
        measured=core.m.score(g[116:],values)
        assert measured['pairs']==28
        batches+=1
    import zlib
    payload=dict(program=sha(Path(__file__)),fit=sha(Path(core.__file__)),plan=core.PLAN,code=core.RUNTIME,
        utc=now(),models=H(encode(nets)),meta=details,compressed=len(zlib.compress(encode(nets),9)),synthetic=True,
        comparisons=keys,heads=newgrids,positions=len(checked),evaluator=batches)
    print('Checks',keys,batches,newgrids,payload['compressed'],seal(core.D/'technical'/(tag+'.json'),payload))
if __name__=='__main__':run(*sys.argv[1:])
