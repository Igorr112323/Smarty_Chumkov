"""Replay evidence. Independently authenticate both DAGs using only recorded training indices,
open numerical fold receipts and the frozen release roster. Does not invoke the training driver."""
from pathlib import Path
import sys,os,hashlib,itertools
sys.path.insert(0,str(Path(__file__).resolve().parent))
from proofkit63 import read,filehash,digest,sat,ensure,listed,phase,suffix,META,SCHEMES,raw,csvbytes
ALL='A B C D E F FACTS G H J L K FACTORY M N O Q RTEACH R SLEARN S T U V W X Y ZTEACH Z AA AC AD AE AF AG AH AI'.split()
JOINT=['P'+s for s in 'HABCDEF']
BUILD='ABCDEHJK'
FOLDS=[k+str(i) for k in SCHEMES for i in range(5)]
FULL=FOLDS+['full','repeat']
AUX=dict(FACTS='combine63',FACTORY='factory63',RTEACH='teacherR63',SLEARN='trainS63',ZTEACH='teacherZ63')
PIN='6e7a06c42a9e033b6dcc14ba837559e8652fac5731018e3839efdca7aa70c1be'
def body(d,*keys):return {k:v for k,v in d.items() if k not in keys}
def same(a,b):
    assert raw(a)==raw(b)
    return digest(a)
def factory(root,code):
    head=read(root/'factory/start.json')
    assert head['stages']==BUILD and head['source']==filehash(code/'factory63.py')
    assert head['training']=={s:filehash(root/s/'training.json') for s in BUILD}
    out=read(root/'factory/ready.json')
    assert out['start']==filehash(root/'factory/start.json') and set(out['training'])==set(BUILD)
    rows={}
    for name in BUILD:
        x=ensure(root/'factory'/(name+'.json'),out['training'][name])
        assert x['full_repeat_exact'] and x['total_fits']==12 and set(x['reports'])==set(FULL)
        sets={}
        for key in FULL:
            p=root/'factory'/key/(name+'.json')
            rec=ensure(p,x['reports'][key])
            assert rec['stage']==name and rec['key']==key
            if key in FOLDS:
                assert rec['bases']==read(root/'A/training.json')['training'][key]['fit_rows']
            else:assert rec['bases']==digest(list(range(551)))
            sets[key]=body(rec,'utc')
        same(body(sets['full'],'key'),body(sets['repeat'],'key'))
        rows[name]=sets
    return rows
def checkroots(ev,tree,code):
    facts=read(tree/'facts/start.json')
    assert facts['parents']=={s:filehash(tree/s/'lock.json') for s in 'ABCDEF'}
    same(body(facts,'utc','parents'),body(read(ev/'facts/start.json'),'utc','parents'))
    for n in ('factory/start.json','AG/axis.json'):
        same(body(read(ev/n),'utc','training'),body(read(tree/n),'utc','training'))
    assert read(tree/'AG/axis.json')['code']==filehash(code/'fitAGrepair63.py')
def teacher(tree,s,train):
    loc=tree/s/('layers' if s=='S' else 'teacher')
    start=read(loc/'start.json');end=read(loc/'ready.json')
    first=filehash(loc/'start.json')
    last=filehash(loc/'ready.json')
    if s=='S':
        assert train['predecessor']==last and end['checks']==filehash(loc/'checks.json')
        assert read(loc/'checks.json')['zero_identical']
        items=end['proof']
        assert set(items)==set(FULL) and end['start']==first
    else:
        assert train['teacher']==last and end['plan']==start['plan']
        items=end['groups']
        assert set(items)==set(FOLDS+['full'])
        if s=='R':assert end['n_fits']==35 and end['repeats']==2
        if s=='Z':assert end['start']==first
    standardized={}
    for key,pin in items.items():
        loc2=loc/(key+'.json') if s=='S' else loc/key/'proof.json'
        entry=ensure(loc2,pin)
        if s=='S':
            assert entry['source']==first and entry['repeat']
            simple=body(entry,'source')
        else:
            assert entry['start']==first
            simple=body(entry,'start','utc')
            assert len(entry['folds'])==(5 if key=='full' else 3)
            for thing in entry['folds']:
                assert thing['crossings' if s=='R' else 'intersection']==0
                assert thing['repeat']
        standardized[key]=digest(simple)
        if key in FOLDS and s in ('S','R'):
            ref=train['training'][key]
            field='parent' if s=='S' else 'teacher'
            assert ref[field]==pin
            ref[field]=standardized[key]
    return dict(started=body(start,'utc'),rows=standardized)
