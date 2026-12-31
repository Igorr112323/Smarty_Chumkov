"""Audit all published fold coordinate decisions, token signals and original counts."""
from qpaths64 import *
import ground63,lean63,struct
from common63 import slim,test_set
SCRIPT=D/'qchild64.py'
HEADER=re.compile(r'(?m)^[ \t]*##[ \t]+(?:[a-zA-Z]+-)?[0-9]+[ \t]*\r?(?:\n|$)')
def signature(traces,theta):
    def risk(row):
        a,b,c,d,e=row
        return max(0.,min(1.,.14*a+.06*(1.-b)+.28*(1.-c)+.25*min(1.,d/14.)+.27*(1.-e)))
    h=hashlib.sha256()
    for x in traces:
        for (l,r),z in zip(x['coords'],ground63.channels(x['lm'],theta),strict=True):
            h.update(struct.pack('<II6d',l,r,*z,risk(z)))
    return h.hexdigest()
import qfold33 as parent
PINS={**parent.PINS,**{
 "qualification/qfold33.py": "1c021c8f1c0ac8e0f6a7c72cdba2eb433a23e5256742c30ccafcea5c8726ff7b",
 "qualification/port33/projections.json": "891300bb586ee4ab71c00edbac950cf4c9706e2a0f04ace12bf45844c34ef385",
 "edits/sixth36-start.json": "d3c362587b73de9bd0e74c69281c71163ee07ccb6e44bfe2cdf59c0aece6a771",
 "edits/sixth36-complete.json": "c1227485f35a7bd0019a80ce5ef00f707ce4df26693e74b80a6fc681cbd401f3",
 "xgi/start.json": "7055743e18733202b05c533c5891eca7239b1f7abf9e2abbe9cd4a15d0b4b552",
 "xgi/training.json": "0f4c249c88369a027cc2749355b5803ae57eb6a5651485441ccdb9f7cb087510",
 "xgi/full.json": "8b70c63125ca04f9936e69bcd378e5d442da3c6943a65a6505876eca87c047e9",
 "xgi/models/full.json": "929aa9c79b99166ed92da41e28ce8267e69185ba658e46d4aaa57e65cd92c0ce",
 "xgi/models/XGI-4215.json": "f11707c656acdff6353a45c155aedc7fcd063dde4f86114d0cee910c02fccc9d",
 "xgi/menu.json": "e6be66d962874db710d9d572968e86c77cab723219f32e0ab0fc0c98793ee158",
 "xgi/complete.json": "3d0a8a6df8f1699dd617d5442180cd4f325c0069c4e3ab1410b220b2859307db",
 "xgi/results.json": "523208cd0128cd7299e3c7cd632590fe9edd31a5aa5cacda923127e47b1f96dc",
 "xgi/lock.json": "0b235632150c8b4da31e407d55c3f513d91c2f6e847fa5de44079464a1b3954e",
 "xgi/xgi4215.py": "93969935262cbd027359ce195fe92edf2a197419b0eed097be3e26e1bbdbaf66",
 "xgi/project4215.py": "c049d21c9bdd210cfe18710ce1427503b90c2dd8ea204dfb381ae2c3e183893b",
 "xgi/check4215.py": "4d1d260a77fe9b52cfaeb93f9befa4db3f88e675ab93e24dcbc3dbc2d4db977f",
 "xgi/cuts64.py": "e09a23f4755d8b2bc826b4d097835a2bb20c553f97a4b97f28f1c6e0835cc97f",
 "xgi/xgi64.py": "fc1e784f156456e9456b7ef3862c94073b823fa42e31eed57b872a8f6bb95d93",
 "xgi/plan.md": "8e21676b362e5ebdbd7cd6e1be9c243fdf17a931cf8c21085e47320d2fb57c61",
 "xgi/projection-plan.md": "1a3809e89e6cb27f7c684f1a838bfe4d150481675b55ac59d6d3bd993562c9eb",
 "xgi/projection-start.json": "2616e2e5881beac3aa33cf46a7d73446881d4b13a1aa4ad86a2bcfbd335c11f6",
 "xgi/projection-test-3.10.11.json": "24aa37a6e03cb035ede736567160d4b6bd80b570137aadddc8c483c7d273328d",
 "xgi/projection-test-3.12.14.json": "d9219b78254bd687a623b9f825a03287d54b3d9e1226addc3c5c360057e4ff22",
 "xgi/projection-tested.json": "a87a30a1fefafe1b556e8a0866d18ebfd72de5cd23a03b54cb0ee06519e9aeb0",
 "xgi/projection-XGI-4215.json": "c37c2cfc819d6d5fc92adbcea65957ca74c90a7e955cd3a83927c824fe6cdc2c",
 "runtime/light39/plan.md": "d08786484e448a24f2879b15539f5ff9bdf46b89d43a317890129f4761d99e16",
 "qualification/port39/plan.md": "49fdd0f0e6e4d197c5be462e0ab51ea831a05519c409d98d8dbb541fd6e132bc"
}}
RECIPES={'XGI-4215':[1,3,2,2,2,2,2]}
def check_pins():
    parent.check_pins()
    for n,h in PINS.items():assert sha(safe_file(W/n))==h,n
    assert read(D/'port39/registration.json')['plan']==PINS['qualification/port39/plan.md']
    name='edits/sixth36'
    t=read(W/(name+'-complete.json'))
    assert t['admissible'] and t['rows']==551 and t['signals']==t['changed']==0 and t['code']==PINS['edits/adjust.py']
    p=W/(name+'-start.json')
    assert t['start']==sha(p) and read(p)['files']['xgi/complete.json']==PINS['xgi/complete.json']
    for k,h in read(p)['files'].items():assert sha(safe_file(W/k))==h
