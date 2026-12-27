"""Optional complete public tuning audit. Python >=3.10, standard library only.
The protected part is not an input. All decisions here are historical cross-checks."""
from pathlib import Path
from fractions import Fraction as R
import sys,json,lzma,struct,array,time,os,collections
sys.path.insert(0,str(Path(__file__).resolve().parent))
from exact63 import read,SCHEMES,filehash

def rank(q):
    def f(i):return R(2*q[i],2*q[i]+q[i+1]+q[i+2] or 1)
    def p(i):return R(q[i+1],q[i+1]+q[i+3] or 1)
    a,b,c,d,e,x,y,z=f(0),f(4),f(8),f(12),f(16),p(12),p(16),p(20)
    h=(a-R(1,2),d-R(1,2),e-R(1,2),R(2,5)-x,R(2,5)-y,R(2,5)-z)
    u=(c-R(11,20),d-R(29,50),e-R(13,20),R(7,20)-x,R(3,10)-y,R(1,5)-z)
    return (sum(t for t in h if t<0),min(h),3*a+4*d+e+2*c+b-x-y,c,b,e,-x,-y,
            sum(t for t in u if t<0),min(u))
def combined(first,second):
    v=tuple(map(min,rank(first),rank(second)))
    yield 'S',v[:8]
    yield 'M',(v[0],v[8],v[9],v[2],v[1])
    yield 'W',(v[0],v[2],v[1],v[3],v[6],v[7])
    if v[6]>=R(-7,20) and v[7]>=R(-3,10):yield 'filtered',v[:8]
def comp(path):
    b=path.read_bytes()
    h=struct.unpack_from('<I',b)[0]
    head=json.loads(b[4:4+h])
    n=head['shape'][-1]
    assert n and head['shape']==[2,5,25,n] and sorted(head['schemes'])==sorted(SCHEMES)
    body=array.array('H')
    body.frombytes(lzma.decompress(b[4+h:]))
    assert body.itemsize==2 and len(body)==2*5*25*n
    if sys.byteorder=='big':body.byteswap()
    mem=memoryview(body)
    def at(s,k,j):
        ix=((head['schemes'].index(s)*5+k)*25+j)*n
        return mem[ix:ix+n]
    def raw(s,k):return zip(*(at(s,k,j) for j in range(25)))
    def total(s):
        lists=[array.array('I',map(sum,zip(*(at(s,k,j) for k in range(5))))) for j in range(25)]
        return zip(*lists)
    return n,raw,total
def check(q,base):
    a,b,c,h,d,e,f,g,i,j,k,l=q[:12]
    assert h==g==l==0 and a+c==d+f==i+k and d+e==i+j
    assert q[20]+q[21]+q[24]<=d+e
    assert (a+c,q[12]+q[14],q[13]+q[15],q[16]+q[18],q[17]+q[19],q[20]+q[22],q[21]+q[23])==base
def stage(work,key):
    folder=work/key
    lock=read(folder/'lock.json')
    att=read(work/'certificates/grids'/(key+'.json'))
    fp=folder/'grid.g63'
    assert att['decision']==filehash(folder/'lock.json') and att['grid']==filehash(fp)
    size,raw,total=comp(fp)
    assert size==lock['size']==att['options']
    groups=read(folder/'results.json')['metrics']
    split={};separate={}
    for scheme in SCHEMES:
        split[scheme]=[]
        separate[scheme]=[]
        for k,row in enumerate(groups[scheme+'.C']['nested']['folds']):
            base=tuple(row[i]+row[i+2] for i in (0,12,13,16,17,20,21))
            used=set()
            best=None
            for index,q in enumerate(raw(scheme,k)):
                check(q,base)
                ident=q[:24]
                if ident in used:continue
                used.add(ident)
                value=rank(q)[:8]
                if best is None or value>best[0]:best=(value,index)
            assert index+1==size and best[1]==lock['nested'][scheme][k]
            split[scheme].append(best[1])
            separate[scheme].append(len(used))
            del used
    used=set()
    best={k:None for k in ('S','W','M','filtered')}
    for index,(a,b) in enumerate(zip(total('v7'),total('gkf'),strict=True)):
        for q in (a,b):check(q,(213,7498,13338,195,356,412,5342))
        ident=a[:24]+b[:24]
        if ident in used:continue
        used.add(ident)
        for k,v in combined(a,b):
            if best[k] is None or v>best[k][0]:best[k]=(v,index)
    assert index+1==size
    expected={k:(v[1] if v else None) for k,v in best.items()}
    assert expected==lock['chosen'] and split==lock['nested']
    summary=dict(selected=expected,nested=split,folds_distinct=separate,summed_distinct=len(used),
                 rows=10*size,checked=len(used)+sum(map(sum,separate.values())))
    assert summary==att['summary']
    return summary
def verify(work,names=None):
    stages=names or sorted(p.parent.name for p in work.glob('*/grid.g63'))
    if not names:assert len(stages)==39
    n=0;d=0
    start=time.monotonic()
    for key in stages:
        result=stage(work,key)
        n+=result['rows']
        d+=result['checked']
        print('Exact',key,result['rows']//10,'cumulative',n//10,d,'wall',round(time.monotonic()-start,2),flush=True)
    if not names:assert (n,d)==(5551530,2489192)
    return dict(families=len(stages),options=n//10,folds=n,distinct=d)
if __name__=='__main__':
    if not __debug__:raise SystemExit('Do not use -O')
    if sys.argv[1:]==['working']:root=Path(os.environ['WORK63'])
    elif len(sys.argv)==1:root=Path(__file__).resolve().parent.parent/'evidence'
    else:raise SystemExit('python -I -B -S -X utf8 tools/allgrids63.py')
    print('Confirmed',verify(root))