def normalized(tree,s):
    a,b,c,d=[read(tree/s/n) for n in META[:4]]
    sat([x['utc'] for x in (a,b,c,d)])
    assert c['start']==filehash(tree/s/META[0]) and c['training']==filehash(tree/s/META[1])
    assert d['lock']==filehash(tree/s/META[2]) and a['combinations']==c['size']
    refs={}
    if s in JOINT:
        z='A' if s=='PH' else s[1]
        assert a['source']==filehash(tree/'facts/start.json')
        assert a['parent']==filehash(tree/z/'lock.json') and b['parent']==filehash(tree/z/'training.json')
    else:
        assert set(b['training'])==set(FOLDS)
        if s in ('R','Z','S'):refs['lineage']=digest(teacher(tree,s,b))
        if s=='N':
            assert b['source']==filehash(tree/'A/training.json')
            refs['source_A']=digest(body(read(tree/'A/training.json'),'utc'))
            b['source']=refs['source_A']
        elif s=='M':
            assert b['parent']==filehash(tree/'A/training.json')
        elif s not in ('A','S'):
            parent='Y' if len(s)>1 else 'F' if s in ('G','L') else 'A'
            assert b['predecessor']==filehash(tree/parent/'training.json')
    if (tree/s/'full.json').is_file():
        path='Y/full.json' if len(s)>1 else 'S/layers/ready.json' if s=='S' else 'factory/A.json'
        full=read(tree/s/'full.json')
        assert full['repeat'] and full['parent']==filehash(tree/path)
        refs['full']=full['model']
    refs.update(start=digest(body(a,'utc','parent','source')),
                fit=digest(body(b,'utc','parent','predecessor','teacher')),
                decision=digest(body(c,'utc','training','start')),results=digest(body(d,'utc','lock')))
    return refs,b,c,d
def inputs(ev,rep,src,open_receipt=None):
    plan=src/'plans/reproduction'
    reg=read(plan/'registration.json')
    begin=read(rep/'begin.json');prior=read(rep/'fixed.json')
    assert reg['plan_sha256']==begin['plan']==prior['plan']==filehash(plan/'plan.md')==PIN
    assert begin['inputs']=={'audit/isolation.json':read(open_receipt or ev/'audit/open.json')['receipt_file'],
         'audit/reference.json':filehash(ev/'audit/reference.json')}
    code=src/'code'
    assert begin['driver']==filehash(code/'repeat63.py') and prior['driver']==filehash(code/'replicate63.py')
    sat([reg['utc'],begin['utc'],prior['utc']])
    assert begin['new']=='replay63-01' and begin['original']=='w63'
    h=prior['inputs']
    assert len(h)==6
    rs=ensure(ev/'rubert/start.json',h['rubert/start.json'])
    rf=ensure(ev/'rubert/proof.json',h['rubert/proof.json'])
    assert rs['source']==filehash(code/'rebuildB63.py') and rf['all_equal']
    assert rf['start']==h['rubert/start.json'] and rs['lexical']==h['oldrun/A/train_L.z']
    assert rs['expected']['sha256']==h['rubert/train_B1.z']==h['rubert/train_B2.z']
    assert [x['sha256'] for x in rf['results']]==[rs['expected']['sha256']]*2
    assert h['oldref/train.in.z']==read(ev/'R/teacher/start.json')['cache']
    assert h['rubert/proof.json']==read(ev/'Z/teacher/start.json')['encoder']
    return begin,prior