bytehash=parent.bytehash
def projected(source,name,tag):
    assert name=='XGI-4215' and source['recipe']==RECIPES[name]
    orig,rec=parent.trained('xgi',tag)
    assert bytehash(source)==bytehash(dict(orig,recipe=RECIPES[name]))
    record=rec['details']
    prior,trained=parent.trained('xgd',tag)
    assert record['sha_xz']==trained['sha256'] and rec['fit_rows']==trained['fit_rows'] and rec['n']==trained['n']
    assert set(orig)==set(prior)|{'joint'}
    assert bytehash({k:v for k,v in orig.items() if k!='joint'})==trained['sha256']
    recipe=parent.RECIPES['XGD-523']
    active,skip=parent.projected(dict(prior,recipe=recipe),'XGD-523',tag)
    forecast=dict(active,recipe=source['recipe'])
    rank,heads=forecast.pop('locator')[1]
    center,scale,plus,minus=forecast.pop('xz')[1]
    forecast['xx']=[rank,heads[1]]
    forecast['drop']=[center,scale,minus[0]]
    skip.update({'xz.1.plus':digest(plus),'xz.1.minus.remaining':digest(minus[1:])})
    heads=orig['joint']
    assert sorted(heads)==list('012345')
    skip.update({'joint.'+k:digest(row) for k,row in heads.items() if k!='3'})
    rows=heads['3']
    assert len(rows)==3 and all(len(v)==111 and all(map(math.isfinite,v)) for v in rows)
    assert all(map(math.isfinite,center+scale+minus[0]))
    assert len(center)==len(scale)==len(minus[0])-1==52
    zero=[row[22:40]+row[87:] for row in rows]
    assert all(z==0 for z in zero[0]) and len(zero[0])==42
    forecast['keep']=[row[:22]+row[40:87] for row in rows]
    skip['joint.3.zeroed']=digest(zero)
    assert sorted(forecast)==sorted(["conditional","drop","forest","heads","hist","keep","theta","whole","xx"]+['recipe'])
    assert sorted(forecast['heads'])==list('EHR') and list(forecast['forest'])==['W']
    # Convert all active values back into the signed predecessor, then into the full XGI.
    actual=dict(forecast,recipe=recipe)
    r,h=actual.pop('xx')
    actual['locator']=[None,[r,[None,h]]]
    m,s,coef=actual.pop('drop')
    actual['xz']=[None,[m,s,plus,[coef]+minus[1:]],None,None,None]
    complete=[a[:22]+b[:18]+a[22:]+b[18:] for a,b in zip(actual.pop('keep'),zero,strict=True)]
    assert bytehash(actual)==bytehash(active)
    assert bytehash(dict(prior,joint={**heads,'3':complete},recipe=forecast['recipe']))==bytehash(source)
    if tag is None:
        assert bytehash(forecast)=='3bd3315b877e113b49c424edb075eaf30bd5bde74b9e6dc833df4ceaa5a851ea'
        assert digest(forecast)=='e1c87c8a9a0e312195ee3a3309a7c5e9e820139e157c66fd6ba1be4533e2621f'
        assert bytehash({k:v for k,v in forecast.items() if k!='recipe'})==PINS['xgi/projection-XGI-4215.json']
    return forecast,skip
