"""Stage N53 on generated inputs only. One fresh process per implementation."""
from pathlib import Path
import hashlib,json,math,sys,os,random,struct,collections,copy
N=Path(__file__).resolve().parent; W=N.parents[1]
A=Path.cwd()
V=sys.version.split()[0]
assert N==Path(os.environ['WORK64'])/'runtime/native53' and N.drive=='F:' and A.resolve()==A
assert __debug__ and sys.flags.no_site and sys.flags.isolated and sys.dont_write_bytecode
assert V in ('3.10.11','3.12.14')
mode=sys.argv[1]
assert mode in ('base','native') and A==N/'ready01'/mode/'app'
sys.path[:0]=[str(A),str(W/'runtime/hot50'),str(W/'qualification/speed47')]
def audit(e,a):
    if e.startswith('socket.') or e in ('subprocess.Popen','os.spawn','os.system'):raise PermissionError('local only')
    if e=='compile' and str(a[1])==str(A/'spanver/product.py'):raise AssertionError('Unexpected product compilation')
sys.addaudithook(audit)
from spanver import product as p
assert Path(p.__file__)==A/'spanver/product.py' and Path(p.__cached__).is_file()
assert p.NAME=='TECH-XGP-196'
if mode=='native':
    ext=p._kernel53
    assert ext is sys.modules['spanver.native53'] and Path(ext.__file__)==A/'spanver/native53.pyd'
else:
    assert 'spanver.native53' not in sys.modules and not hasattr(p,'_kernel53')
import probe50
# Remove the path to the previous engineering app prepended by the fixture library.
sys.path.remove(str(probe50.A))
sys.path[:0]=[str(A)]
def h(x):return hashlib.sha256(json.dumps(x,ensure_ascii=True,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()
def digest_floats(rows):
    d=hashlib.sha256()
    for block in rows:
        d.update(struct.pack('<I',len(block)))
        for value in block:
            if isinstance(value,tuple):d.update(struct.pack('<5d',*value))
            else:d.update(struct.pack('<d',value))
    return d.hexdigest()
def reject(ext):
    examples=[(None,None),([],None),({},[]),([tuple([])],[0.]*10),([None],[0.]*10),
       ([(0,)*10+(0.,)],[0.]*9),([(0,)*10+(0.,)],['1']*10),([(0,)*10+(0.,)],[float('nan')]*10),
       ([(0,)*10+(0.,)],[float('inf')]*10),([(-1,)+(1,)*9+(0.,)],[1.]*10),
       ([(2**95,)+(1,)*9+(0.,)],[1.]*10),([(1,)*10+(0.,)]*257,[0.]*10),
       ([(1,)*10+(0.,),(2,)*10+(1.,)],[1.]*10),([(1.0,)*11],[0.]*10)]
    for x,y in examples:
        assert ext.channels(x,y) is None and ext.ratio(x,[y,y]) is None
    for op in [ext.channels,ext.ratio]:
        for args in [(),(1,),('x','x',5)]:
            try:op(*args)
            except TypeError:pass
            else:raise AssertionError('arity')
    return len(examples)*2+6
def main():
    m=p._resources()
    obj=p._linked_plugin64()
    r=collections.Counter()
    stats=collections.Counter()
    before=h(m)
    if mode=='native':
        stats['rejections']=reject(ext)
        def observe(key,func):
            def call(x,w):
                result=func(x,w)
                stats[key]+=1
                if result is None:stats[key+'_fallback']+=1
                else:stats[key+'_accelerated']+=len(result)
                return result
            return call
        ext.channels=observe('channels',ext.channels)
        ext.ratio=observe('ratio',ext.ratio)
    rng=random.Random(291122)
    groups=[];test=[]
    for trial in range(192):
        size=[0,1,2,3,255,256][trial] if trial<6 else rng.randint(10,256)
        n0=[0,1,2,65535,2000000][trial%5]
        theta=[rng.uniform(-22,18)for _ in range(10)]
        weights=[[rng.uniform(-22,18)for _ in range(10)] for k in range(2)]
        rows=[]
        for j in range(size):
            counts=[n0]+[rng.choice([0,1,5,7,256,65535,rng.randint(0,2000000)]) for _ in range(4)]
            hits=[rng.randint(0,k)for k in counts]
            rows.append(tuple(counts+hits+[rng.random()]))
        c=p.channels(rows,theta)
        d=obj.ratio(rows,weights)
        assert len(c)==len(d)==len(rows)
        groups.extend([c,d])
        r['rows']+=size;r['numbers']+=size*6
        test.append(digest_floats([c,d]))
    if mode=='native':
        assert not stats['channels_fallback'] and not stats['ratio_fallback']
        assert stats['channels_accelerated']==r['rows']==stats['ratio_accelerated']
    public=[];varied=[];raw=[]
    for i,(a,d) in enumerate(probe50.pairs()):
        res=p.verify(a,d,backend='compact')
        res['meta'].pop('elapsed_ms')
        public.append(h(res))
        r['pairs']+=1;r['spans']+=len(res['spans']);r['tokens']+=res['meta']['tokens']
        r['long']+=int(res['meta']['path'].startswith('E2-'))
        if len(a)<=4096 and len(d)<=65536:
            rows=p.token_rows64(a,d,m['theta'])
            raw.append(h(rows));r['short_tokens']+=len(rows)
        if i<125:
            t=copy.deepcopy(m);cfg=t['model']
            theta=[x+.027*math.sin(2*j+i) for j,x in enumerate(t['theta'])]
            cfg['theta']=t['theta']=theta
            cfg['conditional'][0][2]+=.003*math.cos(3*i)
            cfg['conditional'][1][4]+=.009*math.sin(i)
            record=p.verify_fold(a,d,t)
            record['meta'].pop('elapsed_ms',None)
            varied.append(h(record));r['perturbed']+=1
    assert before==h(m)
    assert r['numbers']>=10000 and r['pairs']>=100 and r['perturbed']>=100
    if mode=='native':
        assert stats['channels_accelerated']>r['rows'] and stats['ratio_accelerated']>r['rows']
    assert all(Path(o.__file__).is_relative_to(A) for k,o in list(sys.modules.items())if k.startswith('spanver'))
    data=dict(model=before,numeric=digest_floats(groups),blocks=test,public=h(public),changed=h(varied),raw=h(raw),
              counts=dict(r))
    print(json.dumps(dict(mode=mode,abi=V,outcomes=data,execution=dict(stats)),sort_keys=True))
if __name__=='__main__':main()