def steps(ev,rep,code):
    time=read(rep/'begin.json')['utc']
    presented={};programs=[]
    for key in ALL:
        record=read(rep/'steps'/(key+'.json'))
        if key=='O':
            # N had already trained. Completing its receipt overlapped with the beginning of O.
            sat([read(rep/'N/full.json')['utc'],record['started'],time,record['utc']])
        else:sat([time,record['started'],record['utc']])
        time=record['utc']
        entry=AUX.get(key,'fit'+key+('repair' if key=='AG' else '')+'63')
        assert record['module']==filehash(code/(entry+'.py')) and record['name']==key
        first=ALL.index(key)<ALL.index('K')
        assert record['driver']==filehash(code/('repeat63.py' if first else 'replicate63.py'))
        args=(['--store']+(['--signals'] if key!='A' else [])) if key in tuple('ABCDEF') else []
        assert record['args']==args and len(record['log'])==64 and record['logfile'].startswith(key+'-')
        if key=='N':
            x=record['continuation']
            assert x['recorded']==filehash(code/'recordN63.py') and x['recheck']==filehash(code/'refit63.py')
            assert not x['fit_repeated_for_fix'] and x['only_parent_difference']=='utc'
            assert x['parents']==[filehash(z/'A/training.json') for z in [ev,rep]]
            assert x['canonical_A']==record['evidence'][0]['hashes']['source_A']
        names=JOINT if key=='FACTS' else [] if key in AUX else [key]
        for s,b in zip(names,record['evidence'],strict=True):
            assert b['family']==s and s not in presented
            ok=read(rep/'checked'/(s+'.json'))
            sat([record['started'],read(rep/s/'start.json')['utc'],read(rep/s/'results.json')['utc'],ok['utc'],time])
            assert b==body(ok,'utc')
            presented[s]=b
        programs.append(dict(step=key,started=record['started'],finished=record['utc'],program=entry+'.py',
            code_sha256=record['module'],driver_sha256=record['driver'],log_sha256=record['log'],
            families=' '.join(names),continuation=key=='N'))
    return presented,programs

def split_integrity(ev,rep,open_receipt=None):
    # For permitted open training only. Z has unlabelled integer indices. No IDs, text or predictions.
    q=read(ev/'A/training.json')['training']
    status=read(open_receipt or ev/'audit/open.json')['schemes']
    rows=[]
    for scheme in SCHEMES:
        sets=[];ids=set(range(551));sizes=status[scheme]['sizes']
        for i in range(5):
            key=scheme+str(i)
            a,b=[read(base/f'Z/teacher/{key}/proof.json') for base in (ev,rep)]
            assert a['included']==b['included'] and a['fit']==b['fit']==digest(a['included'])==q[key]['fit_rows']
            assert sorted(set(a['included']))==a['included']
            train=set(a['included'])
            assert len(train)==551-sizes[i]-sizes[(i+1)%5] and train<ids
            sets.append(train)
        tests=[ids-(sets[i-1]|sets[i]) for i in range(5)]
        assert list(map(len,tests))==sizes and set.union(*tests)==ids
        for i,a in enumerate(sets):
            t,c=tests[i],tests[(i+1)%5]
            assert a==ids-t-c and not t&c
            key=scheme+str(i)
            assert digest(sorted(a))==q[key]['fit_rows']
            for r in (ev,rep):
                zin=read(r/f'Z/teacher/{key}/proof.json')
                rin=read(r/f'R/teacher/{key}/proof.json')
                assert zin['fit']==rin['fit']
                assert rin['lineage']['crossings']==0 and rin['lineage']['sources_verified']
                for shift in (2,3,4):
                    j=(i+shift)%5
                    rf=next(d for d in rin['folds'] if d['inner']==j)
                    zf=next(d for d in zin['folds'] if d['block']==j)
                    ix,hold=sorted(a-tests[j]),sorted(tests[j])
                    assert rf['test']==zf['case']==digest(hold)
                    assert rf['train']==zf['fit']==digest(ix)
                    assert rf['n_target']==zf['size_target']==len(hold)
                    assert rf['n_fit']==zf['rows']==len(ix)
            rows.append(dict(scheme=scheme,fold=i,train=len(a),calibration=len(c),test=len(t),shared_indices=0,
                train_sha256=digest(sorted(a)),calibration_sha256=digest(sorted(c)),test_sha256=digest(sorted(t)),
                source_components=533,shared_components=status[scheme]['fold_intersections'],
                scheme_sha256=status[scheme]['sha256'],inner_partitions_per_teacher=3))
        for r in (ev,rep):
            z=read(r/'Z/teacher/full/proof.json');d=read(r/'R/teacher/full/proof.json')
            assert z['included']==sorted(ids) and z['fit']==d['fit']==digest(sorted(ids))
            for j in range(5):
                f=next(u for u in d['folds'] if u['inner']==j);g=next(u for u in z['folds'] if u['block']==j)
                assert f['train']==g['fit'] and f['test']==g['case']
                if scheme=='v7':
                    assert f['test']==digest(sorted(tests[j])) and f['train']==digest(sorted(ids-tests[j]))
    return rows
