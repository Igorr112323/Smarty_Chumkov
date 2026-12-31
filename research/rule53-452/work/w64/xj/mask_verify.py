"""Mask identity check on constructed position maps only. No detector calls."""
from pathlib import Path
import sys,math,json,itertools,hashlib
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
from xjportable import xj64 as x
assert __debug__ and sys.flags.no_site and sys.flags.isolated
DIFFS=[]
def score(msg,answer):
    n=len(answer)
    pos=[[i for i,k in enumerate(msg) if k==c] for c in answer]
    seen=sum(bool(a) for a in pos)
    repeated=sum(len(a)>=2 for a in pos)
    gap=[(p,q) for p,q in zip(pos,pos[1:])]
    flags=[(bool(left and right),[q-p for p in left for q in right]) for left,right in gap]
    strong=sum(a for a,b in flags)
    tight=sum(1 in b for a,b in flags)
    near=sum(any(0<v<=4 for v in b) for a,b in flags)
    valid=[any(0<v<=16 for v in b) for a,b in flags]
    reverse=sum(not valid[i] and any(-16<=v<0 for v in b) for i,(a,b) in enumerate(flags))
    terms=list(math.log1p(len(msg)/(16*len(left)*len(right)))/math.log1p(len(msg)/16.)
               for (left,right),ok in zip(gap,valid) if ok)
    weight=0.
    for term in terms:weight+=term
    if weight!=sum(terms):DIFFS.append((len(terms),abs(sum(terms)/max(1,n-1)-weight/max(1,n-1)),abs(sum(terms)-weight)/math.ulp(weight)))
    three=sum(any(0<q-p<=16 and 0<r-q<=16 for p in left for q in center for r in right)
              for left,center,right in zip(pos,pos[1:],pos[2:]))
    two=sum(a and b for a,b in zip(valid,valid[1:]))
    longest=max([j-i+1 for i in range(n) for j in range(i,n) if pos[i] and all(valid[i:j])] or [0])
    mul=max(1,n-1);tri=max(1,n-2)
    calculated=(seen/n,repeated/n,strong/mul,tight/mul,near/mul,sum(valid)/mul,weight/mul,
                reverse/mul,three/tri,(two-three)/tri,two/tri,longest/n,sum(valid)/max(1,strong))
    bits={t:sum(1<<i for i,k in enumerate(msg) if k==t) for t in set(answer)}
    got=x._graph(range(n),answer,bits,len(msg))
    assert calculated==got
def main():
    spread=count=0
    for m in range(13):
        for bits in range(1<<m):
            a=x._spread(bits)
            for z,direction,width in zip(a,[1,1,-1,-1],[4,16,4,16]):
                plain=sum(1<<i for i in {p+direction*j for p in range(m) if (bits>>p)&1
                    for j in range(1,width+1) if p+direction*j>=0})
                assert z==plain
                spread+=1
    for l in range(1,6):
        for m in itertools.product('ab',repeat=l):
            for r in range(1,5):
                for a in itertools.product('abc',repeat=r):
                    score(m,a);count+=1
    for size in (1,3,4,5,12,15,16,17,25,30):
        for right in (1,4,15,16,17,27):
            for extra in (0,1,2):
                text='a'+'-'*(size-1)+'b'+'-'*(right-1)+'c'+('a'+'-'*32+'b')*extra
                for a in ('abc','abac','acb','cba','aaa','bcd','addaa','dcba'):
                    score(text,a);count+=1
    v=sys.version.split()[0]
    info=dict(primitive_cases=spread,graph_cases=count,valid=True,reference='explicit enumeration and sequential addition',
              default_sum_diff_cases=len(DIFFS),default_sum_max_abs=max([q[1] for q in DIFFS]+[0.]),
              default_sum_max_units_last_place=max([q[2] for q in DIFFS]+[0.]),
              source_sha=hashlib.sha256((D/'xj64.py').read_bytes()).hexdigest(),
              original_test=hashlib.sha256((D/'mask_xj.py').read_bytes()).hexdigest(),
              corrected_test=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),python=v)
    target=D/'audit'/('mask-final-'+v+'.json')
    data=json.dumps(info,sort_keys=True,indent=2).encode()+b'\n'
    if not target.exists():
        with target.open('xb') as f:f.write(data)
    assert target.read_bytes()==data
    print(json.dumps(info))
if __name__=='__main__':main()
