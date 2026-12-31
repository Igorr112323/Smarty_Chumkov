"""Verify engineering totals independently from saved outcome records. Read-only inputs."""
from pathlib import Path
import sys,os,hashlib,csv,json,io,re,statistics,collections,math
from decimal import Decimal as D
BASE=Path(__file__).resolve().parent
PIN='ba39a5784edbf0adb910844d386d919ccdce361587e0fa9e63d6f8a17073b21b'
SAFE='aa49f90a746894101861532f622afc8b5bdf160bd4b70a8edf6a77400dea9343'
assert BASE==Path('F:/Smarty_Chumkov_work/work/w66/report')
assert __debug__ and sys.flags.isolated and sys.flags.no_site and sys.flags.utf8_mode and sys.dont_write_bytecode
def h(p):return hashlib.sha256(p.read_bytes()).hexdigest()
assert h(BASE/'ledger66.py')==PIN and h(BASE.parent/'qa/approval452.py')==SAFE
sys.path.insert(0,str(BASE));sys.path.insert(0,str(BASE.parent/'qa'))
import ledger66 as l
import approval452 as qa
A,Z=l.A,l.Z
assert qa.R==A and Path(qa.__file__)==A/'qa/approval452.py' and Path(l.__file__)==BASE/'ledger66.py'
OLD=A.parent/'w65/timing/runs/release01'
def check(p,sig):
    assert re.fullmatch('[0-9a-f]{64}',sig) and p.resolve(strict=True)==p and p.is_file()
    assert any(root in p.parents for root in (A,Z,OLD))
    assert p.suffix in ('.json','.csv','.py')and p.stat().st_size<30000000 and p.stat().st_nlink==1
    assert not set(x.lower() for x in p.parts)&{'validation','held','test301','m7','m8','bind'}
    b=p.read_bytes();assert l.hash_bytes(b)==sig,str(p)
    return b
