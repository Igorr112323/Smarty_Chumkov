"""Independent replay of the recorded menu, fold hierarchy, locked ranks and portable predictions."""
import sys,os,json,csv,math,io,hashlib
from pathlib import Path
D=Path(__file__).resolve().parent
W=D.parent;M=W/'xm'
assert __debug__ and D==Path('F:/Smarty_Chumkov_work/work/w64/xo')
sys.path[:0]=[str(D),str(W)]
from flow64 import *
from common63 import margins,passes
ANCHOR='2e7df5737e0a864e27cc1bfa390b29c352161ed4267ce999f720e20df4b26069'

def verify():
    assert sha(D/'start.json')==ANCHOR
    s=read(D/'start.json');r=read(D/'registration.json')
    assert sha(D/'plan.md')==r['plan']==s['plan']
    assert sha(W/'plan.md')==r['base'] and sha(W/'registration.json')==r['registration']
    assert sha(W/'data64.py')==r['loader']
    assert sha(D/'registration.json')==s['registration']
    assert sha(D/'menu.json')==s['menu']
    assert all(sha(W/k)==h for k,h in s['inputs'].items())
    for k,h in s['definition']['dependencies'].items():
        p=(ROOT/k if k.startswith('tools/') else Path(os.environ['WORK63'])/'code'/k)
        assert sha(p)==h
    assert not s['val'] and not s['final'] and s['count']==4590
    assert s['definition']['control']==1579
    assert s['definition']['adjust']==[[0,0.]]+[[j,k] for j in range(1,8) for k in (.5,1.)]
    assert r['survey']==sha(D/'survey.json') and r['previous']==sha(M/'complete.json')
    assert r['review']==sha(W/'review/plan.md')
    checks=read(D/'survey-start.json')['inputs']
    assert checks['plan']==sha(D/'survey.md') and checks['code']==sha(D/'survey.py')
    assert checks['predictions']==sha(M/'local/coords.json') and checks['predecessor']==sha(M/'results.json')
    assert read(D/'survey-start.json')['utc']<read(D/'survey.json')['utc']<r['utc']
    lockdata=read(D/'lock.json');results=read(D/'results.json')
    logs=read(D/'training.json');full=read(D/'full.json');done=read(D/'complete.json')
    assert lockdata['start']==done['start']==ANCHOR
    assert lockdata['training']==sha(D/'training.json')
    assert sha(D/'lock.json')==results['lock']
    assert sha(D/'results.json')==full['results']==done['results']
    assert sha(D/'full.json')==done['models'] and full['counts']==sha(D/'counts.csv')
    assert full['complete_train']['sha256']==sha(D/'models/full.json')
    assert sha(D/'local/coords.json')==results['local_coords']
    assert r['utc']<s['utc']<logs['utc']<lockdata['utc']<results['utc']<full['utc']<done['utc']
    assert done['cross_version'] and set(done['standard_library'])=={'3.10.11','3.12.14'}
    assert not done['val_access'] and not done['held_access']
    for k,t in done['standard_library'].items():
        assert read(D/f'standalone-{k}.json')==t
        assert t['direct']==2204 and t['compact']==t['equal']==t['tested']==2204*(len(lockdata['frozen'])+2)
    assert len(set(t['coordinates'] for t in done['standard_library'].values()))==1
    for k,h in full['models'].items():assert h==sha(D/'models'/(k+'.json'))
    assert logs['splits']==read(W/'registration.json')['schemes']
    assert all(t['identical_two_fits'] for t in [*logs['folds'].values(),full['complete_train']])
    return lockdata,results,logs,full,done

def exact(a,ids,policy='M',filt=False):
    ids=list(ids)
    value=pick([x[ids] for x in a],policy,filt,fast=False)
    return ids[value] if value is not None else None

