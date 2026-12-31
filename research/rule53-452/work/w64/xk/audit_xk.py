"""Checksums, rational target deficits, selection replay, and an open-only research table.
Only the frozen XK outputs are read. No additional model inference or dataset loading.
"""
from pathlib import Path
import csv,io,os,sys,itertools
W=Path(os.environ['WORK64']);D=Path(__file__).resolve().parent
sys.path.insert(0,str(W))
from flow64 import *
from fractions import Fraction as R
assert D==W/'xk' or W/'xk/replay' in D.parents
OUT=D/'audit'
def export(p,rows):
    data=io.StringIO();writer=csv.DictWriter(data,fieldnames=list(rows[0]),lineterminator='\n')
    writer.writeheader();writer.writerows(rows)
    return save_bytes(p,data.getvalue().encode('utf-8-sig'))
def f(n,d):return R(n,d) if d else R(0)
def counts(v):
    a=[]
    for k in range(6):
        start=k*4
        p,q,n,t=map(int,v[start:start+4])
        assert min(p,q,n,t)>=0
        if k<3:assert t==0
        a.append((f(p,p+q),f(p,p+n),f(2*p,2*p+q+n),f(q,q+t) if k>=3 else None))
    return a
spec=[('D1',0,2,R(1,2)),('D2',3,2,R(1,2)),('D3',4,2,R(1,2)),('D4',3,3,R(2,5)),('D5',4,3,R(2,5)),('D6',5,3,R(2,5)),
      ('D1:1',1,2,R(1,2)),('D-IoU',2,2,R(1,2)),('M1',2,2,R(11,20)),('M2',3,2,R(29,50)),('M3',4,2,R(13,20)),
      ('M4',3,3,R(7,20)),('M5',4,3,R(3,10)),('M6',5,3,R(1,5))]
def margins64(v):
    a=counts(v)
    for rule,k,m,limit in spec:
        p,q,r,t=map(int,v[4*k:4*k+4])
        value=a[k][m]
        denom=2*p+q+r if m==2 else q+t
        if m==2:
            diff=value-limit
            needed=(limit.numerator*denom+2*limit.denominator-1)//(2*limit.denominator)
            missing=max(0,needed-p);cap=excess=None
        else:
            diff=limit-value
            cap=(limit.numerator*denom)//limit.denominator
            missing=needed=None;excess=max(0,q-cap)
        if denom:assert (diff>=0)==(not missing and not excess)
        yield dict(rule=rule,metric=('F1' if m==2 else 'FPR'),unit=LEVELS[k],TP=p,FP=q,FN=r,TN=t if k>=3 else None,
              outside=int(v[24]) if k==5 else None,numerator=2*p if m==2 else q,denominator=denom,
              op='>=' if m==2 else '<=',threshold=str(limit),value=str(value),signed_gap=str(diff),passed=diff>=0,
              required_TP=needed,missing_TP=missing,allowed_FP=cap,excess_FP=excess)
def rank_choices(arrays,inds,policies):
    # All ranks are recomputed as fractions without the floating prefilter.
    best={name:None for name in policies};pick_ids=best.copy();seen=set()
    for j in inds:
        v=tuple(tuple(map(int,x[j])) for x in arrays)
        if v in seen:continue
        seen.add(v)
        raw=[unvec(u) for u in v]
        safe=all(20*u[13]<=7*(u[13]+u[15]) and 10*u[17]<=3*(u[17]+u[19]) for u in v)
        for pol in policies:
            if pol=='filtered' and not safe:continue
            key=rank63(raw,'S' if pol=='filtered' else pol)
            if best[pol] is None or key>best[pol]:
                best[pol]=key;pick_ids[pol]=j
    return pick_ids