def verify_stage(ev,rep,s,report):
    first=normalized(ev,s);second=normalized(rep,s)
    a,b,c,d=first
    assert a==second[0]
    same(body(b,'utc','predecessor','teacher','parent'),body(second[1],'utc','predecessor','teacher','parent'))
    assert report['published']==filehash(ev/s/'results.json')
    assert report['reproduced']==filehash(rep/s/'results.json')
    assert report['options']==c['size'] and report['choices']==c['frozen']
    cert=read(ev/'certificates/counts'/(s+'.json'))['checksums']
    u=report['hashes']
    for k,v in a.items():assert v==u[k],(s,k)
    for k in ('grid.g63','coords.z'):assert u[k]==cert[k]
    assert filehash(ev/s/'grid.g63')==u['grid.g63']
    for key in ('signals.z','grid.g63','coords.z'):
        if key=='signals.z' and s in JOINT:continue
        assert len(u[key])==64
    assert set(d['metrics'])=={'gkf.C','gkf.T','v7.C','v7.T'}
    assert all(len(v)==len(c['frozen'])+1 for v in d['metrics'].values())
    cases=sum(len(v) for v in d['metrics'].values())*551
    for label,payload in d['metrics'].items():
        for k,v in payload.items():
            assert len(v['folds'])==5 and len(v['total'])==25 and len(v['coords'])==64
    return dict(family=s,options=c['size'],fold_matrices_C=10*c['size'],locked_recipes=len(c['frozen']),
        C_T_verifications=cases,plan_sha256=read(ev/s/'start.json')['plan'],grid_sha256=u['grid.g63'],
        normalized_start_sha256=u['start'],normalized_fit_sha256=u['fit'],normalized_decision_sha256=u['decision'],
        normalized_results_sha256=u['results'],coordinate_archive_sha256=u['coords.z'],signals_sha256=u.get('signals.z',''),
        full_model_sha256=u.get('full',''),original_receipt=report['published'],repeat_receipt=report['reproduced'],
        same_decision=True,same_grid=True,same_coordinates=True,same_counts=True)
