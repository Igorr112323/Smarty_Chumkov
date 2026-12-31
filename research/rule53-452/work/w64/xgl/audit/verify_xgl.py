"""Confirm XGL arithmetic and registrations from local numerical evidence only.

No text inputs, model inference, fitting, new decisions, NumPy or network.
Recomputes exact rational rankings exhaustively to check flow64's choices.
Outputs are deterministic and cannot replace an existing, different file.
"""
import sys,hashlib,json,array,csv,io,itertools,math
from fractions import Fraction as F
from pathlib import Path
if not __debug__:raise RuntimeError('Assertions required')
A=Path(__file__).resolve().parent
D=A.parent
assert D==Path('F:/Smarty_Chumkov_work/work/w64/xgl') and A==D/'audit'
def canonical(x):
    return json.dumps(x,ensure_ascii=False,allow_nan=False,separators=(',',':'),sort_keys=True).encode()
def digest(x):return hashlib.sha256(canonical(x)).hexdigest()
def sha(path):return hashlib.sha256((D/path).read_bytes()).hexdigest()
def read(path):return json.loads((D/path).read_bytes())
def save(name,payload):
    path=A/name
    assert path.parent==A and path==path.resolve()
    if not path.exists():
        with path.open('xb') as f:assert f.write(payload)==len(payload)
    assert path.read_bytes()==payload
    return hashlib.sha256(payload).hexdigest()

def ratio(n,d):return F(n,d) if d else F(0)
def measures(row):
    t,p,m,n=row
    return ratio(t,t+p),ratio(t,t+m),ratio(2*t,2*t+p+m),ratio(p,p+n) if n is not None else None
def score(v):
    def f(offset):
        t,p,m=v[offset:offset+3]
        return ratio(2*t,2*t+p+m)
    def q(offset):return ratio(v[offset+1],v[offset+1]+v[offset+3])
    return f(0),f(12),f(16),q(12),q(16),q(20),f(8),f(4)

HALF=F(1,2);MAX_FPR=F(2,5)
D_LIMIT=(HALF,HALF,HALF,MAX_FPR,MAX_FPR,MAX_FPR)
M_LIMIT=(F(11,20),F(29,50),F(13,20),F(7,20),F(3,10),F(1,5))
def gaps(z):
    core=z[:6]
    target=(z[6],*z[1:6])
    def margin(actual,threshold):
        return tuple((p-t if j<3 else t-p) for j,(p,t) in enumerate(zip(actual,threshold)))
    return margin(core,D_LIMIT),margin(target,M_LIMIT)
def profile(v):
    z=score(v)
    f,g,h,q,r,s,j,b=z
    d,m=gaps(z)
    def lack(vec):return sum((x for x in vec if x<0),F())
    return lack(d),min(d),3*f+4*g+h+2*j+b-q-r,j,b,h,-q,-r,lack(m),min(m)
def ranking(a,which):
    return tuple(a[k] for k in {'S':(0,1,2,3,4,5,6,7),'M':(0,8,9,2,1),'W':(0,2,1,3,6,7)}[which])


SCHEMES=('v7','gkf')
def menu():
    modes=[(0,0),*itertools.product(range(1,7),range(2))]
    return [(-1,j,0,0,0,0) for j in range(5)]+[
       (*m,*p) for m in modes for p in itertools.product(range(3),range(2),range(3),range(3))]
OPTIONS=menu()
INDEX={r:j for j,r in enumerate(OPTIONS)}
def nohint(j,k=0):
    kind,strength,*rest=OPTIONS[j]
    return j if kind<=k else INDEX[(k,strength if k else 0,*rest)]
def rates(v):
    a,b,c,d,e,f,i,j=score(v)
    return a,j,i,b,c,d,e,f
def strict(orig,ctrl):
    return orig[2]>ctrl[2] and orig[4]>ctrl[4] and all(a<=b for a,b in zip(orig[5:],ctrl[5:]))
