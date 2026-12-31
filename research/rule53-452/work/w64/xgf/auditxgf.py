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
    expected=[[k,-1,0,0,0] for k in range(2)]+[list(t) for t in itertools.product(*map(range,(2,25,4,5,3)))]
    assert menu==expected and len(menu)==3002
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
                assert v[16:20]==fold[menu[j][0]][16:20]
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
    anchors=[('xx','1208'),('xga','159')]
    expected={p+i:j for j,(p,i) in enumerate(anchors)}
    options=list(range(2,len(menu)))
    choose=lambda pred:select(matrix,'M',[j for j in options if pred(*menu[j])])
    winner=select(matrix,'M',options)
    expected['new_M']=winner
    expected['one_M']=choose(lambda c,l,b,t,d:t==0)
    expected['many_M']=choose(lambda c,l,b,t,d:t!=0)
    kind=lambda l:0 if l==0 else (l+5)//6
    for i in range(5):expected['kind'+str(i)]=choose(lambda c,l,b,t,d:kind(l)==i)
    for i in range(2):expected['gate'+str(i)]=choose(lambda c,l,b,t,d:c==i)
    c,l,b,t,d=menu[winner]
    for i in range(5):expected['cost'+str(i)]=menu.index([c,l,b,i,d])
    expected['other_gate']=menu.index([1-c,l,b,t,d])
    expected['previous_law']=menu.index([c,0,b,t,d])
    c,l,b,t,d=menu[expected['many_M']]
    expected['many_paired_one']=menu.index([c,l,b,0,d])
    assert expected==lock['diagnostics']
    checks+=len(expected)
    synt=read('synthetic.json')
    for p,h in synt['files'].items():assert sha(D/p)==h
    for p in synt['finite'].values():assert p['maximum_error']<1.e-8 and p['schedules']==200 and p['posteriors']==40
    tags={**train['folds'],'full':full['complete_train']}
    assert len(tags)==11
    maxdiff=maxgrad=0.
    for tag,metadata in tags.items():
        assert metadata==read('progress/'+tag+'.json') and metadata['twice']
        assert sha(D/'models'/(tag+'.json'))==metadata['sha256']
        detail=metadata['details']
        assert detail['original_hashes']==[sha(W/prev/'models'/(tag+'.json')) for prev in ['xp','xm','xx','xga']]
        model=read('models/'+tag+'.json')
        trained=model.pop('setpost')
        assert model==read(W/'xx/models'/(tag+'.json'))
        prev=read(W/'xga/training.json')['folds'][tag] if tag!='full' else read(W/'xga/full.json')['complete_train']
        assert digest(prev['details'])==detail['xga']
        proof=detail['fit'];r=proof['ranks']
        cond=detail['sets'];info=cond['fit'];inner=cond['inner']
        assert info['coefficients']==digest(trained)
        assert [q['ridge'] for q in info['details']]==[2.,12.]
        assert info['dim']==42 and info['max_parts']<=10
        assert info['rows']==sum(o['positive']-o['missed_rows'] for o in inner)
        assert abs(info['expected_marks']-sum(o['annotations']-o['unmapped'] for o in inner))<1.e-7
        for h,p in zip(info['details'],trained,strict=True):
            assert h['model']==digest(p)
            maxgrad=max(maxgrad,h['gradient_test'])
            maxdiff=max(maxdiff,h['check'],h['norm_check'],h['marginal_check'])
        for rank,test in zip(proof['inner'],inner,strict=True):
            assert rank['k']==test['k'] and test['excluded']==rank['excluded']
            assert test['intersection']==0 and rank['rank']['ids']==test['fit']
            assert test['rank_proof']==digest(rank['rank']) and test['rank']==rank['rank']['checks'][1]['coefficients']
        if tag!='full':
            prefit=pre['schemes'][tag[:-1]][int(tag[-1])]
            assert prefit['ids']==r['kept'] and prefit['aux']==r['allowed']
            for expected,observed in zip(prefit['inner'],proof['inner'],strict=True):
                assert expected['ids']==observed['rank']['kept'] and expected['n_aux']==observed['rank']['allowed']
        else:
            assert r['allowed']==395 and [q['rank']['allowed'] for q in proof['inner']]==pre['fit_full_exclusions']
        assert all(r0['intersection']==0 and r0['v19_used']==0 for r0 in [r]+[q['rank'] for q in proof['inner']])
        ranks=[r]+[q['rank'] for q in proof['inner']]
        elig[tag]=dict(core=r['core_n'],core_mixed=r['core'],allowed=r['allowed'],mixed=r['aux'],positive=info['rows'],multi=sum(z['multi'] for z in inner),annotations=sum(z['annotations'] for z in inner),partial=sum(z['partial'] for z in inner),regions=info['intervals'],omitted_rows=sum(t['missed_rows'] for t in inner),omitted_spans=sum(t['unmapped'] for t in inner),
                       inner=[(x['allowed'],x['aux']) for x in ranks[1:]])
        for part in [x['checks'] for x in ranks]+[q['details'] for q in proof['interval']]:
            for val in part:
                maxgrad=max(maxgrad,val['gradient_test'])
                maxdiff=max(maxdiff,val.get('check',val.get('max_error')))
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
                assert values[16:20]==group[str(menu[j][0])]['folds'][k][16:20]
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
        assert std['reduced']==std['direct']==2204 and std['equal']==std['answer_preserved']==(len(lock['frozen'])+2)*2204
        for label,group in report['metrics'].items():
            for j,run in group.items():assert std['details'][label+'|'+j]==run['coords']
    proof=dict(anchor_coordinates=8,eligible=elig,fold_reports_checked=term,all_C_combinations=30020,
               exact_rank_checks=checks,exact_csv_rows=len(seen),max_gradient_error=maxgrad,max_direct_error=maxdiff,
               complete=sha(D/'complete.json'),results=sha(D/'results.json'),controls=anchors,source=sha(Path(__file__)))
    out=(json.dumps(proof,sort_keys=True,ensure_ascii=False,separators=(',',':'))+'\n').encode()
    note=D/'audit.json'
    if not note.exists():
        with note.open('xb') as f:f.write(out)
    assert out==note.read_bytes()
    print('XGF audit',sha(note),'rank checks',checks,'rows',len(seen),'coefficient tests',maxgrad,maxdiff)
if __name__=='__main__':main()
