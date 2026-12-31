"""Read only C counters. Replay all selection decisions using standard library arithmetic."""
from pathlib import Path
from fractions import Fraction as F
import hashlib,re,sys,json,struct,itertools
HERE=Path(__file__).resolve().parent
assert HERE==Path('F:/Smarty_Chumkov_work/work/w66/report') and sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode and __debug__
LP='ba39a5784edbf0adb910844d386d919ccdce361587e0fa9e63d6f8a17073b21b'
assert hashlib.sha256((HERE/'ledger66.py').read_bytes()).hexdigest()==LP
sys.path.insert(0,str(HERE))
import ledger66 as l
assert Path(l.__file__)==HERE/'ledger66.py'
OG='520b3e3f12e6680b074537fdab55a7469777db176ed08fcb47548c7b73f0141d'
def frac(n,d):return F(n,d)if d else F()
def metrics(v):
    f=[frac(v[i]*2,v[i]*2+v[i+1]+v[i+2])for i in (0,4,8,12,16)]
    return (*f,*(frac(v[j+1],v[j+1]+v[j+3])for j in (12,16,20)))
def compact(vec):
    a,b,c,d,e,f,g,h=vec
    half=F(1,2);maxd=F(2,5)
    dmargin=(a-half,d-half,e-half,maxd-f,maxd-g,maxd-h)
    mmargin=(c-F(11,20),d-F(29,50),e-F(13,20),F(7,20)-f,F(3,10)-g,F(1,5)-h)
    return tuple(x>=0 for x in dmargin),tuple(x>=0 for x in mmargin),(
        sum(u for u in dmargin if u<0),sum(u for u in mmargin if u<0),min(mmargin),3*a+4*d+e+2*c+b-f-g,min(dmargin),c,b,e,-f,-g)
def key(parts,i):
    x=list(map(min,zip(*parts,strict=True)))
    return (tuple(x[:5]),(x[0],x[4],x[3],*x[5:]),-i)
def p11(row,i):
    fpr=row[5]
    if fpr>F(2,5):return (0,-fpr,row[3],-i)
    return (1,row[3],int(fpr<=F(7,20)),-i)
def fixed_grid(layer):
    if layer=='learn':
        pool={'all':[],'portable':[],'L':[],'D':[],'X':[],'Y':[]}
        rows=[('base',0,x,0.,0.,0.,0)for x in 'OV']+list(itertools.product('LDXY',(36,144),'OV',
                (0.,.25,.5),(.30,.36,.42,.48,.54),(.45,.65,.85),range(4)))
        assert len(rows)==2882
        for j,v in enumerate(rows):
            if v[0]in('L','D','base'):pool['portable'].append(j)
            if j>1:pool[v[0]].append(j)
    else:
        pool={'all':[],'direct':[],'anchored':[],'R':[],'E':[],'P':[],'mix':[]}
        sources=[('N',0.,0)]+list(itertools.product('OV',(.12,.24,.36),range(3)))
        rows=[(-1,s,0.,0,0.,0)for s in 'OV']+[(k,*src,t,loss)for k,src,t,loss in itertools.product(
            range(4),sources,(.26,.32,.38,.44,.50,.56),range(2))]
        assert len(rows)==914
        for j,v in enumerate(rows[2:],2):
            pool['direct' if v[1]=='N'else'anchored'].append(j)
            pool[('R','E','P','mix')[v[0]]].append(j)
    pool['all']=list(range(len(rows)))
    return list(map(list,rows)),pool
def columns(v):return {a+'_'+m:(t if i>=3 or m!='tn'else'')for i,a in enumerate(l.AXES)
                          for m,t in zip(('tp','fp','fn','tn'),v[4*i:4*i+4],strict=True)}
def fold(seq,k):
    if k<5:return seq[k]
    return [tuple(map(sum,zip(*rows,strict=True)))for rows in zip(*seq,strict=True)]
