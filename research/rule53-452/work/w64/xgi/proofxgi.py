"""Before training, enumerate the complete small edit graphs with a recursive reference."""
import sys,json,itertools
from pathlib import Path
assert __debug__ and sys.dont_write_bytecode and sys.flags.isolated and sys.flags.no_site
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D/'core'))
from spanver import cuts64 as c
def token(t):return c.key(c.ground._norm(t,{}))
def reference(x,y,h):
    def loss(i,j):
        if i==len(x):return 0
        unit=x[i][4]+h*c.penalty(x[i])
        costs=[unit+loss(i+1,j)]
        if j<len(y):
            skip=1+y[j][2]+h*c.penalty(y[j])
            delay=c.match(x[i],y[j])
            penalty=delay if delay<9 else unit+skip-1
            costs.extend((penalty+loss(i+1,j+1),skip+loss(i,j+1)))
            if (i+1<len(x) and j+1<len(y) and x[i][1]!=x[i+1][1] and x[i][1]==y[j+1][1] and x[i+1][1]==y[j][1]):
                costs.append(3+loss(i+2,j+2))
        return min(costs)
    return min(loss(0,j) for j in range(len(y)+1))
def main():
    words=list(map(token,['книга','не','стол']))
    variants=[p for n in range(4) for p in itertools.product(words,repeat=n)]
    tests=changes=0
    for x in variants:
        for y in variants:
            prev=-1
            for h in [0,1]:
                val,a,b,steps=c.path(x,y,h)
                assert val==reference(x,y,h) and val>=prev
                changes+=int(h and val>prev);prev=val
                assert [i for i,j,t in steps if i is not None]==list(range(len(x)))
                assert sorted(j for i,j,t in steps if j is not None)==list(range(a,b))
                assert 0<=a<=b<=len(y)
                tests+=1
    a=[token('рейс'),token('прибыл')]
    b=[a[0],token('не'),a[1]]
    assert c.path(a,a,1)[0]==c.path(a,a,0)[0]==0
    assert c.path(a,b,1)[0]>c.path(a,b,0)[0]
    assert c.path(a,a[::-1],0)[0]==3
    assert c.path([token('23')],[token('24')],0)[0]>0
    marks=c.evidence(a,c.source('рейс не прибыл'))
    assert marks[1][7]==1 and marks[0][13]>0
    long=' '.join('слово'+str(i) for i in range(151))
    parts,index=c.source(long)
    assert len(parts)>=3 and all(len(s)<=64 for s in parts)
    assert set(index)=={t[1] for p in parts for t in p if t[1]} and len(index)==151
    assert not any(t in sys.modules for t in ('numpy','torch','scipy','sklearn'))
    print(json.dumps(dict(python=sys.version.split()[0],choices=len(variants),costs=tests,
            protected_increase=changes,synthetic_deletion=True,transposition=True,substitution=True,
            all_tokens=len(index),site_packages=False),sort_keys=True))
if __name__=='__main__':main()