def answer_ok(v):return v[4]>=F(13,20) and v[6]<=F(3,10)
def readgrid(path,h,n):
    source=(D/path).read_bytes()
    assert sys.byteorder=='little' and array.array('i').itemsize==4 and len(source)==n*100*5
    assert hashlib.sha256(source).hexdigest()==h
    a=array.array('i');a.frombytes(source)
    assert min(a)>=0
    return [[tuple(a[i:i+25]) for i in range(k*n*25,(k+1)*n*25,25)] for k in range(5)]
def verify_paired(summary,totals,y):
    seen=set();count=0
    with (D/'paired_C.csv').open(encoding='utf-8-sig',newline='') as f:
        for row in csv.reader(f):
            if row[0]=='scheme':
                assert len(row)==77
                continue
            assert len(row)==77
            s=row[0];idx=int(row[1]);base=row[9]
            assert s in SCHEMES and tuple(map(int,row[3:9]))==OPTIONS[idx]
            assert int(row[2])==((idx-5)//54 if idx>=5 else -1)
            assert (s,idx,base) not in seen
            seen.add((s,idx,base))
            values=(*totals[s][idx],*y[s][idx])
            assert row[11:44]==list(map(str,values))
            if base=='raw':
                assert not row[10] and not any(row[44:])
            else:
                k=int(base[-1]);j=nohint(idx,k)
                assert base=='K'+str(k) and 0<=k<min(3,OPTIONS[idx][0]) and int(row[10])==j
                ctrl=(*totals[s][j],*y[s][j])
                assert row[44:]==[str(a-b) for a,b in zip(values,ctrl,strict=True)]
                count+=1
    assert len(seen)==4654 and count==3240
    assert summary['paired']==sha('paired_C.csv')
    for key,panels in summary['fixed'].items():
        i=int(key)
        assert i in range(5,707,54) and len(panels)==2
        for s,row in panels.items():
            assert row['raw']==list(totals[s][i]) and row['metrics']==list(map(str,y[s][i]))
    assert len(summary['fixed'])==13
    def classify(rows):
        return [sum(min(q)>0 for q in rows),sum(min(q)==max(q)==0 for q in rows),sum(max(q)<0 for q in rows)]
    for label,stats in summary['counts'].items():
        kind,base=label.split('_vs_');k=int(base)
        if kind.startswith('Kge'):ids=[i for i,t in enumerate(OPTIONS) if t[0]>=int(kind[3:])]
        else:ids=list(range(5+int(kind)*54,5+(int(kind)+1)*54))
        assert stats['pairs']==len(ids)
        for title,ix in (('iou',2),('answer',4)):
            deltas=[[y[s][i][ix]-y[s][nohint(i,k)][ix] for s in SCHEMES] for i in ids]
            by=classify(deltas)
            assert stats['both_'+title]==by and stats['mixed_'+title]==len(ids)-sum(by)
            for j,s in enumerate(SCHEMES):
                assert stats[s+'_'+title]==classify([[q[j]] for q in deltas])
        assert stats['M3_M5']==sum(all(answer_ok(y[s][i]) for s in SCHEMES) for i in ids)
        assert stats['strict']==sum(all(strict(y[s][i],y[s][nohint(i,k)]) for s in SCHEMES) for i in ids)
        assert stats['same_25']==sum(all(totals[s][i]==totals[s][nohint(i,k)] for s in SCHEMES) for i in ids)
    assert len(summary['counts'])==36
    return dict(rows=len(seen),contrasts=count,groups=len(summary['counts']),sha256=sha('paired_C.csv'))
def verify_calibration(lock):
    n=len(OPTIONS);assert n==707==len(INDEX)
    assert canonical(OPTIONS)==canonical(read('menu.json')['menu'])
    assert OPTIONS[5]==(0,0,0,0,0,0)
    report=read('benefit.json')
    assert report['matrices']==lock['grid'] and report['training']==lock['training']
    for key,entry in lock['definitions'].items():assert OPTIONS[int(key)]==tuple(entry)
    checked=0;verified=0;total={};margins={};y={}
    oldmenu=read(D.parent/'xgj/menu.json')['menu']
    oldlock=read(D.parent/'xgj/lock.json')
    assert report['controls']['grids']==oldlock['grid']
    train=read('training.json')
    def make_choice(ids,profiles,name='M'):
        return max(ids,key=lambda i:ranking(profiles[i],name),default=None)
    for s in SCHEMES:
        grid=readgrid('local/C_'+s+'.i4',lock['grid'][s],n)
        parent=readgrid(D.parent/'xgj/local'/('C_'+s+'.i4'),oldlock['grid'][s],1364)
        assert lock['grid'][s]==hashlib.sha256(b''.join((D/'local'/('panel-'+s+str(k)+'.i4')).read_bytes() for k in range(5))).hexdigest()
        for k,rows in enumerate(grid):
            tag=s+str(k)
            assert train['cache'][tag]==sha('proof/panel-'+tag+'.json')
            controls=list(enumerate(range(5)))
            for i,t in enumerate(OPTIONS):
                if t[0]==0 and t[-1]==0:
                    k0,l,b,p,d,c=t
                    source=[1,2,[1,2,0][b],1+p,[2,1,3][d],0]
                    controls.append((i,oldmenu.index(source)))
                if t[0]>=0:
                    assert rows[i][16:20]==rows[INDEX[(*t[:-1],0)]][16:20]
            assert len(controls)==23
            for q,j in controls:
                assert rows[q]==parent[k][j]
                verified+=1
            prof=list(map(profile,rows))
            for p in ('M','S'):
                j=make_choice(range(n),prof,p)
                assert j==lock['nested'][p][s][k]==report['policies']['nested'][p][s][k]
                assert nohint(j)==report['policies']['without'][p][s][k]
                checked+=1
        total[s]=[tuple(map(sum,zip(*col))) for col in zip(*grid)]
        for j in lock['frozen']:assert list(total[s][j])==lock['C'][s][str(j)]
        margins[s]=list(map(profile,total[s]))
        y[s]=list(map(rates,total[s]))
    assert checked==20 and verified==230
    prof=[tuple(min(a,b) for a,b in zip(x,z,strict=True)) for x,z in zip(*margins.values(),strict=True)]
    def choose(ids,name='M'):return make_choice(ids,prof,name)
    chosen={p:choose(range(n),p) for p in ('M','S','W')}
    filtered=[i for i,v in enumerate(prof) if v[6]>=-M_LIMIT[3] and v[7]>=-M_LIMIT[4]]
    chosen['filtered']=choose(filtered,'S')
    assert chosen==lock['chosen']==report['policies']['selected']
    groups={key:[q] for q,key in enumerate(('xx1208','xga159','xgd523','xz2901','xge15','xgj799'))}
    for q in range(13):
        z=5+54*q
        groups['fixed_'+str(q)]=[z]
        groups['table_'+str(q)]=list(range(z,z+54))
    for ix,(label,width) in enumerate((('mix',3),('amount',2),('drift',3),('geometry',3)),start=2):
        for j in range(width):groups[label+'_'+str(j)]=[i for i,t in enumerate(OPTIONS) if i>=5 and t[ix]==j]
    ctx=groups['context']=[i for i,t in enumerate(OPTIONS) if t[0]>=3]
    groups['pretrained']=[i for i,t in enumerate(OPTIONS) if t[0]>=2]
    groups['context_M3_M5']=[i for i in ctx if all(answer_ok(y[s][i]) for s in SCHEMES)]
    groups['context_strict']=[i for i in ctx if all(strict(y[s][i],y[s][nohint(i)]) for s in SCHEMES)]
    joined={}
    for key,i in dict(chosen,context=choose(ctx)).items():
        if i is None:continue
        joined[key]={'main':i}
        for k in range(min(3,OPTIONS[i][0])):
            j=nohint(i,k)
            groups['matched_'+key+'_'+str(k)]=[j]
            joined[key]['K'+str(k)]=j
    assert joined==report['policies']['matching']
    assert {k:len(v) for k,v in groups.items()}==report['policies']['size']
    assert {k:choose(v) for k,v in groups.items() if v}==lock['diagnostics']
    assert set(lock['eligible'])==set(chosen.values())-{None}
    assert set(lock['frozen'])==set(lock['eligible'])|set(lock['diagnostics'].values())
    return dict(verified_calibration=10*n,selected=chosen,nested=checked,xgj_matched=verified,
        policies=n,contextual=len(ctx),filtered=len(filtered),joint=len(groups['context_M3_M5']),
        improvement=len(groups['context_strict']),paired=verify_paired(report,total,y))

def verify_receipts():
    import zlib
    reg=read('registration.json');start=read('start.json');train=read('training.json')
    full=read('full.json');ok=read('complete.json');lock=read('lock.json')
    assert start['registration']==sha('registration.json')=='b177a4d982aafa4e07bc3084fdb7de0407f2f308ec0e996d065cf334e7a87648'
    assert start['plan']==sha('plan.md')==reg['plan']=='630f3c4fd4ae8c19db7bd75bcaa84c4701327924cc06f232a4542dc464c1b464'
    assert train['start']==lock['start']==sha('start.json')==ok['start']=='f6a2b4ad9b2ef6b810a0d5cb61c37bb90b49a0e6583baf7849d6b31033348722'
    assert reg['count']==start['count']==707 and reg['read_splits']==ok['splits']==['train']
    assert not start['val'] and not start['final'] and not ok['held_access'] and not ok['val_access'] and ok['cross_version']
    for p,h in start['inputs'].items():
        q=D.parent/p
        assert q==q.resolve() and q.is_relative_to(D.parent) and sha(q)==h
    assert start['menu']==sha('menu.json') and lock['training']==sha('training.json')
    assert ok['models']==sha('full.json') and full['results']==ok['results']==sha('results.json')
    assert full['counts']==sha('counts.csv') and full['training_only'] and full['lock']==sha('lock.json')
    for dest,field in [('exports.json','exports'),('active/folds.json','active'),('controls.json','controls'),
                 ('changes.json','changes'),('benefit.json','benefit'),('paired-nested.json','paired')]:
        values=full['export_manifest' if field=='exports' else field]
        assert sha(dest)==ok[field]==values
    assert ok['encoder']==train['encoder']==[sha(q+'.json') for q in ('prepare','replay')]
    paths=['registration','start','prepare','replay','training','benefit','lock','results','full','complete']
    times=[read(p+'.json')['utc'][:19] for p in paths]
    assert times==sorted(times)
    before=read('prepare.json');after=read('replay.json')
    assert before['result']==after['result']
    q=before['result']
    assert q['scores']==sha('local/contrasts.json') and q['input_only'] and not q['transferred']
    assert q['mixed_batches']==q['window_overlap']==0
    assert q['encoder']==digest(start['definition']['encoder'])
    raw=read('local/contrasts.json');counts=q['totals']
    assert counts['pairs']==len(raw)==551 and counts['tokens']==sum(map(len,raw))==20836
    assert q['usable_rows']==sum(any(t) for t in raw)
    values=[v for row in raw for v in row if v is not None]
    assert 0<len(values)==counts['triples'] and counts['windows']==3*len(values)
    assert all(len(v)==4 and 0<=v[0]<=65536 and all(type(x)==int and abs(x)<=131072 for x in v) for v in values)
    assert counts['novel']==sum(counts.get(t,0) for t in ('triples','no_target','no_anchor','no_disjoint_window'))
    assert reg['projection']==sha(D.parent/'transport799/projections.json')
    ref=read(D.parent/'transport799/projections.json')['rows']
    parent=D.parent/'xgj'
    assert reg['xgj']==sha(parent/'complete.json')
    prior={**read(parent/'training.json')['folds'],'full':read(parent/'full.json')['complete_train']}
    for item in ('isolation','auxiliary'):
        path=item+'.json'
        assert train[item]==ok[item]==sha(path)
        a,b=read(path),read(parent/path)
        assert a.pop('start')==sha('start.json') and b.pop('start')==sha(parent/'start.json')
        assert a==b
    iso=read('isolation.json');aux=read('auxiliary.json')
    assert iso['intersections']==iso['over_limits']==0 and len(iso['folds'])==10
    assert aux['fit_full_aux']==395 and aux['v19_used']==0 and aux['verified_documents']
    fits={**train['folds'],'full':full['complete_train']}
    assert set(fits)==set(prior)==set(ref) and len(fits)==11
    models={}
    blocks=exclusions=tasks=normalizers=0
    maxgrad=quant=0.
    support=[]
    for tag,p in fits.items():
        state=models[tag]=read('models/'+tag+'.json');old=prior[tag]
        assert read('proof/'+tag+'.json')==p and p['twice'] and p['features']==sha('replay.json')
        assert p['start']==sha('start.json') and p['second']==p['sha256']==sha('models/'+tag+'.json')
        assert p['fit_rows']==old['fit_rows'] and p['n']==old['n']
        if tag!='full':assert iso['folds'][tag]['A']['indices']==p['fit_rows']
        detail=p['details']
        assert detail['inner_exclusions']==p['n'] and detail['xgj']==old['details']
        assert detail['xgj_hash']==old['sha256']==sha(parent/'models'/(tag+'.json'))
        assert {k:v for k,v in state.items() if k!='novel'}==read(parent/'models'/(tag+'.json'))
        assert detail['transport799']==ref[tag]['active']==sha(D.parent/'transport799/active'/(tag+'.json'))
        extra=detail['xgl'];pool=detail['xgj']['pooled']
        assert extra['overall']['ids']==p['fit_rows'] and extra['overall']['n']==p['n']
        assert len(extra['inner'])==(5 if tag=='full' else 3)
        for row,b in zip(extra['inner'],pool['parts'],strict=True):
            assert row['k']==b['k'] and row['excluded']==b['excluded'] and row['overlap']==b['overlap']==0
            assert row['ids']==b['inside'] and row['original']==b['table']
            assert row['n']+row['excluded_count']==p['n']
            blocks+=1;exclusions+=row['excluded_count']
        for row in [*extra['inner'],extra['overall']]:
            norm=row['norm'];assert norm['points']>=norm['contributors']>0
            assert all(len(x)==2 and x[1]>=1/1024 for x in norm['parameters']) and len(norm['parameters'])==6
            assert len(norm['regression'])==2 and all(math.isfinite(x) for x in norm['regression'])
            assert len(row['tables'])==len(row['delta'])==12
            assert all(0<=x<=row['supported'] for x in row['delta'])
            normalizers+=1
        main=extra['overall'];support.append(main['supported'])
        assert main['first']==digest(state['tables'][0]) and main['original']==digest(state['tables'])
        assert len(state['novel'])==len(extra['laws'])==12
        for i,((table,heads),e) in enumerate(zip(state['novel'],extra['laws'],strict=True)):
            assert e['index']==i+1 and e['variant']==[i//2+1,i%2]
            assert e['heads']==digest(heads) and heads[0]==state['letters'][0]
            assert e['tables']==main['tables'][i]==digest([state['tables'][0],table])
            assert main['delta'][i]==sum(x!=y for x,y in zip(table,state['tables'][1],strict=True))
            assert len(table)==4096 and all(type(z)==int and abs(z)<=64 for z in table)
        for t in [pool['training'],*[v['training'] for v in extra['laws']]]:
            assert len(t)==3 and all(len(h)==3 for h in t)
            for row in itertools.chain.from_iterable(t):
                assert row['loss']<=row['before']+1e-10 and 0<=row['maxgrad']<.002
                tasks+=1
                maxgrad=max(maxgrad,row['maxgrad']);quant=max(quant,row['round_logit_max'])
    assert tasks==1287 and normalizers==46 and blocks==35 and exclusions==3857
    controls=read('controls.json')
    assert controls['results']==sha('results.json') and controls['exact'] and controls['total']==13224
    measured=read('results.json')['metrics']
    for name,item in controls['checks'].items():
        other=D.parent/item['family']/'results.json'
        assert sha(other)==item['source']
        earlier=read(other)['metrics']
        for side,runs in measured.items():
            assert runs[str(item['xgl'])]==earlier[side][str(item['index'])]
    exported=read('exports.json')
    active=read('active/folds.json')
    assert active['lock']==sha('lock.json') and active['variant']==lock['chosen']['M']
    assert set(active['files'])==set(models)
    def compact(path,item):
        m=read(path);whole=models[item['tag']]
        i=item['index'];k,h,b,p,d,c=OPTIONS[i]
        assert m['recipe']==item['recipe']==list(OPTIONS[i])
        assert item['sha256']==sha(path) and item['original']==fits[item['tag']]['sha256']
        bts=(D/path).read_bytes()
        assert item['bytes']==len(bts) and item['zlib9']==len(zlib.compress(bts,9))
        assert item['active']==digest({n:v for n,v in m.items() if n!='recipe'})
        assert not set(m)&{'encoder','vocabulary','teacher','novel','law'}
        assert item['theta']==digest(m['theta'])
        for field in ('theta','conditional','heads','hist','whole'):assert m[field]==whole[field]
        assert m['forest']=={'W':whole['forest']['W']} and m['locator']==[None,[whole['locator'][1][0],[None,whole['locator'][1][1][1]]]]
        if k>=0 or h>=2:assert m['xz']==[None,whole['xz'][1],None,None,None]
        else:assert 'xz' not in m
        if k>=0:
            z,heads=(whole['tables'][1],whole['letters']) if k==0 else whole['novel'][2*(k-1)+h]
            assert m['tables']==[whole['tables'][0],z]
            mu,scale,rows=heads[2]
            assert m['letters']==[mu,scale,[rows[t] for t in ((0,1),(0,2),(0,))[b]]]
            assert item['tables']==digest(m['tables']) and item['letters']==digest(m['letters'])
        else:assert 'tables' not in m and 'letters' not in m
        if i==5:assert dict(m,recipe=[1,2,1,1,2,0])==read(D.parent/'transport799/active'/(item['tag']+'.json'))
    for tag,record in active['files'].items():compact('active/'+tag+'.json',record)
    assert set(exported)==set(full['models'])=={'XGL-'+str(i) for i in lock['frozen']}
    for name,row in exported.items():
        assert row['eligible']==(row['index'] in lock['eligible'])
        assert row['sha256']==full['models'][name]
        compact('models/'+name+'.json',row)
    hashes=[]
    for version in ('3.10.11','3.12.14'):
        replay=read('standalone-'+version+'.json')
        assert replay==ok['standard_library'][version]
        assert replay['isolated'] and replay['python']==version and replay['runtime']==sha('core/spanver/xgl64.py')
        assert replay['full']==sha('full.json')
        assert replay['direct']==replay['features']==2204 and replay['tokens']==83344
        assert replay['tested']==replay['equal']==2204*(len(exported)+2) and replay['paired']==4408
        assert replay['full_active_models']==551*len(exported) and replay['full_direct']==551
        assert all(replay['details'][s+'|'+k]==v['coords'] for s,g in measured.items() for k,v in g.items())
        hashes.append(tuple(replay[k] for k in ('coordinates','numerical_channels','compact','full_parity','nohint')))
        for scope in ('v7.C','v7.T','gkf.C','gkf.T','full'):
            for lo in range(0,551,100):
                rec=read('local/probe-'+version+'-'+scope+'-'+str(lo)+'.json')
                assert rec['binding']['file']==sha('checkxgl.py') and rec['binding']['full']==sha('full.json')
                assert rec['hash']==digest(rec['summary']) and rec['summary']['n']==min(100,551-lo)
    assert hashes[0]==hashes[1]
    return dict(complete=sha('complete.json'),time=times,abi=True,matched=replay['tested'],
        full=replay['full_active_models'],registered=len(start['inputs']),controls=controls['total'],
        fit=len(fits),inner=blocks,exclusions=exclusions,scalers=normalizers,solvers=tasks,
        gradient=maxgrad,rounding=quant,bins=support,exports=len(exported))

def verify_metrics(lock):
    report=read('results.json')
    assert report['local_coords']==sha('local/coords.json') and report['lock']==sha('lock.json')
    levels=report['levels']
    assert levels==['coverage','one','iou','tokens','answers','audit']
    source={}
    aux=read('paired-nested.json')
    assert aux['counts']==sha('nested-without.csv') and aux['coords']==sha('local/paired-nested.json')
    assert aux['lock']==report['lock'] and aux['policy']==read('benefit.json')['policies']['without']
    for source_file in ('counts.csv','nested-without.csv'):
        with (D/source_file).open(encoding='utf-8-sig',newline='') as f:
            for row in csv.DictReader(f):
                key=row['scheme']+'.'+row['part'],row['method'][4:],row['fold'],row['level']
                assert key not in source and row['method'].startswith('XGL-')
                source[key]=row
    result=io.StringIO(newline='')
    fields='method scope fold criterion level quantity TP FP FN TN outside rule threshold actual margin deficit passed'.split()
    out=csv.DictWriter(result,fieldnames=fields,lineterminator='\n');out.writeheader()
    nd=0;ne=0
    for scope,runs in report['metrics'].items():
        assert set(runs)==set(map(str,lock['frozen']))|{'nested_M','nested_S'}
        assert set(aux['metrics'][scope])=={'nested_M','nested_S'}
        runs={**runs,**{'nohint-'+label:value for label,value in aux['metrics'][scope].items()}}
        for label,stats in runs.items():
            assert len(stats['folds'])==5 and list(map(sum,zip(*stats['folds'])))==stats['total']
            passes=0
            for k,v in list(enumerate(stats['folds']))+[('micro',stats['total'])]:
                assert len(v)==25 and all(type(t)==int and t>=0 for t in v)
                if k=='micro':
                    assert all(v[j]+v[j+2]==213 for j in (0,4,8))
                    assert v[12]+v[14]==7498 and v[13]+v[15]==13338
                    assert v[16]+v[18]==195 and v[17]+v[19]==356
                    assert v[20]+v[22]==412 and v[21]+v[23]==5342
                z=score(v);d,m=gaps(z)
                d1=min(d[1:])>=0 and z[7]>=HALF
                diou=min(d[1:])>=0 and z[6]>=HALF
                if k!='micro' and min(d)>=0:passes+=1
                for j,level in enumerate(levels):
                    row=source.pop((scope,label,str(k),level))
                    t,p,l,n=v[j*4:j*4+4]
                    counters=(t,p,l,n if j>=3 else None)
                    def show(x):return '' if x is None else str(x)
                    assert [row[a] for a in ('TP','FP','FN','TN')]==list(map(show,counters))
                    assert [row[a] for a in ('precision','recall','f1','fpr')]==list(map(show,measures(counters)))
                    assert row['outside']==(str(v[24]) if j==5 else '')
                    assert row['pass_D']==str(min(d)>=0) and row['pass_M1_M6']==str(min(m)>=0)
                    assert row['min_gap_D']==str(min(d)) and row['min_gap_M']==str(min(m))
                    assert row['pass_if_one']==str(d1) and row['pass_if_iou']==str(diou)
                    ne+=1
                for letter,req,limits,index in [('D',d,D_LIMIT,(0,3,4,3,4,5)),('M',m,M_LIMIT,(2,3,4,3,4,5))]:
                    for j,(margin,threshold,ix) in enumerate(zip(req,limits,index)):
                        t,p,l,n=v[ix*4:ix*4+4]
                        rate=j>=3
                        actual=ratio(p,p+n) if rate else ratio(2*t,2*t+p+l)
                        assert margin==(threshold-actual if rate else actual-threshold)
                        out.writerow(dict(method='XGL-'+label,scope=scope,fold=k,criterion=letter+str(j+1),
                            level=levels[ix],quantity='FPR' if rate else 'F1',TP=t,FP=p,FN=l,TN=n if ix>=3 else '',
                            outside=v[24] if ix==5 else '',rule='<=' if rate else '>=',threshold=threshold,
                            actual=actual,margin=margin,deficit=max(-margin,F()),passed=margin>=0))
                        nd+=1
            assert passes==stats['passed_folds']
    assert not source
    return dict(metric_rows=ne,criterion_rows=nd,fraction_comparison=True,counts=sha('counts.csv'),
        margins=save('margins.csv',result.getvalue().encode('utf-8-sig')))



def verify_changes():
    changes=read('changes.json')
    assert changes['results']==sha('results.json') and changes['paired']==sha('paired-nested.json')
    assert changes['lock']==sha('lock.json')
    old=read('results.json');pair=read('paired-nested.json')
    official=read('local/coords.json');aux=read('local/paired-nested.json')
    splits=read('local/fold-indices.json')['splits']
    observations=matched=folds=0
    for scope,entries in changes['summaries'].items():
        scheme,split=scope.split('.')
        fold=[(k-int(split=='C'))%5 for k in splits[scheme]]
        archive=official[scope];alternate=aux[scope]
        assert set(entries)==set(archive)==set(old['metrics'][scope])
        for k,v in pair['metrics'][scope].items():assert digest(alternate[k])==v['coords']
        for key,comparisons in entries.items():
            values=archive[key];record=old['metrics'][scope][key]
            assert digest(values)==record['coords']
            assert len(values)==551
            observations+=551
            assert 'XGJ799' in comparisons
            for kind,group in comparisons.items():
                control=group['anchor']
                if control.startswith('without_'):
                    assert key.startswith('nested')
                    reference=alternate[key];proof=pair['metrics'][scope][key]
                else:
                    assert control==('5' if kind=='XGJ799' else str(nohint(int(key),int(kind[-1]))))
                    reference=archive[control];proof=old['metrics'][scope][control]
                rows=group['folds'];assert len(rows)==5
                assert group['micro']=={field:sum(v[field] for v in rows) for field in changes['transition_fields']}
                for k,row in enumerate(rows):
                    subset=[(u,v) for u,v,q in zip(reference,values,fold,strict=True) if q==k]
                    assert sum(row.values())-row['only_region']==len(subset) and min(row.values())>=0
                    assert row['same']==sum(bool(u)==bool(v) for u,v in subset)
                    assert row['only_region']==sum(bool(u)==bool(v) and u!=v for u,v in subset)
                    assert row['new_fp']+row['fixed_fn']==sum(not u and bool(v) for u,v in subset)
                    assert row['fixed_fp']+row['new_fn']==sum(bool(u) and not v for u,v in subset)
                    p,f,n,m=proof['folds'][k][16:20]
                    dt=row['fixed_fn']-row['new_fn'];df=row['new_fp']-row['fixed_fp']
                    assert [p+dt,f+df,n-dt,m-df]==record['folds'][k][16:20]
                    folds+=1;matched+=len(subset)
    return dict(observations=observations,folds=folds,paired=matched,sha256=sha('changes.json'))
def main():
    assert sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode
    lock=read('lock.json')
    result=dict(receipts=verify_receipts(),calibration=verify_calibration(lock),metrics=verify_metrics(lock),
        transitions=verify_changes(),script=sha(Path(__file__)))
    assert result['transitions']['observations']==result['receipts']['matched']
    h=save('verified.json',canonical(result)+b'\n')
    print('XGL independent arithmetic',h)
    print(json.dumps(result,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