def layer(name,sig,controls):
    ordered=name=='ordered';d=l.A/name
    dec=l.get(d/'decision.json',sig)
    if ordered:
        assert dec['registration']==OG and not dec['T_used']
        setup=l.get(d/'before.json',OG)
    else:
        assert dec['no_T_used']
        setup=l.get(d/'begin.json',dec['begin'])
    menu=l.get(d/'menu.json',setup['menu'])['positions'if ordered else'parameters']
    expected,pools=fixed_grid(name)
    assert menu==expected and len(menu)==len(set(map(tuple,menu)))
    n=len(menu)
    reference=l.get(d/'C.json',dec['C'])
    rank=l.get(d/('ranks.json'if ordered else'ranking.json'),dec['rank'])
    if not ordered:rank=rank['ordered']
    keys=[];rows=[];gates=[];decisions=[]
    for s in ('v7','gkf'):
        counts=dec['signature'if ordered else'grids'][s]
        filename=('grid-'if ordered else'counts-C-')+s+'.i4'
        raw=l.stamped(d/filename,counts);assert len(raw)==5*n*25*4
        mat=list(struct.iter_unpack('<25i',raw))
        inputs=[mat[j*n:j*n+n]for j in range(5)]
        for k in range(6):
            total=k==5;label='sum'if total else k
            block=fold(inputs,k)
            assert len(block)==n
            for i,model in enumerate(('rule53','rule53-vessel-2')):
                anchor=reference[s]['reports'][model]
                gold=anchor['total']if total else anchor['folds'][k]
                assert tuple(gold)==block[i]==controls.setdefault((s,k,i),block[i])
            pairs=sum(block[0][16:20]);support=l.margins(block[0])
            assert pairs==551 if total else 0<pairs<551
            scores=[];info=[]
            for j,v in enumerate(block):
                l.validate(v,pairs)
                assert l.margins(v)==support
                x=metrics(v)
                z,m,y=compact(x);scores.append(x);info.append((z,m,y))
                rows.append(dict(layer=name,scheme=s,fold=label,index=j,pairs=pairs,**columns(v),outside=v[24],
                        **{s1:str(value)for s1,value in zip(l.METRICS,x,strict=True)},D=sum(z),M=sum(m)))
            if total:
                keys.append([item[2]for item in info])
            else:
                local=[key([v[2]],j)for j,v in enumerate(info)]
                for pool,ids in list(pools.items())+[('token11',range(n))]:
                    winner=max(ids,key=(lambda j:p11(scores[j],j))if pool=='token11'else local.__getitem__)
                    assert dec['nested'][s][pool][k]==winner
                    decisions.append(dict(layer=name,scope='nested',scheme=s,fold=k,pool=pool,position=winner,
                        option=l.encode(menu[winner]).decode(),decision=sig))
            for pool,ids in pools.items():
                sample=[info[j]for j in ids]
                gates.append(dict(layer=name,scheme=s,fold=label,pool=pool,points=len(ids),D=sum(all(a)for a,b,c in sample),
                      M=sum(all(b)for a,b,c in sample),both=sum(all(a)and all(b)for a,b,c in sample),
                      primary_source=(d/filename).relative_to(l.A).as_posix(),sha256=counts))
    common=[key(pair,j)for j,pair in enumerate(zip(*keys,strict=True))]
    for pool,indices in pools.items():
        winner=max(indices,key=common.__getitem__)
        assert winner==dec['fixed'][pool]and menu[winner]==dec['params'if ordered else'parameters'][pool]
        decisions.append(dict(layer=name,scope='shared',scheme='v7+gkf',fold='sum',pool=pool,position=winner,
                option=l.encode(menu[winner]).decode(),decision=sig))
    ids=sorted(range(n),key=common.__getitem__,reverse=True)
    assert [r['position'if ordered else'i']for r in rank]==ids
    for j,r in zip(ids,rank,strict=True):
        a,b,c=common[j]
        assert r['rank']==[list(map(str,a)),list(map(str,b)),c]
    assert len(rows)==12*n
    return dict(counters=rows,gates=gates,decisions=decisions)
def run(job,a,b):
    assert re.fullmatch('c[0-9]+',job)
    dst=l.Z/'selection'/job
    assert not dst.exists()
    controls={};idx={}
    for name,code in [('learn',a),('ordered',b)]:
        data=layer(name,code,controls)
        for group,rows in data.items():
            p=dst/(name+'-'+group+'.csv')
            idx[p.name]=dict(sha256=l.write(p,l.csvb(rows)),rows=len(rows))
        print('Audited',name,len(data['decisions']),'choices',len(data['counters']),'records',flush=True)
    assert len(controls)==24
    record=dict(utc=l.now(),arguments=[job,a,b],program=l.hash_bytes(Path(__file__).read_bytes()),
                ledger=LP,only='C',controls=len(controls),files=idx)
    print('C counters',l.write(dst/'complete.json',l.encode(record)+b'\n'))
def test():
    for name,n in [('learn',2882),('ordered',914)]:
        params,pools=fixed_grid(name);assert len(params)==n and len(set(map(tuple,params)))==n
        assert len(pools['all'])==n
        if name=='ordered':
            d=l.A/'ordered'
            assert l.get(d/'menu.json',l.get(d/'before.json',OG)['menu'])['positions']==params
    for i in range(1,502):
        row=[(i*(j+13))%117 for j in range(25)];scores=metrics(row)
        assert scores==l.scores(row)
        d,m,order=compact(scores)
        assert (sum(d),sum(m))==(l.calc(row)['D'],l.calc(row)['M'])
        assert len(key([order],i)[1])==8
    print('Two grids, 501 arithmetic test vectors')
if __name__=='__main__':
    if sys.argv[1:]==['static']:test()
    else:run(*sys.argv[1:])
