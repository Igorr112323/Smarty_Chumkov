"""Integer arithmetic cross-check for protocol 1.0.0. It never selects or evaluates packages."""
import re
from fractions import Fraction
from functools import lru_cache
from itertools import zip_longest
LEVELS=('coverage','one_to_one','iou','token','answer','candidate')
def tos(xs):
    return tuple((s['start'],s['end']) if isinstance(s,dict) else tuple(s) for s in xs)
def intervals(text):
    clauses=[]
    raw=[]
    for s in re.finditer(r'[^.!?\n]+[.!?]*',text):
        raw.append(s.span())
        clauses.extend((s.start()+x.start(),s.start()+x.end()) for x in re.finditer('[^,;:]+[,;:]?',s.group()) if x.group().strip())
    extra=[] if len(text)>20000 else [(0,len(text))]+[(a,d) for (a,b),(c,d) in zip(clauses,clauses[1:])]
    result=set()
    for l,r in [*raw,*clauses,*extra]:
        sub=text[l:r]
        piece=sub.strip()
        if len(piece)<10:continue
        result.add((r-len(sub.lstrip()),l+len(sub.rstrip())-1))
    return result
def overlap(x,y):
    return max(0,min(x[1],y[1])-max(x[0],y[0])+1)
def covers(x,y):
    return 2*overlap(x,y)>=y[1]+1-y[0]
def strict(x,y):
    return 3*overlap(x,y)>=x[1]+1-x[0]+y[1]+1-y[0]
def greedy(p,g,use_iou):
    free=list(range(len(g)))
    pairs=[]
    for i,x in enumerate(p):
        chosen=None
        for k in free:
            y=g[k]
            hit=overlap(x,y)
            denom=y[1]+1-y[0]+((x[1]+1-x[0]-hit) if use_iou else 0)
            if 2*hit>=denom and (chosen is None or chosen[0]*denom<hit*chosen[1]):
                chosen=hit,denom,k
        if chosen:
            free.remove(chosen[-1])
            pairs.append((i,chosen[-1]))
    return pairs
def tally(pred,gold,n):
    return len(pred&gold),len(pred-gold),len(gold-pred),n-len(gold|pred)
def evidence(row):
    text=row['model_output']
    g=tos(row.get('spans') or [])
    positions=[(x.start(),x.end()-1) for x in re.finditer(r'\S+',text)]
    candidates=intervals(text)
    actual={x for x in candidates if any(strict(x,y) for y in g)}
    def tokens(z):
        return {i for i,(a,b) in enumerate(positions) if any(u<=a<=v or u<=b<=v for u,v in z)}
    real=tokens(g)
    @lru_cache(maxsize=256)
    def one(p):
        success=sum(any(covers(x,y) for x in p) for y in g)
        false=sum(not any(covers(x,y) for y in g) for x in p)
        values=[success,false,len(g)-success,0]
        for mode in [False,True]:
            h=len(greedy(p,g,mode))
            values.extend((h,len(p)-h,len(g)-h,0))
        values.extend(tally(tokens(p),real,len(positions)))
        values.extend(tally({0} if p else set(),{0} if g else set(),1))
        values.extend(tally(set(p)&candidates,actual,len(candidates)))
        values.append(sum(x not in candidates for x in p))
        assert len(values)==25 and min(values)>=0
        return tuple(values)
    def check(items):
        return one(tos(items))
    return check
def matrix(rows,coords):
    return [evidence(r)(p) for r,p in zip(rows,coords,strict=True)]
def total(matrix):
    return tuple(map(sum,zip(*matrix,strict=True)))
def type_correct(rows,pred):
    good=matched=0
    for row,x in zip(rows,pred,strict=True):
        g=row.get('spans') or []
        for i,j in greedy(tos(x),tos(g),True):
            matched+=1
            good+=g[j].get('type')==x[i].get('type')
    return good,matched
def counts(block):
    p,f,n,z=block
    return ((p,p+f),(p,p+n),(2*p,2*p+f+n),((f,f+z) if z is not None else None))
def fractions(block):
    return tuple((Fraction(*v) if v[1] else Fraction(0)) if v else None for v in counts(block))
def read25(v):
    assert len(v)==25
    return [tuple(map(int,v[i:i+3]))+((int(v[i+3]) if i>=12 else None),) for i in range(0,24,4)]
def passes(v):
    # Precision and recall have no separate contractual cutoffs.
    c=read25(v)
    return all(fractions(c[j])[2]>=Fraction(1,2) for j in (0,3,4)) and all(fractions(c[j])[3]<=Fraction(2,5) for j in (3,4,5))
def verify_levels(metric,v):
    names=('span_coverage','span_coverage_1to1','span_strict','token_level','pair_existence','fragment_candidate_level')
    for name,block in zip(names,read25(v),strict=True):
        m=metric[name]
        assert tuple(m.get(k) for k in ('tp','fp','fn','tn'))==block
        for k,t in zip(('precision','recall','f1','fpr'),fractions(block),strict=True):
            assert m.get(k)==(float(t) if t is not None else None),(name,k)
    assert metric[names[-1]]['out_of_universe_predictions']==v[24]
    assert metric['predictor_calls']==metric['n_pairs']==sum(v[16:20])
def selftest():
    from common63 import evaluate,total25
    from grid62 import mockup
    from spanver.protocol_candidates import candidate_spans
    from random import Random
    rng=Random(63001)
    tests=[]
    for i in range(300):
        text=''.join(rng.choice(('семь','проба','😀','я',' ',';\t','было.','у\n','¿?','')) for q in range(70))
        def draw():
            a=rng.randrange(len(text))
            return a,rng.randrange(a,len(text))
        tests.append((text,[draw() for j in range(i%7)],[draw() for j in range((i//7)%6)]))
    tests.extend([('© 🦉 Текст. Это проверка.',[(0,3),(4,7)],[(2,5)]),
        ('0123456789',[(0,4),(5,9)],[(0,9)]),('0123456789',[(0,9)],[(0,4),(5,9)]),
        ('0123456789',[(0,9)],[(2,6)]),('сплошноеслово',[(0,12)],[(2,5)]),
        ('\t \n',[],[]),('абвгдежзик '*1818+'xy',[],[(0,1)]),('абвгдежзик '*1818+'xyz',[(0,2)],[])])
    for i,(text,g,p) in enumerate(tests):
        assert intervals(text)=={(l,r) for l,r,_ in candidate_spans(text)}
        row=dict(pair_id=str(i),spans=mockup(g),model_output=text)
        output=mockup(p)
        metrics=evaluate([row],[output])
        v=evidence(row)(output)
        assert total25(metrics)==v
        verify_levels(metrics,v)
        assert type_correct([row],[output])==(metrics['type_correct'],v[8])
    return len(tests)
if __name__=='__main__':print('exact evaluator cases',selftest())