def compare_C():
    arrays={s:np.fromfile(D/'local'/('C_'+s+'.i4'),dtype='<i4').reshape(5,6750,25) for s in ('v7','gkf')}
    assert all(int(a.min())>=0 for a in arrays.values())
    assert grid_sha(arrays)==locked['grid']
    totals=[z.sum(0,dtype=np.int64) for z in arrays.values()]
    policies=('M','S','W','filtered')
    picked=rank_choices(totals,range(4500),policies)
    assert picked==locked['chosen']
    assert set(locked['eligible'])=={i for i in picked.values() if i is not None}
    assert locked['diagnostics']['paired_base']==4500+picked['M']%2250
    assert locked['diagnostics']['paired_full']==picked['M']-picked['M']%9
    grid=[]
    for j,name in enumerate(('low','high','base')):
        bounds=range(j*2250,(j+1)*2250)
        m=rank_choices(totals,bounds,['M'])['M']
        assert locked['diagnostics'][name]==m
        tests=[all(common_gate(a[i])['pass_D'] for a in totals) for i in bounds]
        goals=[all(common_gate(a[i])['pass_M1_M6'] for a in totals) for i in bounds]
        iou=[tests[i%2250] and all(4*x[i,8]>=2*x[i,8]+x[i,9]+x[i,10] for x in totals) for i in bounds]
        grid.append(dict(level=name,cases=len(bounds),M=m,both_C_D=sum(tests),both_C_D_and_IoUhalf=sum(iou),both_C_M=sum(goals)))
    for s,a in arrays.items():
        for k in range(5):
            r=rank_choices([a[k]],range(4500),['M','S'])
            assert all(locked['nested'][pol][s][k]==i for pol,i in r.items())
        for name,stats in res['metrics'][s+'.C'].items():
            rows=locked['nested'][name[-1]][s] if name.startswith('nested') else [int(name)]*5
            assert all(list(map(int,a[k,i]))==stats['folds'][k] for k,i in enumerate(rows))
    return grid
def contracts():
    assert info['plan']==sha(D/'plan.md')==read(D/'registration.json')['plan']
    assert info['menu']==sha(D/'menu.json') and info['count']==6750
    assert locked['start']==sha(D/'start.json')==complete['start']
    assert locked['training']==sha(D/'training.json')
    assert res['lock']==sha(D/'lock.json')==full['lock']
    assert sha(D/'results.json')==full['results']==complete['results']
    assert sha(D/'full.json')==complete['models']
    assert sha(D/'counts.csv')==full['counts']
    assert sha(D/'local/coords.json')==res['local_coords']
    assert train['unchanged'] and full['unchanged']
    assert all(sha(W/p)==h for p,h in info['inputs'].items())
    assert complete['cross_version'] and set(complete['standard_library'])=={'3.10.11','3.12.14'}
    assert not complete['held_access'] and not complete['val_access'] and complete['splits']==['train']
    assert set(locked['frozen'])==set(locked['eligible'])|set(locked['diagnostics'].values())
    rep=[]
    for tag,r in list(train['folds'].items())+[('full',full['fit'])]:
        p=D/'models'/r['file'];m=read(p)
        assert sha(p)==r['sha256'] and digest(m)==r['sha']
        assert digest(m['theta'])==r['theta']
        assert r['repeat_exact'] and r['outside_A']==0
        if tag!='full':
            audit=read(D/'isolation.json')['partitions'][tag]['A']
            assert audit['sha']==r['indices'] and audit['n']==r['n']
        logs=r['loss']
        tests=[logs['whole'],logs['fraction'],*logs['presence'].values(),*logs['chain'].values()]
        rep.append(dict(fit=tag,rows=r['n'],parents=r['parents'],**r['counts'],contrasts=sum(r['counts'].values()),
           units=logs['units'],global_width=logs['dims'][0],local_width=logs['dims'][1],num_fits=len(tests),
           largest_gradient_check=max(q['check'] for q in tests),repeat=r['repeat_exact'],theta=r['theta'],model=r['sha256']))
    assert len(rep)==11
    for j in locked['frozen']:
        key='XK-'+str(j)
        file=D/'models'/(key+'.json')
        assert sha(file)==full['models'][key]
        view=read(file)
        recipe=read(D/'menu.json')['menu'][j]
        raw=read(D/'models/full.json');mode=str(recipe[0])
        assert view==dict(raw,recipe=recipe,heads={mode:raw['heads'][mode]})
    for version,q in complete['standard_library'].items():
        assert q==read(D/('standalone-'+version+'.json'))
        assert q['equal']==q['tested']==551*4*(len(locked['frozen'])+2)
    return rep