def projection_tests():
    check_pins()
    rows={}
    for key,recipe in RECIPES.items():
        d=W/key.split('-')[0].lower()
        for tag in [None]+[s+str(k) for s in ('v7','gkf') for k in range(5)]:
            p=d/'models'/((key if tag is None else tag)+'.json')
            if tag:assert sha(p)==read(d/'training.json')['folds'][tag]['sha256']
            original=read(p)
            if tag:original['recipe']=recipe
            proj,skip=projected(original,key,tag)
            rows[key+'|'+str(tag)]=dict(file=sha(p),full=digest(original),active=digest(proj),active_sha256=bytehash(proj),dropped=skip)
    assert len(rows)==11
    record=dict(script=sha(Path(__file__)),pins=PINS,registration=sha(D/'port39/registration.json'),rows=rows,protocol_version='1.0.0')
    print('Projected',len(rows),write_json(D/'port39/projections.json',record))
def get(model_name,raw):
    prefix,j=model_name.split('-')
    family=W/prefix.lower()
    assert family.parent==W and family.is_dir() and prefix.isalpha() and j.isdigit()
    source=family/'models'/(model_name+'.json')
    assert sha(source)==read(family/'full.json')['models'][model_name]
    master=read(source)
    release=raw['model']
    assert release['recipe']==read(family/'menu.json')['menu'][int(j)]
    active,omitted=projected(master,model_name,None)
    assert jbytes(active)==jbytes(release)
    assert master['theta']==raw['theta']
    return family,j,source