def builds(ev,rep,s,code,report,slate):
    rebuilt=rep/'rebuilt'
    mirror=ensure(rebuilt/(s+'.json'),read(rebuilt/'complete.json')['families'][s])
    assert mirror['family']==s and mirror['program']==filehash(code/'reissue63.py')
    assert mirror['options']==report['options'] and mirror['record']==filehash(rep/'checked'/(s+'.json'))
    assert mirror['study']==report['hashes']
    rel='ship'+suffix(s)+'/'+s+'/index.json'
    origin=read(ev/rel)
    made=ensure(rep/rel,mirror['build'])
    same(body(origin,'utc','items'),body(made,'utc','items'))
    assert made['identical']
    results=[]
    for a,b,x in zip(origin['items'],made['items'],mirror['packages'],strict=True):
        assert a['selection']==filehash(ev/s/'lock.json') and b['selection']==filehash(rep/s/'lock.json')
        same(body(a,'selection'),body(b,'selection'))
        approved=slate[x['name']]
        assert a['name']==approved['name'] and a['stage']==approved['stage']==s
        assert a['sha256']==x['original']==approved.get('erratum',{}).get('original',approved['sha256'])
        assert approved['sha256']==x['validation']
        assert x['config']==approved['config']==a['config'] and x['model']==approved['model_sha256']==a['model_sha256']
        assert x['raw_weights']==approved['raw_weights']==a['raw_weights'] and x['theta']==approved['theta']==a['theta']
        results.append(dict(name=a['name'],family=s,option=a['index'],original_bytes=a['bytes'],validation_bytes=approved['bytes'],
          correction=x['original']!=x['validation'],original_sha256=x['original'],validation_sha256=x['validation'],
          config=x['config'],compact_model=x['model'],canonical_weights=x['raw_weights'],theta=x['theta'],
          package_match=True,receipt=mirror['record']))
    assert [x['option'] for x in results]==report['choices']
    return results
def replay(ev,src,rep=None,open_receipt=None):
    if rep is None:rep=ev/'replay'
    code=src/'code';start,prior=inputs(ev,rep,src,open_receipt)
    for z in (ev,rep):checkroots(ev,z,code)
    refs=factory(ev,code)
    same(refs,factory(rep,code))
    final=read(rep/'rebuilt/complete.json')
    assert final['plan']==PIN and final['prior']==filehash(rep/'fixed.json') and final['initial']==filehash(rep/'begin.json')
    assert final['proof']==filehash(code/'reissue63.py') and final['primary_roster']==filehash(ev/'slate.json')
    assert final['model_fitting'] and final['validation_calls']==final['acceptance_calls']==final['semantic_calls']==0
    states=ensure(rep/'rebuilt/factory.json',final['factory'])
    assert states['program']==final['proof']
    assert states['verified']=={s:{t:dict(weights=e['weights'],archive=e['archive'],A=e['bases'])
                for t,e in items.items()} for s,items in refs.items()}
    table,programs=steps(ev,rep,code)
    sat([start['utc'],programs[0]['started'],programs[-1]['finished'],final['utc']])
    slate=read(ev/'slate.json')
    rows=[];archives=[];folds=split_integrity(ev,rep,open_receipt)
    assert len(folds)==10
    index={x['name']:x for x in slate['candidates']}
    for s in slate['plan_stage_order']:
        reg=table[s]
        name=verify_stage(ev,rep,s,reg)
        records=builds(ev,rep,s,code,reg,index)
        name.update(unicode_corrections=sum(t['correction'] for t in records),
            every_archive_identical=True,build_proof=final['families'][s])
        rows.append(name);archives.extend(records)
    assert len(rows)==len(table)==len(final['families'])==39
    assert sum(r['options'] for r in rows)==final['choices']==555153
    assert sum(r['C_T_verifications'] for r in rows)==643568
    assert len(archives)==len(index)==final['original_zips']==final['measured_zips']==253
    assert {x['name'] for x in archives}==set(index)
    assert sum(x['correction'] for x in archives)==final['unicode_zips']==139
    return {'reproduction.csv':rows,'reproduction-steps.csv':programs,'reproduction-archives.csv':archives,
            'reproduction-splits.csv':folds}