def all_counts():
    rows=list(csv.DictReader((D/'counts.csv').open(encoding='utf-8-sig')))
    lookup={(x['method'][3:],x['scheme']+'.'+x['part'],x['fold'],x['level']):x for x in rows}
    assert len(lookup)==len(rows)==(len(locked['frozen'])+2)*4*6*6
    targets=[];table=[]
    for scope,runs in res['metrics'].items():
        for name,stats in runs.items():
            assert stats['coords']==digest(coords[scope][name])
            assert stats['total']==[sum(c) for c in zip(*stats['folds'])]
            assert stats['passed_folds']==sum(common_gate(v)['pass_D'] for v in stats['folds'])
            for k,v in list(enumerate(stats['folds']))+[('micro',stats['total'])]:
                source=dict(method='XK-'+name,scheme=scope.split('.')[0],part=scope[-1],fold=str(k))
                assert all(isinstance(z,int) and z>=0 for z in v)
                observed=counts(v)
                for j,level in enumerate(LEVELS):
                    old=lookup[name,scope,str(k),level]
                    tp,fp,fn,tn=unvec(v)[j]
                    for field,number in zip(('TP','FP','FN','TN','precision','recall','f1','fpr'),(tp,fp,fn,tn,*observed[j])):
                        assert old[field]==('' if number is None else str(number))
                    assert old['outside']==(str(v[24]) if j==5 else '')
                tests=list(margins64(v))
                targets.extend({**source,**r} for r in tests)
                checks=common_gate(v)
                assert checks['pass_D']==all(r['passed'] for r in tests[:6])
                assert checks['pass_M1_M6']==all(r['passed'] for r in tests[-6:])
                table.append(dict(**source,D=checks['pass_D'],M=checks['pass_M1_M6'],D_passed_folds=stats['passed_folds'] if k=='micro' else None,
                             C=str(observed[0][2]),one=str(observed[1][2]),iou=str(observed[2][2]),token=str(observed[3][2]),
                             answer=str(observed[4][2]),ft=str(observed[3][3]),fa=str(observed[4][3]),fc=str(observed[5][3]),outside=v[24]))
    return rows,targets,table
def paired():
    m=str(locked['chosen']['M']);other=str(locked['diagnostics']['paired_base'])
    outputs=[]
    for scope,runs in res['metrics'].items():
        a,b=coords[scope][m],coords[scope][other]
        ap=runs[m]['total'];bp=runs[other]['total']
        summary=dict(scope=scope,M=m,base=other,changed=sum(x!=y for x,y in zip(a,b)),
            new=sum(bool(x) and not y for x,y in zip(a,b)),lost=sum(bool(y) and not x for x,y in zip(a,b)))
        for i,name in enumerate(LEVELS):
            for k,attr in enumerate(('TP','FP','FN','TN')):
                summary[name+'_'+attr]=ap[i*4+k]-bp[i*4+k] if k!=3 or i>=3 else None
            summary[name+'_F1']=str(counts(ap)[i][2]-counts(bp)[i][2])
            summary[name+'_FPR']=str(counts(ap)[i][3]-counts(bp)[i][3]) if i>=3 else None
        outputs.append(summary)
    return outputs

if __name__=='__main__':
    info=read(D/'start.json');locked=read(D/'lock.json');complete=read(D/'complete.json')
    train=read(D/'training.json');full=read(D/'full.json')
    res=read(D/'results.json');coords=read(D/'local/coords.json')
    rep=contracts()
    rows,targets,table=all_counts()
    contrasts=paired()
    print('Verified',len(rows),'raw rows',len(targets),'deficits',len(rep),'repeated trainings',now(),flush=True)
    print('Maximum observed derivative deviation',max(r['largest_gradient_check'] for r in rep),flush=True)
    print('Testing every pooled and independent selection by exact ranks',flush=True)
    grid=compare_C()
    tables={f+'.csv':export(OUT/(f+'.csv'),r) for f,r in [('training',rep),('summary',table),('deficits',targets),('paired',contrasts),('grid',grid)]}
    lock(OUT/'receipt.json',dict(utc=now(),plan=sha(D/'plan.md'),lock=sha(D/'lock.json'),proof=sha(D/'complete.json'),code=sha(Path(__file__)),
        tables=tables,cases_C=67500,counts=len(rows),deficits=len(targets),repeated_trainings=len(rep),
        exact_choices=True,assignments_of_same_open_core=2,scope='Open train. No authority for acceptance.'))
    print('XK audit certified',sha(OUT/'receipt.json'),flush=True)
    print('C',grid,flush=True)
    for row in table:
        if row['part']=='T' and row['fold']=='micro':print(row,flush=True)