def audit_menu(decl):
    menu=read(D/'menu.json')['menu']
    assert len(menu)==4590 and menu==[[g,o,j/100.,k] for g in (0,12,15) for o in range(15) for j in range(62,79) for k in range(6)]
    arrays={s:np.fromfile(D/'local'/('C_'+s+'.i4'),dtype='<i4').reshape((5,len(menu),25)) for s in ('v7','gkf')}
    assert grid_sha(arrays)==decl['grid']
    sums=[q.sum(0,dtype=np.int64) for q in arrays.values()]
    ids=range(len(menu))
    chosen={k:exact(sums,ids,k) for k in ('M','S','W')}
    chosen['filtered']=exact(sums,ids,'S',True)
    assert chosen==decl['chosen']
    best=chosen['M'];g,o,cut,mode=menu[best]
    assert menu[1579]==[12,0,.7,1]
    diagnostics={'xm3127':1579,
        'without_additions':exact(sums,[j for j,(k,e,t,m) in enumerate(menu) if not e and m<3]),
        'initial_boundary':exact(sums,range(0,4590,6)),
        'new_boundary':exact(sums,[j for j in range(4590) if j%6>=3])}
    for z,name in enumerate(('P','L','K','T','LK','PLKT','veto'),1):
        diagnostics[name]=exact(sums,[j for j,t in enumerate(menu) if t[1] in (2*z-1,2*z)])
    diagnostics['paired_no_shift']=menu.index([g,0,cut,mode])
    diagnostics['paired_no_B']=menu.index([g,o,cut,1 if mode>=3 else mode])
    assert diagnostics==decl['diagnostics']
    assert set(decl['frozen'])==set(decl['eligible'])|set(diagnostics.values())
    nested={p:{s:[exact([data[k]],ids,p) for k in range(5)] for s,data in arrays.items()} for p in ('M','S')}
    assert nested==decl['nested']
    for s in arrays:
        assert all(decl['C'][s][str(j)]==arrays[s][:,j].sum(0).tolist() for j in decl['frozen'])
    return arrays,dict(choices=chosen,diagnostics=diagnostics,nested=nested,size=len(menu))

def audit_fits(logs,full,g,splits,groups):
    outer=0;inner=0
    ids={i:key for key,group in enumerate(groups) for i in group}
    keys=[data_keys(row) for row in g]
    for tag,history in [*logs['folds'].items(),('full',full['complete_train'])]:
        if tag=='full':
            tr=list(range(len(g)));part=splits['v7']
        else:
            s,k=tag[:-1],int(tag[-1]);part=splits[s]
            tr,_,_=role(part,k)
        assert history['fit_rows']==digest(tr) and history['rows']==len(tr)
        assert history['group_count']==len({ids[i] for i in tr})
        assert history['sha256']==sha(D/'models'/(tag+'.json'))
        assert digest(read(D/'models'/(tag+'.json')))==history['details']['learned']
        trained=read(D/'models'/(tag+'.json'))
        parent=read(M/'models'/(tag+'.json'))
        assert digest(parent)==history['details']['baseline']
        assert {k:v for k,v in trained.items() if k!='extra'}==parent
        assert set(history['details']['extra_training'])==set('LKTB')
        for name,v in history['details']['extra_training'].items():
            assert (name in trained['extra'])!=v.get('absent',False)
            if not v.get('absent',False):
                assert v['replay']<1.e-10 and v['mass']>0.
                assert v['final']<=v['initial'] and v['penalty']==dict(L=30.,K=32.,T=30.,B=24.)[name]
                assert sum(v['classes'])==v['rows']<=len(tr)
        seen=set()
        for block in history['details']['inner']:
            k=block['k']
            fit=[i for i in tr if part[i]!=k]
            exc=[i for i in tr if part[i]==k]
            assert block['trained']==len(fit) and block['excluded']==block['rows']==len(exc)
            assert block['fit_digest']==digest(fit) and block['scored_digest']==digest(exc)
            assert not ({ids[i] for i in fit}&{ids[i] for i in exc})
            assert not (set().union(*(keys[i] for i in fit))&set().union(*(keys[i] for i in exc)))
            assert not seen&set(exc)
            seen.update(exc)
            inner+=1
        assert seen==set(tr)
        outer+=1
    assert outer==11 and inner==35
    return dict(double_fits=outer,inner_partitions=inner,group_overlap=0,key_overlap=0)

def integer_ratio(p,q):
    return F(p,q) if q else F(0,1)

def raw_scores(v):
    assert len(v)==25 and min(v)>=0 and all(v[i]==0 for i in (3,7,11))
    lines=[v[i:i+4] for i in range(0,24,4)]
    def f1(j):
        t,p,n,_=lines[j]
        return integer_ratio(2*t,2*t+p+n)
    def fpr(j):
        _,p,_,n=lines[j]
        return integer_ratio(p,p+n)
    ordered=(f1(0),f1(3),f1(4),fpr(3),fpr(4),fpr(5),f1(2),f1(1))
    assert tuple(scores(unvec(v)))==ordered
    cov,tok,ans,ft,fa,fc,iou,one=ordered
    D=(cov-F(1,2),tok-F(1,2),ans-F(1,2),F(2,5)-ft,F(2,5)-fa,F(2,5)-fc)
    M=(iou-F(11,20),tok-F(29,50),ans-F(13,20),F(7,20)-ft,F(3,10)-fa,F(1,5)-fc)
    assert D==margins(ordered) and (min(D)>=0)==passes(unvec(v))
    return dict(scores=list(map(str,ordered)),D=list(map(str,D)),M=list(map(str,M)),d_pass=min(D)>=0,m_pass=min(M)>=0,
        totals=v,outside=v[24],one_gap=str(one-F(1,2)),iou_half_gap=str(iou-F(1,2)))