def obj(p,s):return json.loads(check(p,s))
def table(p,s):return list(csv.DictReader(io.StringIO(check(p,s).decode('utf-8-sig'))))
def emit(p,rows):return dict(sha256=l.write(p,l.csvb(rows)),rows=len(rows))
def timing(folder,code,zipid):
    rec=obj(folder/'complete.json',code)
    assert rec['attempts']==rec['valid_measurements']==44 and rec['integrity_ok']and not rec['engineering']
    launch=obj(folder/'session.json',rec['session'])
    assert launch['serial']and launch['order']==['compact-310','compact-312','rule53-310','rule53-312']
    assert launch['material']['compact']['zip']==zipid
    assert len(rec['shared_input_hashes'])==11
    source=table(folder/'results.csv',rec['csv'])
    check(folder/'summary.csv',rec['summary_csv'])
    assert len(source)==44
    pairs={};plain=[];groups=[]
    for i,r in enumerate(source):
        key=r['series'];name=r['scenario']
        assert key==launch['order'][i//11] and name==launch['cases'][key][i%11]['scenario']
        assert re.fullmatch(r'[-a-z0-9]+',name)
        original=launch['material'][key.split('-')[0]]
        assert original['zip']==r['zip']and r['complete']=='True'and r['expected_path']==r['observed_path']
        assert r['status']=='measured'and r['mode']=='full'and int(r['peak_committed_job'])<=8*1024**3
        assert pairs.setdefault(name,(r['answer_sha256'],r['document_sha256']))==(r['answer_sha256'],r['document_sha256'])
        check(folder/key/(name+'.begin.json'),r['begin_sha256'])
        item=obj(folder/key/(name+'.json'),r['result_sha256'])
        assert item['data']['session']==rec['session']and item['data']['zip']==r['zip']
        data=item['stats']
        n=max(int(r['answer_chars']),int(r['document_chars']))
        gate={1000:D('0.03'),10000:None,50000:D(1),2000000:D(60)}[n]
        protocol=r['section9']=='True'
        assert protocol==(i%11<6)
        internal={1000:D('0.025'),10000:None,50000:D('0.8'),2000000:D(45)}[n]if protocol else None
        warm=[D(r['warm'+str(j)])for j in range(1,6)if r['warm'+str(j)]]
        cold=D(r['cold_seconds'])
        assert len(warm)==int(r['runs'])==(1 if n==2000000 else 5)
        assert 0<min([cold,*warm]) and max(warm)==D(r['max_seconds'])and statistics.median(warm)==D(r['median_seconds'])
        assert cold==D(str(data['cold_seconds'])) and warm==list(map(lambda v:D(str(v)),data['samples_seconds']))
        def bit(v,x):return ''if x is None else str(v<=x)
        assert r['cold_pass']==bit(cold,gate)and r['warm_pass']==bit(max(warm),gate)and r['legacy_pass']==bit(max(warm),internal)
        assert (D(r['limit']) if r['limit'] else None)==gate and (D(r['internal'])if r['internal']else None)==internal
        for j,v in enumerate([cold,*warm]):
            plain.append(dict(series=key,zip=r['zip'],python=r['python'],scenario=name,path=r['observed_path'],max_chars=n,
                  section9=int(protocol),sample=j,phase='warm'if j else'first',seconds=str(v),
                  limit=str(gate)if gate else'',passed=bit(v,gate),prior_limit=str(internal)if j and internal else'',
                  prior_passed=bit(v,internal if j else None),peak_job=r['peak_committed_job'],record=r['result_sha256']))
    assert len(pairs)==11
    for key in launch['order']:
        obj(folder/key/'outcome.json',rec['reports'][key])
        for part in ('protocol6','extra','all'):
            for size in (1000,10000,50000,2000000,'all'):
                for phase in ('first','warm'):
                    side=[r for r in plain if r['series']==key and r['phase']==phase and size in (r['max_chars'],'all')
                          and part in ('protocol6'if r['section9']else'extra','all')]
                    if not side:continue
                    counted=[r for r in side if r['passed']]
                    old=[r for r in side if r['prior_passed']]
                    values=[D(r['seconds'])for r in counted or side]
                    groups.append(dict(series=key,part=part,max_chars=size,phase=phase,calls=len(side),
                        measured=len(counted),passed=sum(r['passed']=='True'for r in counted),worst=str(max(values)),
                        minimum=str(min(values)),prior_measured=len(old),prior_passed=sum(r['prior_passed']=='True'for r in old),
                        peak_job=max(int(r['peak_job'])for r in side)))
    assert all(sum(r['series']==k and r['phase']=='first'and r['passed']!='' for r in plain)==10 for k in launch['order'])
    return plain,groups
def timeproof():
    a,b=timing(OLD,'cc765ea32221445de787fc8498278da9d778d603c9aeabb1748f4f25ab2a081c',
                '335b194cdf20fbffa7f1e9af79c437d336999e63e8093c1b766be0c9176a3024')
    for key,v in [('first',18),('warm',60)]:
        sample=[r for r in a if r['series'].startswith('compact-')and r['phase']==key and r['passed']]
        assert len(sample)==(20 if key=='first'else 60) and sum(r['passed']=='True'for r in sample)==v
    print('Validated earlier time records without timing calls',len(a),len(b))
def release(sig,order):
    approved,location,rec,members,exe,nat=qa.approved('a2',sig)
    assert not approved['qualified'] and approved['method']==rec['method']
    assert order in ('ok','failed')
    names=dict(approval='qa/a2/input.json',native='native/run-'+approved['job']+'/complete.json',
         material='shipment/full/'+approved['package']+'/proof.json',author='execution/authorcheck/t2/complete.json',
         features310='qa/features/f2/3.10.11.json',features312='qa/features/f2/3.12.14.json',
         broad='broad/run-abi2/'+('complete'if order=='ok'else'failed')+'.json',
         windows='regression/windows-release02/complete.json',cli='regression/cli-release02/complete.json',
         posix='regression/posix-release02/complete.json',clients='clients/order/run-cl2/complete.json',
         carry='carry/x2/complete.json',mixtures='mix/b2/complete.json',timing='qa/timing/speed2/complete.json')
    return approved,rec,nat,names
def rehearsed(facts,doc,files):
    d=doc['author'];source=facts['author']
    path=A/Path(files['author']).parent
    assert d['synthetic']and not d['M7']and not d['held']and d['predictions_equal']
    assert d['program']==doc['approval']['method']and d['zip']==doc['approval']['zip']
    assert obj(path/'start.json',d['start'])['qualification']==facts['approval']
    eq=[]
    for version,key in d['source'].items():
        row=obj(path/version/'summary.json',key)
        assert row['count']==245 and row['metrics']==d['metrics']
        assert len(row['equality'])==10 and set(row['equality'].values())=={245}
        eq.append(dict(version=version,calls=row['count'],verified=10*row['count'],tokens=row['tokens'],
                       means=row['five_means'],semantic_hash=row['predictions'],all_fields_hash=row['complete']))
    assert len(eq)==2 and eq[0]['semantic_hash']==eq[1]['semantic_hash']
    suites=[];axes=[];guard=[]
    for setname,n in [('design',66),('transfer',125)]:
        test=d['metrics'][setname]
        for model,q in test['assessment'].items():
            assert q['n']==n==q['metrics']['pairs']
            assert q['clean_ok']+q['error_ok']==q['strict']and 0<=q['exact_with_type']<=q['exact']<=q['strict']<=n
            raw=q['metrics']['total']
            labels=dict(suite=setname,method=model,n=n)
            suites.append(dict(**labels,complete_strict=q['strict'],clean=q['clean'],clean_ok=q['clean_ok'],
                 error=n-q['clean'],error_ok=q['error_ok'],exact=q['exact'],exact_with_type=q['exact_with_type'],
                 **l.detail(raw,n,q['metrics'])))
            axes.extend(l.axes(raw,labels))
    for k,y in d['metrics']['controls'].items():
        guard.append(dict(panel=k,**y))
    assert sum(r['total'] for r in guard)==54 and len(suites)==10 and len(axes)==60
    return dict(author=suites,author_counts=axes,author_guards=guard,parity=eq)
def package(doc,dig,files):
    root=doc['approval'];sig=dig['approval']
    assert dig['native']==root['complete']and dig['material']==root['proof']
    native=doc['native'];r=doc['material']['info'];assert native['zip']==r['zip']==root['zip']
    checklist=[];reg=[];features=[]
    def add(what,passed,note,record):
        assert type(passed)is bool
        checklist.append(dict(item=what,ok=int(passed),detail=note,source=files[record],record=dig[record]))
    add('zip_bytes',r['zip_ok']and r['bytes']<=600000,r['bytes'],'material')
    add('exe_bytes',native['exe_pass']and native['exe_bytes']<=9000000,native['exe_bytes'],'native')
    add('zip_pair',doc['material']['identical'],root['zip'],'material')
    add('exe_pair',native['identical_rebuild']and native['inspected_both'],root['exe'],'native')
    for k in ('windows','cli','posix'):
        q=doc[k];t=q['checks'];home=(A/files[k]).parent
        src=obj(home/'identity.json',q['identity'])
        assert src['token']==sig and src['zip']==root['zip']and q['kind']==k and q['synthetic_only']
        n=4 if k=='cli'else 70
        assert n==t['tests'] and t['passed']==(t['successes']==n)
        if k=='windows':
            assert t['guard_active']and len(t['results'])==n and dict(collections.Counter(t['results'].values()))==t['counts']
            add('static_layout',t['static_passed']==t['static_total'],f"{t['static_passed']}/{t['static_total']}",k)
            for name,verdict in t['results'].items():reg.append(dict(suite=k,node=name,status=verdict))
        if k=='cli':
            for item in t['results']:reg.append(dict(suite=k,node=item['index'],status='passed' if item['pass_all']else'failed'))
        add(k,t['passed'],f"{t['successes']}/{n}",k)
    client=doc['clients']
    assert client['zip']==root['zip']and client['exe']==root['exe']and client['approval']==sig
    assert client['complete_scope']and client['synthetic_only'] and not client['technical'] and not client['contract_metrics']
    clientlog=[]
    for name,row in client['results'].items():
        assert 0<=row['passed']<=row['total']
        if name.startswith('direct-'):
            assert 'ok'not in row and row['complete'] and row['inputs']==row['total']
            valid=row['integration_discriminated'] and row['passed']==row['total']
        else:
            valid=row['ok']
        clientlog.append(dict(section=name,successful=row['passed'],total=row['total'],ok=int(valid)))
    assert sum(r['total']for r in clientlog)==client['total']==467 and sum(r['successful']for r in clientlog)==client['passed']
    add('clients',client['ok'],f"{client['passed']}/{client['total']}",'clients')
    for key in ('comparable','layout_ok','coordinate_shift_proved_with_gui','functional_checks'):
        add('clients_'+key,client[key],str(client[key]),'clients')
    b=doc['broad'];home=(A/files['broad']).parent
    request=obj(home/'request.json',b['inventory']['request.json'])
    assert request['approval']==sig and request['zip']==root['zip']and b['release_checked']
    for name,y in b['inventory'].items():
        assert Path(name).name==name and not (home/name).is_symlink()and h(home/name)==y
    counts=b['counts']
    assert len(b['rows'])==12 and all(sum(r[k]for r in b['rows'])==n for k,n in counts.items())
    add('abi_public',b['passed'],f"{counts['exact']}/288 + {counts['errors_ok']}/96",'broad')
    add('abi_token_tapes',b['token_tapes_exact'],f"{counts['tapes_equal']}/288",'broad')
    abi=[{k:r.get(k,'')for k in ('version','order','completed','passed','checked','exact','errors_ok',
         'tapes_equal','max_mean_error','features','evidence')}for r in b['rows']]
    for k in ('features310','features312'):
        t=doc[k]
        assert t['registered']==sig and t['zip']==root['zip']and t['method']==root['method']
        c=t['comparison'];ports=c['max_abs_by_port'];order=c['feature_order']
        assert order==['entropy','attention','cosine','novelty','paired'] and c['absolute_tolerance']==1e-12
        assert set(ports)==set(c['comparisons_by_port']) and len(ports)==7
        assert all(len(row)==5 and all(v>=0 for v in row)for row in ports.values())
        assert c['scalar_comparisons']==5*sum(c['comparisons_by_port'].values())
        limit=max(max(row)for row in ports.values())
        good=(c['synthetic_pairs']==49 and limit<=1e-12 and c['scalar_comparisons']>0)
        add(k,good,f"{c['scalar_comparisons']} max {limit}",k)
        for name,x in c['max_abs_by_port'].items():
            features.append(dict(version=t['version'],pairs=c['synthetic_pairs'],tokens=c['totals']['token_count'],
                                 scalars_all_ports=c['scalar_comparisons'],port=name,max_error=max(x),values=c['comparisons_by_port'][name],**dict(zip(order,x,strict=True))))
    z=doc['carry'];assert z['release']==sig
    a=z['compact'];b=z['phases']['optional']
    assert a['bytes']['zip']==r['bytes']and a['bytes']['exe']==native['exe_bytes'] and sum(a['bytes'].values())==a['total']
    add('carry',z['portable_ok']and z['rollback'],f"{a['negative']}/6 + {a['additional']}/5",'carry')
    add('compact_bytes',a['compact_ok'],a['total'],'carry')
    add('optional_local',z['optional_checked'],b.get('inputs',0),'carry')
    add('optional_size',b.get('pass_size',False),b.get('combined','unknown'),'carry')
    add('author_abi',doc['author']['predictions_equal'],'245 x 2','author')
    return dict(checks=checklist,clients=clientlog,regression=reg,abi=abi,features=features)
def mixture(d):
    home=A/'mix/b2'
    first=obj(home/'start.json',d['start'])
    assert h(A/'mix452.py')==first['program']and h(A/'mix/worker452.py')==first['worker']
    assert not d['official'] and d['controlled_calls']==100 and len(d['results'])==10
    profiles=table(Z/'mixtures/b2/profiles.csv',d['profiles'])
    refit=table(Z/'mixtures/b2/refit.csv',d['refit'])
    assert len(profiles)==624 and len(refit)==10
    assert sum(r['exactly_equal']=='True' for r in refit)==d['full_agreement']
    for r in refit:
        tag=r['scheme']+r['fold']+'-fixed'
        assert d['results'][tag]==r['receipt']
        w=obj(home/tag/'results.json',r['receipt'])
        assert w['archive']==r['archive']and w['start']==d['start']
    results=[]
    by=collections.defaultdict(dict)
    for r in profiles:
        v=l.Q(r['maximum'])
        assert (v<=l.Q(3,20))==(int(r['over'])==0)==(r['within_limit']=='True')
        key=tuple(r[k]for k in ('scheme','part','profile','level','version'))
        assert r['fold']not in by[key]
        by[key][r['fold']]=r
    for r in by.values():
        total=r['sum'];samples=[r[str(j)]for j in range(5)]
        assert len(r)==6 and all(sum(int(x[k]) for x in samples)==int(total[k])for k in ('n','over','changed_estimates','ambiguous_examples'))
        assert max(l.Q(x['maximum'])for x in samples)==l.Q(total['maximum'])
        assert sum(int(x['n'])*l.Q(x['mae'])for x in samples)==int(total['n'])*l.Q(total['mae'])
        if total['level']=='all':
            assert int(total['n'])==(2755 if total['part']=='T'else 300)
            results.append(total)
    return results
def collect(sig,*args):
    assert len(args)==12
    order,*codes=args
    q,rec,nat,files=release(sig,order)
    dig=dict(zip(files,[sig,q['complete'],q['proof'],*codes],strict=True))
    doc={k:obj(A/rel,dig[k])for k,rel in files.items()}
    assert doc['approval']==q and doc['native']==nat
    outcome={**package(doc,dig,files),**rehearsed(dig,doc,files)}
    outcome['mixtures']=mixture(doc['mixtures'])
    place=(A/files['timing']).parent
    timing_id=obj(place/'session.json',doc['timing']['session'])
    attempt=obj(place/'launch.json',timing_id['session_attempt'])
    assert attempt['release']==sig
    raw,groups=timing(place,dig['timing'],q['zip'])
    outcome['timings']=raw;outcome['time_groups']=groups
    sources=[dict(source=files[k],sha256=dig[k],area=k)for k in files]
    outcome['sources']=sources
    return outcome
def run(job,*args):
    assert re.fullmatch(r'h[0-9]+',job)
    target=Z/'engineering'/job
    assert not target.exists()
    reports=collect(*args)
    idx={stem+'.csv':emit(target/(stem+'.csv'),rows)for stem,rows in reports.items()}
    report=dict(utc=l.now(),arguments=list(args),approval=args[0],program=h(Path(__file__)),ledger=PIN,binding=SAFE,files=idx,
          checks_passed=sum(r['ok']for r in reports['checks']),checks_total=len(reports['checks']),real_validation=False)
    print('Engineering evidence',l.write(target/'complete.json',l.encode(report)+b'\n'))
    for r in reports['checks']:print(r['item'],r['ok'],r['detail'])
    for r in reports['time_groups']:
        if r['part']=='protocol6'and r['max_chars']=='all':print(r['series'],r['phase'],r['passed'],r['measured'])
if __name__=='__main__':
    if sys.argv[1:]==['static']:timeproof()
    else:run(*sys.argv[1:])
