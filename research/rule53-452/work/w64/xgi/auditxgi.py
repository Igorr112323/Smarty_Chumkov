"""Post-run arithmetic and SHA checker. No training, evaluator, corpus access, or selection writes."""
import json,hashlib,struct,csv,sys,itertools,collections
from fractions import Fraction as F
from pathlib import Path
D=Path(__file__).resolve().parent
W=D.parent
assert sys.dont_write_bytecode and sys.flags.no_site and sys.flags.isolated and __debug__
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads((D/p).read_bytes())
def digest(x):
    return hashlib.sha256(json.dumps(x,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode('utf8')).hexdigest()
def plus(rows):
    return [sum(v) for v in zip(*rows,strict=True)]
def div(t,d):return F(t,d) if d else F(0)
def metrics(v):
    assert len(v)==25 and all(isinstance(x,int) and x>=0 for x in v)
    out=[]
    for i in range(6):
        t,p,n,b=v[i*4:i*4+4]
        out.append((div(t,t+p),div(t,t+n),div(2*t,2*t+p+n),div(p,p+b) if i>=3 else None))
    return out
def profile(v):
    m=metrics(v)
    f,b,j,g,h=[z[2] for z in m[:5]]
    q,r,s=[z[3] for z in m[3:]]
    Dm=(f-F(1,2),g-F(1,2),h-F(1,2),F(2,5)-q,F(2,5)-r,F(2,5)-s)
    Mm=(j-F(11,20),g-F(29,50),h-F(13,20),F(7,20)-q,F(3,10)-r,F(1,5)-s)
    dshort=sum(min(v,0) for v in Dm)
    mshort=sum(min(v,0) for v in Mm)
    w=3*f+4*g+h+2*j+b-q-r
    return [dshort,min(Dm),w,j,b,h,-q,-r,mshort,min(Mm)]
ORDER={'M':(0,8,9,2,1),'S':(0,1,2,3,4,5,6,7),'W':(0,2,1,3,6,7)}
def select(matrix,policy,idx=None,conservative=False):
    options=range(len(matrix)) if idx is None else idx
    if conservative:
        options=[i for i in options if matrix[i][6]>=-F(7,20) and matrix[i][7]>=-F(3,10)]
    return max(options,key=lambda i:tuple(matrix[i][k] for k in ORDER[policy]),default=None)
def merge(matrix):
    return [[min(x) for x in zip(*rows,strict=True)] for rows in zip(*matrix,strict=True)]
def main():
    lock=read('lock.json');menu=read('menu.json')['menu']
    start=read('start.json');train=read('training.json');full=read('full.json')
    report=read('results.json');complete=read('complete.json');pre=read('isolation.json')
    assert sha(D/'start.json')==lock['start']==complete['start']==pre['start']
    assert sha(D/'full.json')==complete['models']
    assert sha(D/'results.json')==full['results']==complete['results']
    assert sha(D/'counts.csv')==full['counts']
    assert sha(D/'lock.json')==report['lock']
    assert sha(D/'menu.json')==start['menu']
    assert sha(D/'training.json')==lock['training']
    assert sha(D/'isolation.json')==train['isolation']==complete['isolation']
    assert sha(D/'registration.json')==start['registration']
    assert sha(D/'plan.md')==start['plan']
    assert sha(D/'local/coords.json')==report['local_coords']
    assert not complete['held_access'] and not complete['val_access'] and complete['splits']==['train']
    for p,h in start['inputs'].items():assert sha(W/p)==h
    expected=[[-1,k,0,0,0,0,0] for k in range(5)]+[list(t) for t in itertools.product(*map(range,(2,6,4,3,3,3,4)))]
    assert menu==expected and len(menu)==5189
    for idx,spec in lock['definitions'].items():assert menu[int(idx)]==spec
    grid={};agg=[];elig={};checks=0;term=0
    for s in ['v7','gkf']:
        raw=D/'local'/('C_'+s+'.i4')
        assert sha(raw)==lock['grid'][s]
        stream=list(struct.iter_unpack('<25i',raw.read_bytes()))
        assert len(stream)==len(menu)*5
        arr=[stream[k*len(menu):(k+1)*len(menu)] for k in range(5)]
        grid[s]=arr
        for k,fold in enumerate(arr):
            for j,v in enumerate(fold):
                if j>=5:
                    parent=fold[(1,4)[menu[j][0]]]
                    mode=menu[j][-1]
                    if mode==1:assert v[16]>=parent[16] and v[17]>=parent[17]
                    if mode==2:assert v[16]<=parent[16] and v[17]<=parent[17]
                    if mode==3:assert v[16:20]==parent[16:20]
            m=[profile(v) for v in fold]
            for p in ('M','S'):
                assert select(m,p)==lock['nested'][p][s][k];checks+=1
        totals=[plus(vv) for vv in zip(*arr,strict=True)]
        for j,v in lock['C'][s].items():assert totals[int(j)]==v
        agg.append([profile(v) for v in totals])
    matrix=merge(agg)
    for p in ['M','S','W']:
        assert select(matrix,p)==lock['chosen'][p];checks+=1
    assert select(matrix,'S',conservative=True)==lock['chosen']['filtered'];checks+=1
    anchors=[('xx','1208'),('xga','159'),('xz','2901'),('xgd','523'),('xge','15')]
    assert [(x,str(n)) for x,n in train['control']]==anchors
    expected={p+i:j for j,(p,i) in enumerate(anchors)}
    options=list(range(5,len(menu)))
    winner=select(matrix,'M',options)
    expected['new_M']=winner
    for code,j,count in [('view',1,3),('parent',0,2),('mode',6,4)]:
        for i in range(count):
            indexes=[k for k in options if (menu[k][j]//2 if j==1 else menu[k][j])==i]
            expected[code+str(i)]=select(matrix,'M',indexes)
    for key,col,n in [('view',1,3),('parent',0,2),('mode',6,4),('local',5,3),('switch',4,3)]:
        for v in range(n):
            match=menu[winner].copy()
            match[col]=v if col!=1 else 2*v+match[col]%2
            expected['paired_'+key+str(v)]=menu.index(match)
    assert expected==lock['diagnostics']
    checks+=len(expected)
    synt=read('synthetic.json')
    for p,h in synt['files'].items():assert sha(D/p)==h
    assert synt['cases']==len(menu)*synt['examples'] and synt['alternatives']>0
    for p in synt['finite'].values():
        assert p['costs']==3200 and p['protected_increase']==546 and p['all_tokens']==151
    assert sha(D/'auxiliary.json')==train['auxiliary']
    aux=read('auxiliary.json')
    for name,data in [('isolation',pre),('auxiliary',aux)]:
        a=read(W/'xz'/(name+'.json'))
        assert data['start']==sha(D/'start.json') and {k:z for k,z in a.items() if k!='start'}=={k:z for k,z in data.items() if k!='start'}
    folds=read('local/fold-indices.json')
    components=folds['groups'];index=folds['splits']
    assert len(components)==551 and len(set(components))==533
    assert set(index)=={'gkf','v7'} and all(len(x)==551 for x in index.values())
    for s,f in index.items():
        assert all(len({f[i] for i,r in enumerate(components) if r==h})==1 for h in set(components))
    tags={**train['folds'],'full':full['complete_train']}
    assert len(tags)==11
    maxdiff=maxgrad=0.;isolated=0
    for tag,metadata in tags.items():
        assert metadata==read('progress/'+tag+'.json') and metadata['twice']
        assert sha(D/'models'/(tag+'.json'))==metadata['sha256']
        scheme='v7' if tag=='full' else tag[:-1]
        groups=index[scheme]
        if tag=='full':
            ids=list(range(551))
        else:
            k=int(tag[-1])
            ids=[i for i,z in enumerate(groups) if z not in (k,(k+1)%5)]
            cal=[i for i,z in enumerate(groups) if z==(k+1)%5]
            test=[i for i,z in enumerate(groups) if z==k]
            for role,t in zip('ACT',(ids,cal,test),strict=True):
                rec=pre['folds'][tag][role]
                assert rec==dict(rows=len(t),indices=digest(t),components=len({components[i] for i in t}))
        assert metadata['n']==len(ids) and metadata['fit_rows']==digest(ids)
        detail=metadata['details']
        prev=read(W/'xz/training.json')['folds'][tag] if tag!='full' else read(W/'xz/full.json')['complete_train']
        assert prev['details']==detail['original'] and detail['sha_xz']==prev['sha256']==sha(W/'xz/models'/(tag+'.json'))
        model=read('models/'+tag+'.json')
        trained=model.pop('joint')
        reference=read(W/'xge/models'/(tag+'.json'))
        assert model==read(W/'xz/models'/(tag+'.json'))==read(W/'xgd/models'/(tag+'.json'))
        assert model=={key:t for key,t in reference.items() if key!='benefit'}
        proof=detail['original'];info=detail['structural']
        assert info['coefficients']==digest(trained)
        assert info['all_rows']==len(ids)==info['rows']+info['skipped']==sum(info['targets'])+info['skipped']
        assert info['all_indices']==digest(ids)
        assert info['dimensions']==[22,18,47,24] and 1<=info['max_positive']<=8
        assert 0<=info['low']<=info['rows']<=info['actions']<=8*info['rows']
        assert len(trained)==len(info['details'])==6
        for j,p in enumerate(info['details']):
            assert p['ridge']==[24.,128.][j%2] and p['view']==j//2 and p['index']==j
            assert p['model']==digest(trained[str(j)])
            assert p['n_features']==(40 if j<2 else 111) and p['iterations']<=500 and p['loss']<=p['initial']+1.e-8
            assert all(len(b)==p['n_features'] for b in trained[str(j)])
            assert p['check']<1.e-9 and p['gradient_test']<2.e-5
            maxgrad=max(maxgrad,p['gradient_test']);maxdiff=max(maxdiff,p['check'])
        def verify_inner(t,base,nesting=0):
            nonlocal isolated
            k=t['part'];q=[i for i in base if groups[i]!=k];u=[i for i in base if groups[i]==k]
            assert t['inside']==digest(q) and t['excluded']==digest(u)
            assert t['n']==len(q) and t['held']==len(u) and t['overlap']==0
            assert not set(components[i] for i in q)&set(components[i] for i in u)
            isolated+=1
            if nesting:
                for item in t['parent']['inner']:verify_inner(item,q)
                assert t['parent']['unchanged_labels'] and t['parent']['compared']==len(u)
            return q,u
        panels=[(proof['localization'],ids)]
        seen=[]
        for t in proof['first_level']:
            sub,omit=verify_inner(t,ids,1);seen.extend(omit)
            panels.append((t['parent']['auxiliary'],sub))
        for t in proof['parent']['inner']:verify_inner(t,ids)
        assert sorted(seen)==ids
        for fit,rows in panels:
            r=fit['ranks']
            assert r['ids']==digest(rows) and r['core_n']==len(rows)
            assert r['intersection']==r['v19_used']==0 and r['aux']<=r['allowed']
            for h in fit['inner']:
                inside=[i for i in rows if groups[i]!=h['k']]
                skipped=[i for i in rows if groups[i]==h['k']]
                assert h['excluded']==digest(skipped) and h['excluded_n']==len(skipped)
                p=h['rank']
                assert p['ids']==digest(inside) and p['intersection']==p['v19_used']==0
                assert 0<=p['aux']<=p['allowed']<=r['allowed']
                isolated+=1
        r=proof['localization']['ranks']
        if tag=='full':assert r['allowed']==395
        else:
            a=aux['schemes'][scheme][int(tag[-1])]
            assert a['ids']==r['kept'] and a['aux']==r['allowed']
        elig[tag]=dict(core=len(ids),rows=info['rows'],skipped=info['skipped'],low=info['low'],
           actions=info['actions'],max_options=info['max_positive'],targets=info['targets'],
           positive_targets=sum(info['targets'][1:]),allowed=r['allowed'],mixed=r['aux'])
    coords=read('local/coords.json')
    keys=['coverage','one','iou','tokens','answers','audit']
    assert report['levels']==keys
    backup={n:read(W/family/'results.json')['metrics'] for n,(family,num) in enumerate(anchors)}
    seen=set()
    for label,group in report['metrics'].items():
        s,role=label.split('.')
        expected={str(i) for i in lock['frozen']}|{'nested_M','nested_S'}
        assert set(group)==expected
        assert all(group[str(j)]==backup[j][label][num] for j,(family,num) in enumerate(anchors))
        for name,res in group.items():
            assert digest(coords[label][name])==res['coords']
            assert len(coords[label][name])==551 and len(res['folds'])==5
            total=res['total']
            assert total==plus(res['folds'])
            assert total[0]+total[2]==total[8]+total[10]==213 and sum(total[12:16])==20836 and sum(total[16:20])==551
            assert sum(total[20:24])==5754 and total[12]+total[14]==7498 and total[16]+total[18]==195
            for k,values in enumerate(res['folds']):
                j=lock['nested'][name[-1]][s][k] if name.startswith('nested') else int(name)
                if j>=5 and menu[j][-1]==3:
                    assert values[16:20]==group[str((1,4)[menu[j][0]])]['folds'][k][16:20]
                if role=='C':assert values==list(grid[s][k][j])
                term+=1
    with (D/'counts.csv').open(encoding='utf-8-sig',newline='') as f:
        for row in csv.DictReader(f):
            key=tuple(row[t] for t in ('method','scheme','part','fold','level'))
            assert key not in seen;seen.add(key)
            label=row['scheme']+'.'+row['part']
            stat=report['metrics'][label][row['method'][4:]]
            v=stat['total'] if row['fold']=='micro' else stat['folds'][int(row['fold'])]
            level=keys.index(row['level'])
            a=level*4
            assert [int(row[q]) for q in ['TP','FP','FN']]==v[a:a+3]
            assert row['TN']==('' if level<3 else str(v[a+3]))
            for column,ratio in zip(['precision','recall','f1','fpr'],metrics(v)[level]):
                assert row[column]==('' if ratio is None else str(ratio))
            assert row['outside']==('' if level!=5 else str(v[24]))
    assert len(seen)==(len(lock['frozen'])+2)*4*6*6
    for name,h in full['models'].items():
        assert sha(D/'models'/(name+'.json'))==h
        assert read('models/'+name+'.json')['recipe']==menu[int(name[4:])]
    for v in ('3.10.11','3.12.14'):
        std=read('standalone-'+v+'.json')
        assert std==complete['standard_library'][v]
        assert std['reduced']==std['direct']==2204 and std['equal']==std['policy_verified']==(len(lock['frozen'])+2)*2204
        for label,group in report['metrics'].items():
            for j,run in group.items():assert std['details'][label+'|'+j]==run['coords']
    proof=dict(anchor_coordinates=20,verified_exclusions=isolated,eligible=elig,fold_reports_checked=term,all_C_combinations=51890,
               exact_rank_checks=checks,exact_csv_rows=len(seen),max_gradient_error=maxgrad,max_direct_error=maxdiff,
               complete=sha(D/'complete.json'),results=sha(D/'results.json'),controls=anchors,source=sha(Path(__file__)))
    out=(json.dumps(proof,sort_keys=True,ensure_ascii=False,separators=(',',':'))+'\n').encode()
    note=D/'audit.json'
    if not note.exists():
        with note.open('xb') as f:f.write(out)
    assert out==note.read_bytes()
    print('XGI audit',sha(note),'rank checks',checks,'rows',len(seen),'coefficient tests',maxgrad,maxdiff)
if __name__=='__main__':main()
