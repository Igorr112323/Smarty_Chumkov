"""XJ independent arithmetic audit. Standard library only, no text corpus or detector calls.

No decisions are uploaded or edited. Every derived file must be new or identical.
"""
from pathlib import Path
from fractions import Fraction as F
from functools import lru_cache
import json,csv,io,hashlib,struct,math,itertools,sys
D=Path(__file__).resolve().parent
A=D/'audit'
W=D.parent
LEVELS=('coverage','one','iou','tokens','answers','audit')
METS=('coverage_F1','one_F1','iou_F1','token_F1','answer_F1','token_FPR','answer_FPR','audit_FPR')
HEADERS=['method','scope','fold']
def read(p):return json.loads((D/p).read_bytes())
def sha(p):return hashlib.sha256((D/p).read_bytes()).hexdigest()
def digest(x):return hashlib.sha256(json.dumps(x,ensure_ascii=False,allow_nan=False,sort_keys=True,separators=(',',':')).encode()).hexdigest()
def store(p,blob):
    target=A/p
    if not target.exists():
        with target.open('xb') as f:f.write(blob)
    assert target.read_bytes()==blob
    return sha(target)
def table(p,rows):
    obj=io.StringIO()
    wr=csv.writer(obj,lineterminator='\n')
    wr.writerows(rows)
    return store(p,obj.getvalue().encode('utf-8-sig'))
def ratio(n,d):return F(n,d) if d else F(0)
def unpack(vec):
    assert len(vec)==25
    assert all(isinstance(x,int) and x>=0 for x in vec)
    return [(x,y,z,u if i>=3 else None) for i,(x,y,z,u) in enumerate(zip(*[iter(vec[:24])]*4))]
def metrics(v):
    tp,fp,fn,tn=v
    return ratio(tp,tp+fp),ratio(tp,tp+fn),ratio(2*tp,2*tp+fp+fn),ratio(fp,fp+tn) if tn is not None else None
def sum25(vectors):return tuple(sum(col) for col in zip(*vectors,strict=True))
@lru_cache(maxsize=40000)
def scores(vec):
    values=[metrics(v) for v in unpack(vec)]
    return tuple([x[2] for x in values[:5]]+[x[3] for x in values[3:]])
def limits(t):
    f,b,j,g,h,q,r,s=t
    gd=(f-F(1,2),g-F(1,2),h-F(1,2),F(2,5)-q,F(2,5)-r,F(2,5)-s)
    gm=(j-F(11,20),g-F(29,50),h-F(13,20),F(7,20)-q,F(3,10)-r,F(1,5)-s)
    return gd,gm
@lru_cache(maxsize=40000)
def comps(vec):
    t=scores(vec);f,b,j,g,h,q,r,s=t
    gd,gm=limits(t)
    return (sum(min(0,x) for x in gd),min(gd),3*f+4*g+h+2*j+b-q-r,j,b,h,-q,-r,sum(min(0,x) for x in gm),min(gm))
def best(slices,ids,policy='M',filtered=False):
    order={'M':[0,8,9,2,1],'S':[0,1,2,3,4,5,6,7],'W':[0,2,1,3,6,7]}[policy]
    winner=None;high=None
    for i in ids:
        v=[s[i] for s in slices]
        if filtered and any(scores(x)[5]>F(7,20) or scores(x)[6]>F(3,10) for x in v):continue
        keys=[comps(x) for x in v]
        rank=tuple(min(u[k] for u in keys) for k in order)
        if high is None or rank>high:high=rank;winner=i
    return winner
def grid(lock,menu):
    expected=list(itertools.product(range(5),range(3),range(2),[i/100 for i in range(16,61,2)],range(12)))
    assert list(map(tuple,menu))==expected and len(menu)==8280
    grids={};totals=[]
    for s in ('v7','gkf'):
        name='local/C_'+s+'.i4'
        assert sha(name)==lock['grid'][s]
        vectors=list(struct.iter_unpack('<25i',(D/name).read_bytes()))
        n=len(menu)
        assert len(vectors)==5*n
        grids[s]=folds=[vectors[k*n:(k+1)*n] for k in range(5)]
        totals.append([sum25(rows) for rows in zip(*folds,strict=True)])
        for block in folds:
            reference=block[0]
            for v in block:
                assert v[3]==v[7]==v[11]==0
                for j in range(0,24,4):
                    assert v[j]+v[j+2]==reference[j]+reference[j+2]
                    if j>=12:assert v[j+1]+v[j+3]==reference[j+1]+reference[j+3]
    for j in ('M','S','W','filtered'):
        assert lock['chosen'][j]==best(totals,range(3312),'S' if j=='filtered' else j,j=='filtered'),j
    for j in ('M','S'):
        for scheme,blocks in grids.items():
            assert [best([block],range(3312),j) for block in blocks]==lock['nested'][j][scheme]
    for j in range(5):
        assert lock['diagnostics']['model'+str(j)]==best(totals,range(1656*j,1656*(j+1)))
    assert lock['diagnostics']['paired_whole']==lock['chosen']['M']//12*12
    assert set(lock['eligible'])==set(t for t in lock['chosen'].values() if t is not None)
    assert set(lock['frozen'])==set(lock['eligible'])|set(lock['diagnostics'].values())
    return grids
