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
 "qualification/port36/plan.md": "c55653a3bc0e35f26eda8f1c831fd252b2bce2ac934b9cebf5faaa9244188c4f",
 "qualification/qfold33.py": "1c021c8f1c0ac8e0f6a7c72cdba2eb433a23e5256742c30ccafcea5c8726ff7b",
 "qualification/port33/projections.json": "891300bb586ee4ab71c00edbac950cf4c9706e2a0f04ace12bf45844c34ef385",
 "edits/fifth33-complete.json": "a71ab9a377b7fc04918c0533bbf471eecf5caf1fb1aa894aed155ca679231284",
 "edits/fifth33-start.json": "94969e93b3d58c6c0b508c65d7808834d2e980d4d8fd3995da0910627040b16f",
 "xge/models/full.json": "c09d820744d0d128e0fb17cef80c3df6ecfdde3c8da525bf0cc9e8de9bc90374",
 "xge/models/XGE-15.json": "fb9f3847b621bb2ad312af5659b9147e52bb0a11b975ee7a87cbb84ed776fd8a",
 "xge/xge64.py": "2d8cf57c07935b662213e106287a8e3e9b0210318b8c2762746bf142a2b81830",
 "xge/observe.py": "3036354b4aea00fb1a5f7a51264ee11cf14356543497cef7298d9b0a70132d41",
 "runtime/light36/plan.md": "5a43f88291b7d1fff4aa418b79ad6657a95034efbb8485e9ce1a1db79a9943ef",
 "runtime/light36/project36.py": "7bab6c752b0cd31477b3db409deb3c3894953776d0d0cf50451903b17ae0ed8d",
 "runtime/light36/audit-b/summary.json": "899b2895f50f7112ec7acc7354b9f98ed8cda56b7e5c48fbe29e1a3cb4287e87",
 "runtime/light36/edges/edge.json": "85bbec09d24b3ae9a8724b71d304d98fe2c8abeb0eb0baf5e0b26a9275211826",
 "runtime/light36/compliance/envelopes.json": "c106636df06a035e21034640e683b06edfb087feb937216201d19e054016660c",
 "xge/start.json": "d73afb868997837d2b1ffadadf7c54a113e14d6f036b2cbcca6705ed44604036",
 "xge/lock.json": "7ede28fced92db9a63d60b1120d1e5d6637100813e14656768ee11a984a83f8a",
 "xge/training.json": "f6d7bd262e7b09ed07d9101022949e1a38b51177723a682b1ac188584d2fa930",
 "xge/isolation.json": "b051d8175d4409e61e710191b1540f5d230e0d352b80d59d128c0a21fd6bbbce",
 "xge/complete.json": "8769abd992e533a9be5c45b3e34518b21a5134c1c713176223afbf91d6538f23",
 "xge/results.json": "df2d2351a42217ad9bb9e889ee2a4d891e585d6b43f3621bedff75c304588fcb",
 "xge/full.json": "d96fa1cbacc76f95c50406f8e20f8f23e60d16255c234b839ad1b89605fdb36a",
 "xge/menu.json": "705f849cb8d1c33584676661f0fee4595c1739543e47a854fa4d88fa089fcd56"
}}
RECIPES={'XGE-15':[2,-1,0,0,0]}
def check_pins():
    parent.check_pins()
    for n,h in PINS.items():assert sha(safe_file(W/n))==h,n
    assert read(D/'port36/registration.json')['plan']==PINS['qualification/port36/plan.md']
    name='edits/fifth33'
    t=read(W/(name+'-complete.json'))
    assert t['admissible'] and t['rows']==551 and t['signals']==t['changed']==0 and t['code']==PINS['edits/adjust.py']
    p=W/(name+'-start.json')
    assert t['start']==sha(p) and read(p)['files']['xge/complete.json']==PINS['xge/complete.json']
    for k,h in read(p)['files'].items():assert sha(safe_file(W/k))==h
bytehash=parent.bytehash
def projected(source,name,tag):
    assert name=='XGE-15' and source['recipe']==RECIPES[name]
    orig,rec=parent.trained('xge',tag)
    assert bytehash(source)==bytehash(dict(orig,recipe=RECIPES[name]))
    record=rec['details']
    prior,trained=parent.trained('xgd',tag)
    assert record['sha_xz']==trained['sha256'] and rec['fit_rows']==trained['fit_rows'] and rec['n']==trained['n']
    assert set(orig)==set(prior)|{'benefit'}
    assert bytehash({k:v for k,v in orig.items() if k!='benefit'})==trained['sha256']
    assert len(orig['benefit'])==2
    for norm,heads in orig['benefit']:
        assert len(norm)==52 and len(heads)==4 and all(len(row)==52 for row in heads)
        assert all(math.isfinite(n) for v in [norm,*heads] for n in v)
    recipe=parent.RECIPES['XGD-523']
    active,skip=parent.projected(dict(prior,recipe=recipe),'XGD-523',tag)
    skip.update({'benefit.'+str(i):digest(v) for i,v in enumerate(orig['benefit'])})
    forecast=dict(active,recipe=source['recipe'])
    assert bytehash(dict(forecast,recipe=recipe))==bytehash(active)
    assert bytehash(dict(prior,benefit=orig['benefit'],recipe=forecast['recipe']))==bytehash(source)
    if tag is None:
        assert bytehash(forecast)=='8e5af322749fb37e18f1bc9a547864425fcbbd78b6cbef0e976fca3f7c93a7a8'
        assert digest(forecast)=='883df2e3daf529b2754c6ec272aedf0e07f47e772c5d3dccfdef7e911bb1eb94'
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
    record=dict(script=sha(Path(__file__)),pins=PINS,registration=sha(D/'port36/registration.json'),rows=rows,protocol_version='1.0.0')
    print('Projected',len(rows),write_json(D/'port36/projections.json',record))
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
    assert prefix=='XGE'
    signed=read(fam/'results.json');trainlog=read(fam/'training.json')
    assert signed['lock']==sha(fam/'lock.json')
    assert signed['local_coords']==sha(fam/'local/coords.json')
    assert read(fam/'lock.json')['training']==sha(fam/'training.json')
    assert j in [str(n) for n in read(fam/'lock.json')['chosen'].values()]
    prior=read(fam/'local/coords.json')
    pins={p.relative_to(BASE).as_posix():sha(p) for p in [path,source,D/'qpaths64.py',SCRIPT,Path(__file__),
         fam/'complete.json',fam/'results.json',fam/'training.json',fam/'local/coords.json',fam/'lock.json',
         W/'registration.json',W/'data64.py',W/'flow64.py',V/'code/ground63.py',V/'code/lean63.py',V/'code/recount63.py']}
    pins.update({p.relative_to(BASE).as_posix():sha(p) for p in [D/'port36/projections.json',D/'port36/registration.json']+[W/n for n in PINS]})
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
