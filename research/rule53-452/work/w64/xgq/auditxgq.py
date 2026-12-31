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
    assert sha(D/'start.json')=='3db3c0ed49ac0a3b002ca942242b1b88f2b5e708b181ee3f8b792f5a049a8773'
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
    expected=[[-1,k,0,0,0,0] for k in range(7)]+[list(t) for t in itertools.product(*map(range,(2,3,3,3,3,4)))]
    assert menu==expected and len(menu)==655 and start['count']==655
    assert sha(D/'menu.json')=='ff98373b15fba0dbf872129e1f7498bbd89fbcf802eface53b3e3b76f739359e'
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
                if j>=7:
                    parent=fold[6-menu[j][0]]
                    mode=menu[j][-1]
                    if mode in (1,2):assert v[16]>=parent[16] and v[17]>=parent[17]
                    if mode==0:assert v[16:20]==parent[16:20]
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
    anchors=[('xx','1208'),('xga','159'),('xgd','523'),('xz','2901'),('xge','15'),('xgj','799'),('xgn','81')]
    assert [(x,str(n)) for x,n in train['control']]==anchors
    expected={p+i:j for j,(p,i) in enumerate(anchors)}
    options=list(range(7,655))
    winner=select(matrix,'M',options)
    expected.update(new_M=winner)
    axes=[('parent',0,2),('shape',1,3),('votes',2,3),('guard',3,3),('gap',4,3),('mode',5,4)]
    for code,j,count in axes:
        for i in range(count):
            indexes=[k for k in options if menu[k][j]==i]
            expected[code+str(i)]=select(matrix,'M',indexes)
    for key,col,n in (axes[1],axes[2],axes[3],axes[-1]):
        for v in range(n):
            match=menu[winner].copy()
            match[col]=v
            expected['paired_'+key+str(v)]=menu.index(match)
    assert expected==lock['diagnostics']
    checks+=len(expected)
    synt=read('synthetic.json')
    for p,h in synt['files'].items():assert sha(D/p)==h
    assert synt['decisions']==len(menu)*synt['examples']==9170 and synt['direct']==98
    assert synt['long_signals']==2 and synt['training']['alternatives']>0
    for p in synt['witness'].values():
        assert (p['trials'],p['positions'],p['branches'],p['changes'],p['menu'])==(56466,180708,6912,180,655)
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
    maxdiff=maxgrad=0.;isolated=0;partial_ledger={};committee_parts=0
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
        partial=model.pop('partial')
        predecessor=read(W/'xgn/progress'/(tag+'.json'))
        assert predecessor['sha256']==detail['sha_xgn']==sha(W/'xgn/models'/(tag+'.json'))
        assert predecessor['details']=={k:v for k,v in detail.items() if k not in ('sha_xgn','partial')}
        assert model==read(W/'xgn/models'/(tag+'.json'))
        stats=detail['partial'];primary,policies=partial
        assert stats['seen']==len(ids)==sum(stats['classes']) and stats['eligible']<=len(ids)
        assert digest(partial)==stats['fit']
        assert len(stats['blocks'])==len(set(groups[i] for i in ids))
        assert len(primary)==4 and len(policies)==len(stats['policies'])==3
        if tag=='full':assert stats['classes']==[139,356,56]
        def verify_task(note,dim,q,pen,body=None):
            nonlocal maxgrad,maxdiff
            if note is None:
                assert body is None
                return
            assert note['n']>0 and note['d']==dim and note['out']==q and note['lambda2']==pen
            assert note['loss']<=note['before']+1.e-8 and note['scalar_error']<5.1e-11 and note['gradient']<1.e-7
            maxgrad=max(maxgrad,note['gradient']);maxdiff=max(maxdiff,note['scalar_error'])
            if body is not None:
                assert digest(body)==note['coeff']
                mu,scale,coefs=body
                assert len(mu)==len(scale)==dim and len(coefs)==q and all(len(row)==dim for row in coefs)
                assert mu[0]==0. and scale[0]==1./4096.
                assert all(a>0 for a in scale)
        def verify_committee(q,subset,omitted,master=False):
            nonlocal isolated,committee_parts
            assert q['inside']==digest(subset) and q['excluded']==digest(omitted)
            assert q['sizes']==[len(subset),len(omitted)] and q['intersections']==0
            clustered=sorted({components[i] for i in subset})
            order={t:h%3 for h,t in enumerate(clustered)}
            assert q['assigned']==digest(list(order.items()))
            assert not set(clustered)&{components[i] for i in omitted}
            assert len(q['committee'])==4
            if master:assert digest(primary)==q['parameters']
            for index,record in enumerate(q['committee']):
                j=index-1
                take=[i for i in subset if order[components[i]]!=j]
                skip=[i for i in subset if order[components[i]]==j]
                assert record['removed']==digest(skip) and record['indices']==digest(take) and record['jackknife']==j
                assert record['skipped']==len(skip) and record['n']==len(take)
                assert record['components']==len({components[i] for i in take})
                assert not {components[i] for i in take}&{components[i] for i in skip+omitted}
                if master and j==-1:assert record['local']==stats['classes'][2]
                for k,dim in enumerate((34,23)):
                    note=record['parameters'][k]
                    assert record['local']==record['used'][k]+record['excluded'][k]
                    assert (note is None)==(record['used'][k]==0)
                    if note:assert 0<record['positive'][k]<note['n']
                    if master:assert (primary[index][k] is None)==(note is None)
                    verify_task(note,dim,1,12.,primary[index][k] if master else None)
                isolated+=int(bool(skip or omitted));committee_parts+=1
        verify_committee(stats['full'],ids,[],True)
        for q in stats['blocks']:
            inside=[i for i in ids if groups[i]!=q['part']]
            omitted=[i for i in ids if groups[i]==q['part']]
            verify_committee(q,inside,omitted)
        for h,rec in zip(policies,stats['policies'],strict=True):
            count=rec['groups']
            assert len(count)==3 and all(len(z)==4 for z in count)
            assert sum(map(sum,count))==rec['n']<=stats['eligible']
            assert all(sum(row)<=n for row,n in zip(count,stats['classes'],strict=True))
            assert rec['enabled']==(h is not None)==bool(sum(count[0]) and sum(count[2]))
            if rec['role']:assert rec['role']['n']==sum(count[0])+sum(count[2])
            if rec['action']:assert rec['action']['n']==rec['n']
            verify_task(rec['role'],48,1,32.,h[0] if h else None)
            verify_task(rec['action'],48,2,48.,h[1] if h else None)
        partial_ledger[tag]=dict(classes=stats['classes'],eligible=stats['eligible'],
                                 counts=[p['groups'] for p in stats['policies']],
                                 enabled=[p['enabled'] for p in stats['policies']],
                                 active_tasks=sum(p['enabled'] for p in stats['policies']))
        fitted=model.pop('witness')
        assert model==read(W/'xgj/models'/(tag+'.json'))
        hist=read(W/'xgj/training.json')['folds'][tag] if tag!='full' else read(W/'xgj/full.json')['complete_train']
        assert hist['sha256']==detail['sha_xgj']==sha(W/'xgj/models'/(tag+'.json'))
        assert hist['details']=={k:v for k,v in detail.items() if k not in ('sha_xgj','conditional','sha_xgn','partial')}
        assert detail['pooled']['rows']==len(ids)
        assert digest(model.pop('tables'))==detail['pooled']['tables']['table']
        model.pop('letters')
        reference=read(W/'xge/models'/(tag+'.json'))
        assert model==read(W/'xz/models'/(tag+'.json'))==read(W/'xgd/models'/(tag+'.json'))
        assert model=={key:t for key,t in reference.items() if key!='benefit'}
        proof=detail['original'];info=detail['conditional']
        assert info['seen']==len(ids)==info['rows']+info['excluded']
        assert 0<info['starts']<=info['rows'] and info['starts']<=info['alternatives']<=16*info['starts']
        assert 0<=info['fallback']<=info['rows']
        assert len(fitted)==len(info['training'])==3
        for a,byaxis in enumerate(info['training']):
            assert len(byaxis)==len(fitted[a])==2
            for b,details in enumerate(byaxis):
                assert details['ridge']==(32.,160.)[b]
                for family,task in enumerate(('gate','geometry')):
                    p=details[task]
                    assert p['coeff']==digest(fitted[a][b][family])
                    assert p['n']==info['rows' if not family else 'alternatives']
                    assert p['d']==((44,64,99),(35,55,90))[family][a]
                    assert all(len(row)==p['d'] for row in fitted[a][b][family])
                    assert p['loss']<=p['before']+1.e-8 and p['scalar_error']<5.1e-11 and p['gradient']<1.e-7
                    maxgrad=max(maxgrad,p['gradient']);maxdiff=max(maxdiff,p['scalar_error'])
        for block in detail['pooled']['parts']:
            k=block['k'];inside=[i for i in ids if groups[i]!=k];outside=[i for i in ids if groups[i]==k]
            assert block['inside']==digest(inside) and block['excluded']==digest(outside) and not block['overlap']
            assert not {components[i] for i in inside}&{components[i] for i in outside}
            isolated+=1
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
        elig[tag]=dict(core=len(ids),rows=info['rows'],skipped=info['excluded'],fallback=info['fallback'],
           alternatives=info['alternatives'],variable=info['starts'],allowed=r['allowed'],mixed=r['aux'])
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
                if j>=7 and menu[j][-1]==0:
                    assert values[16:20]==group[str(6-menu[j][0])]['folds'][k][16:20]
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
        assert std['direct']==2204 and std['equal']==std['policy_verified']==(len(lock['frozen'])+2)*2204
        for label,group in report['metrics'].items():
            for j,run in group.items():assert std['details'][label+'|'+j]==run['coords']
    assert committee_parts==184 and len(partial_ledger)==11
    proof=dict(anchor_coordinates=28,committee_parts=committee_parts,partial=partial_ledger,real_word_changes_per_python=std['word_outputs'],verified_exclusions=isolated,eligible=elig,fold_reports_checked=term,all_C_combinations=6550,
               exact_rank_checks=checks,exact_csv_rows=len(seen),max_gradient_error=maxgrad,max_direct_error=maxdiff,
               complete=sha(D/'complete.json'),results=sha(D/'results.json'),controls=anchors,source=sha(Path(__file__)))
    out=(json.dumps(proof,sort_keys=True,ensure_ascii=False,separators=(',',':'))+'\n').encode()
    note=D/'audit.json'
    if not note.exists():
        with note.open('xb') as f:f.write(out)
    assert out==note.read_bytes()
    print('XGQ audit',sha(note),'rank checks',checks,'rows',len(seen),'coefficient tests',maxgrad,maxdiff)
if __name__=='__main__':main()