def quantity(result,g,splits,locked,arrays):
    xfile=W/'xm/results.json'
    prior=read(xfile)
    assert sha(xfile)=='3821a3a97ed311544f17f00f9d0e5d3ac0eba77ef1d070c26c7973ae06a17239'
    assert sha(W/'xm/local/coords.json')==prior['local_coords']
    assert sha(D/'local/coords.json')==result['local_coords']
    coords=read(D/'local/coords.json');previous=read(W/'xm/local/coords.json')
    out={};delta={}
    rows=[];new_groups=0
    for slice_key,methods in result['metrics'].items():
        scheme,kind=slice_key.split('.')
        assignment=[(q-int(kind=='C'))%5 for q in splits[scheme]]
        tag='XM-3127';old=previous[slice_key]['3127']
        chosen=str(locked['chosen']['M'])
        old_stats=prior['metrics'][slice_key]['3127']
        current=coords[slice_key][chosen]
        aligned=coords[slice_key]['1579']
        assert aligned==old
        out[slice_key]={}
        for j,info in [*methods.items(),(tag,old_stats)]:
            predictions=coords[slice_key][j] if j!=tag else old
            assert digest(predictions)==info['coords']
            assert len(predictions)==len(g)==551
            total=np.zeros((5,25),np.int64)
            for i,(r,p) in enumerate(zip(g,predictions,strict=True)):
                total[assignment[i]]+=contribution(r,tuple(map(tuple,p)))
            assert info['folds']==total.tolist() and info['total']==total.sum(0).tolist()
            assert len(info['folds'])==5
            if kind=='C' and j!=tag:
                for k,v in enumerate(info['folds']):
                    alias=locked['nested'][j[-1]][scheme][k] if j.startswith('nested') else int(j)
                    assert v==arrays[scheme][k,alias].tolist()
            assert sum(raw_scores(x)['d_pass'] for x in info['folds'])==info['passed_folds']
            assert sum(x[16]+x[18] for x in info['folds'])==195
            assert sum(x[12]+x[14] for x in info['folds'])==7498
            assert info['total'][0]+info['total'][2]==213
            result_row=raw_scores(info['total'])
            result_row['passed_folds']=info['passed_folds']
            out[slice_key][j]=result_row
            for k,v in list(enumerate(info['folds']))+[('micro',info['total'])]:
                rows.append(dict(method=tag if j==tag else 'XO-'+j,scheme=scheme,part=kind,fold=str(k),values=v))
            new_groups+=6
        def difference(start,end):
            return [str(F(b)-F(a)) for a,b in zip(out[slice_key][start]['scores'],out[slice_key][end]['scores'])]
        delta[slice_key]=dict(replica_differences=sum(x!=y for x,y in zip(old,aligned)),
            xm_vs_primary=sum(x!=y for x,y in zip(aligned,current)),
            primary_minus_original=difference(tag,chosen),primary_minus_control=difference('1579',chosen))
    h=write_counts(D/'with-control.csv',rows)
    return dict(verified_slices=new_groups,values=out,differences=delta,prior_results=sha(xfile),counts=h)

def audit():
    locked,results,logs,full,done=verify()
    print('XO hash and version audit passed',now(),flush=True)
    g,_,_,splits,groups,_=source_train()
    fits=audit_fits(logs,full,g,splits,groups)
    arrays,ranks=audit_menu(locked)
    print('XO all exact ranks verified',ranks['choices'],now(),flush=True)
    controls=quantity(results,g,splits,locked,arrays)
    details=lock(D/'audit.json',dict(utc=now(),program=sha(Path(__file__)),complete=sha(D/'complete.json'),
         fits=fits,ranks=ranks,recount=controls,score_order=['F1_cov','F1_tok','F1_answer','FPR_tok','FPR_answer','FPR_audit','F1_IoU','F1_one']))
    print('XO audit passed',sha(D/'audit.json'),controls['verified_slices'],now(),flush=True)

if __name__=='__main__':audit()