def main():
    assert __debug__
    A.mkdir(exist_ok=True)
    start=read('start.json');lock=read('lock.json');report=read('results.json')
    complete=read('complete.json');full=read('full.json')
    reg=read('registration.json');iso=read('isolation.json')
    for p,h in start['inputs'].items():assert sha(W/p)==h
    assert reg['plan']==sha('plan.md')==start['plan']
    assert reg['base']==sha(W/'plan.md') and reg['review']==sha(W/'review/plan.md')
    assert start['registration']==sha('registration.json') and start['menu']==sha('menu.json')
    assert lock['start']==complete['start']==sha('start.json')==iso['start']
    assert lock['training']==sha('training.json') and full['lock']==report['lock']==sha('lock.json')
    assert complete['results']==sha('results.json')==full['results']
    assert complete['models']==sha('full.json') and full['counts']==sha('counts.csv')
    assert start['utc']<lock['utc']<=report['utc']<=full['utc']<=complete['utc']
    assert iso['intersections']==0 and iso['indices']==sha('local/fold-indices.json')
    assert complete['cross_version'] and not complete['held_access'] and not complete['val_access']
    assert set(complete['standard_library'])=={'3.10.11','3.12.14'}
    assert report['levels']==list(LEVELS) and report['local_coords']==sha('local/coords.json')
    coord=read('local/coords.json')
    menu=read('menu.json')['menu']
    grids=grid(lock,menu)
    train=read('training.json')
    assert train['grid']==lock['grid'] and train['isolation']==sha('isolation.json')
    assert train['start']==sha('start.json') and train['utc']<lock['utc']
    gradients=[]
    for name,r in [*train['fits'].items(),('full',full['fit'])]:
        model=read('models/'+name+'.json')
        assert r['sha256']==sha('models/'+name+'.json') and digest(model)==r['sha'] and r['repeat_exact']
        assert digest(model['theta'])==r['theta']
        assert r['indices']==(digest(list(range(551))) if name=='full' else iso['folds'][name]['A']['sha'])
        assert set(model['heads'])==set(map(str,range(5)))
        for m,obj in r['fits'].items():
            assert obj['params']==digest(model['heads'][m])
            gradients.append(obj['finite_max'])
    assert len(gradients)==55 and max(gradients)<.00002
    for name,item in full['models'].items():
        p='models/'+name+'.json';m=read(p)
        assert item['sha']==sha(p) and m['recipe']==menu[item['index']]==item['recipe']
        assert m['theta']==model['theta'] and set(m['heads'])=={str(m['recipe'][0])}
        k=str(m['recipe'][0]);assert m['heads'][k]==model['heads'][k]
    proof={}
    for scope,runs in report['metrics'].items():
        for name,hit in runs.items():
            assert digest(coord[scope][name])==hit['coords']
            proof[scope+'|'+name]=hit['coords']
    for version,p in complete['standard_library'].items():
        assert p==read('standalone-'+version+'.json')
        assert p['coordinates']==digest(proof) and p['proof']==proof
        assert p['tested']==p['equal']==2204*(len(lock['frozen'])+2) and p['calls']==2204

    base=W/'controls/control.json'
    controls=read(base)['controls']
    refs=['ref61-rule53','Q-18651','ref61-raw','ref61-p5_N']
    rows=list(csv.DictReader((D/'counts.csv').open(encoding='utf-8-sig')))
    mapped={(r['method'],r['scheme']+'.'+r['part'],r['fold'],r['level']):r for r in rows}
    assert len(rows)==len(mapped)
    count=fractions=0
    all_rows=[HEADERS+['level','TP','FP','FN','TN','outside','precision','recall','F1','FPR','D','M1_M6']]
    gap=[HEADERS+['policy','metric','result','limit','margin','pass','TP_missing_at_fixed_denominator','FP_excess_at_fixed_denominator']]
    diff=[HEADERS+['reference',*METS]]
    structure=[HEADERS+['D','M1_M6','outside',*METS]]
    for scope,runs in report['metrics'].items():
        scheme,part=scope.split('.')
        comparison={r:controls[r][scope] for r in refs}
        for tag,stats in comparison.items():
            assert sum25(stats['folds'])==tuple(stats['total'])
        for name,stats in runs.items():
            tag='XJ-'+name
            assert sum25(stats['folds'])==tuple(stats['total'])
            if part=='C':
                choices=lock['nested'][name[-1]][scheme] if name.startswith('nested_') else [int(name)]*5
                assert all(tuple(v)==grids[scheme][j][choices[j]] for j,v in enumerate(stats['folds']))
            comparison[tag]=stats
        for tag,stats in comparison.items():
            status=[]
            for k,raw in [*enumerate(stats['folds']),('micro',stats['total'])]:
                seq=tuple(raw);val=scores(seq);gd,gm=limits(val);x=min(gd)>=0;y=min(gm)>=0
                status.append(x)
                ident=[tag,scope,k]
                structure.append([*ident,x,y,seq[24],*val])
                for level,v in zip(LEVELS,unpack(seq),strict=True):
                    out=seq[24] if level=='audit' else ''
                    z=metrics(v)
                    all_rows.append([*ident,level,*v,out,*z,x,y])
                    if tag in refs:continue
                    row=mapped[(tag,scope,str(k),level)]
                    for key,item in zip(['TP','FP','FN','TN','outside','precision','recall','f1','fpr'],[*v,out,*z],strict=True):
                        assert row[key]==('' if item is None else str(item)),(tag,scope,k,key)
                    assert row['pass_D']==str(x) and row['pass_M1_M6']==str(y)
                    assert row['min_gap_D']==str(min(gd)) and row['min_gap_M']==str(min(gm))
                    assert row['pass_if_one']==str(min((val[1]-F(1,2),*gd[1:]))>=0)
                    assert row['pass_if_iou']==str(min((val[2]-F(1,2),*gd[1:]))>=0)
                    count+=1;fractions+=sum(t is not None for t in z)
                for p,idx,threshold,margin in (
                 ('D',(0,3,4,5,6,7),(F(1,2),)*3+(F(2,5),)*3,gd),
                 ('M',(2,3,4,5,6,7),(F(11,20),F(29,50),F(13,20),F(7,20),F(3,10),F(1,5)),gm)):
                    for j,(i,limit,dist) in enumerate(zip(idx,threshold,margin,strict=True)):
                        t,f,n,r=unpack(seq)[i if i<5 else i-2]
                        short=max(0,math.ceil(limit*(2*t+f+n)/2)-t) if j<3 else ''
                        excess=max(0,f-math.floor(limit*(f+r))) if j>=3 else ''
                        assert (dist>=0)==(short==0 or excess==0)
                        gap.append([*ident,p+str(j+1),METS[i],val[i],limit,dist,dist>=0,short,excess])
                if tag in refs:continue
                for ref in refs:
                    baseline=comparison[ref]
                    refrow=baseline['total'] if k=='micro' else baseline['folds'][k]
                    diff.append([*ident,ref,*[a-b for a,b in zip(val,scores(tuple(refrow)),strict=True)]])
            assert sum(status[:5])==stats['passed_folds']
    assert count==len(rows)
    docs={'comparison.csv':table('comparison.csv',structure),'comparison-counts.csv':table('comparison-counts.csv',all_rows),
          'shortfalls.csv':table('shortfalls.csv',gap),'pairwise.csv':table('pairwise.csv',diff)}
    checks=dict(sha256=docs,version='1.0.0',registration=sha('registration.json'),start=sha('start.json'),
            lock=sha('lock.json'),score=sha('results.json'),train=sha('training.json'),weights=sha('full.json'),
            complete=sha('complete.json'),controls=sha(base),count_rows=count,fractions=fractions,
            grid_vectors=10*len(menu),rank_checks=30,gradient_checks=55*5,max_gradient_error=max(gradients),
            gaps=len(gap)-1,diffs=len(diff)-1,sums=len(structure)-1,all_rows=len(all_rows)-1)
    store('verified.json',json.dumps(checks,sort_keys=True,indent=2).encode()+b'\n')
    print('XJ arithmetic',checks)
if __name__=='__main__':main()