def run(tag,model_name,path,h,*,dry=False):
    assert re.fullmatch(r'[-A-Za-z0-9]+',tag)
    projection_tests()
    dest=D/'portable'/tag
    folder=dest/'package'
    raw,info=unpack64(path,h,folder)
    assert info['name'] in (model_name,'TECH-'+model_name) and info['entries']==86
    fam,j,source=get(model_name,raw)
    prefix=model_name.split('-')[0]
    assert prefix=='XGI'
    signed=read(fam/'results.json');trainlog=read(fam/'training.json')
    assert signed['lock']==sha(fam/'lock.json')
    assert signed['local_coords']==sha(fam/'local/coords.json')
    assert read(fam/'lock.json')['training']==sha(fam/'training.json')
    assert j in [str(n) for n in read(fam/'lock.json')['chosen'].values()]
    prior=read(fam/'local/coords.json')
    pins={p.relative_to(BASE).as_posix():sha(p) for p in [path,source,D/'qpaths64.py',SCRIPT,Path(__file__),
         fam/'complete.json',fam/'results.json',fam/'training.json',fam/'local/coords.json',fam/'lock.json',
         W/'registration.json',W/'data64.py',W/'flow64.py',V/'code/ground63.py',V/'code/lean63.py',V/'code/recount63.py']}
    pins.update({p.relative_to(BASE).as_posix():sha(p) for p in [D/'port39/projections.json',D/'port39/registration.json']+[W/n for n in PINS]})
    begin=begin_once(dest/'start.json',dict(files=pins,source_model=model_name,info=info,smoke=dry))
    g,_,_,splits,groups,rc=source_train()
    ids=range(12) if dry else range(len(g))
    selected=[g[i] for i in ids]
    cfgs={};configs={};lookup={};coordinates={};assign={}
    for s,fold in splits.items():
        for k in range(5):
            code=s+str(k);p=fam/'models'/(code+'.json')
            rec=trainlog['folds'][code];tr,cal,test=role(fold,k)
            assert sha(p)==rec['sha256'] and rec['fit_rows']==digest(tr)
            model=dict(read(p),recipe=raw['model']['recipe'])
            product,omitted=projected(model,model_name,code)
            cfgs[code]=dict(raw,model=product,theta=product['theta'])
            configs[code]=dict(omitted=omitted,sha=sha(p),fit=digest(tr),n=len(tr),envelope=digest(cfgs[code]),engine=digest(product),theta=digest(product['theta']))
        for part in ('C','T'):
            scope=s+'.'+part
            assign[scope]=[(fold[i]-int(part=='C'))%5 for i in ids]
            lookup[scope]=[s+str(k) for k in assign[scope]]
            coordinates[scope]=[prior[scope][j][i] for i in ids]
    assert len(set(t['theta'] for t in configs.values()))==10
    print('Fold weights and assignments verified',model_name,len(selected),now(),flush=True)
    data=[[r['model_output'],r['document_text']] for r in selected]
    blocks=[[b for b,_ in lean63.prepare(a,HEADER.sub('\n',d))] for a,d in data]
    expected={scope:[signature(b,cfgs[t]['theta']) for b,t in zip(blocks,labels,strict=True)] for scope,labels in lookup.items()}
    message=jbytes(dict(name=info['name'],packages=info['model_decoded'],weights=cfgs,data=data,lookup=lookup))
    across={}
    for exe in (os.environ['PY10'],sys.executable):
        call=[exe,'-I','-B','-S','-X','utf8',str(SCRIPT)]
        r=subprocess.run(call,cwd=folder,env=env_clean(),input=message,capture_output=True,timeout=1800)
        if r.returncode:
            issue=r.stderr.decode('utf8','replace').splitlines()
            raise ValueError(('isolated',r.returncode,[l[:180] for l in issue if 'qchild64.py' in l],issue[-1].split(':')[0] if issue else ''))
        rec=strict(r.stdout)
        assert rec['no_full_fit'] and rec['version']=='0.4.1'
        ver=rec['python'];assert ver in ['3.10.11','3.12.14']
        report={}
        for s,batch in rec['results'].items():
            hashes,actual=zip(*batch)
            assert list(hashes)==expected[s],('feature vectors',s,sum(h!=x for h,x in zip(hashes,expected[s])))
            spans=[[[t['start'],t['end']] for t in row['spans']] for row in actual]
            assert spans==coordinates[s],('decisions',s,sum(u!=v for u,v in zip(spans,coordinates[s])))
            stats,mat=counters(selected,actual,rec['method'],True)
            stats.update(vector_hash=digest(hashes),output=digest(actual))
            if not dry:
                check=strict(jbytes(slim(test_set(selected,spans,assign[s]))))
                assert check==signed['metrics'][s][j]
                assert check['coords']==stats['coord_sha'] and check['total']==stats['total']
                stats.update(folds=check['folds'],passed_folds=check['passed_folds'])
            report[s]=stats
        assert set(report)==set(coordinates)
        across[ver]=write_json(dest/(ver+'.json'),report)
        print('Product.verify_fold',model_name,ver,len(selected)*4,4*sum(t['tokens'] for t in report.values())//4,across[ver],now(),flush=True)
    assert set(across)=={'3.10.11','3.12.14'} and len(set(across.values()))==1
    assert all(sha(BASE/n)==h1 for n,h1 in pins.items())
    assert verify_directory(path,folder,h)==info['entries']
    n=4*len(selected);tokens=sum(t['tokens'] for t in report.values())
    complete=dict(utc=now(),begin=begin,source_model=model_name,source_sha=sha(source),model=info,train_only=True,rehearsal=dry,
              n_calls_per_runtime=n,full_fit_not_loaded=True,tokens_per_runtime=tokens,features_per_runtime=tokens*5,configs=configs,
              directory=folder.relative_to(D).as_posix(),reports=across)
    lock(dest/'complete.json',complete)
    print('Approved identity',model_name,'dry',dry,'sha',sha(dest/'complete.json'),flush=True)
if __name__=='__main__':
    if sys.argv[1:]==['project']:
        projection_tests();sys.exit(0)
    mode,tag,model,path,h=sys.argv[1:]
    assert mode in ('test','full')
    run(tag,model,Path(path),h,dry=mode=='test')
