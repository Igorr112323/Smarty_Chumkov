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
PINS={
'qualification/active/plan.md':'2372bc2c705ecfbd4fb531476838863d77b7746182667451235e01edc8946d30',
'qualification/qfold64.py':'49d097801d3d5fd828d3230543330ba73e78e162f504d3ac8e7ddb748e19d6d6',
'qualification/qchild64.py':'216ad369c1bcdc15aaee43bc4db091dc2e2abe66879e1df267404de7568fba74',
'qualification/qpaths64.py':'cf867a5185a3b086a4c83f1c6491f5607e9313fca7409f7526529eae2ce97114',
'xu/models/XU-4843.json':'5add8ea9bc502050776a33325627ff7b02fafff06b95ea1b09b4bafbe6ac3b4d',
'xm/models/XM-3127.json':'929dde72905a87abc09f65ae11f95ed29c589a5ff237f69c124da7ed077fdae7',
'xp/models/XP-2982.json':'b185bab05c360e58eade48b18f7d3bc69fa3684b433254842f38be7ba00f47b4',
'xu/xu64.py':'3300d7287315238254e236b95c32537b2f642d39449286b817d42a36a2f2711e',
'xu/complete.json':'d0edc4bce2647f7f2e6432a7efb21d98ef44f5fdf77d2f2ade3f0aa15a6d9c41',
'xp/complete.json':'23c883d9a6ba283ec0d7bacb34195c583d2ca132802ecf8088822be4ec5d7fe4',
'edits/plan.md':'8a1f9c70e130702ed0e44db7887eaf873dd7e9d804b50f2bd733e723bc37cbca',
'edits/adjust.py':'91f351b39d54bec021bf5778f09f353e7b286d099f48d39a767776ae1f66ea8c',
'edits/edcheck.py':'be0345f2378a0cba95f1ec247779af6ab513b77691614d5cd818d3c6e455c888',
'edits/first20-complete.json':'d213c85d890f581bdca9d30c4d448e972b4e379417405ece4be0e9f7d8970b6d',
'edits/third21-complete.json':'6c2cd9f7bcd2b9baf8fed644f27e22cb5e15740668b0932c7cf679a7f4a15113'}
RECIPES={'XM-3127':[12,.70,7],'XU-4843':[1,12,0,.70,3]}
def check_pins():
    for n,h in PINS.items():assert sha(safe_file(W/n))==h,n
    assert read(D/'active/registration.json')['plan']==PINS['qualification/active/plan.md']
    for stem in ('first20','third21'):
        t=read(W/'edits'/(stem+'-complete.json'))
        assert t['admissible'] and t['rows']==551 and t['signals']==t['changed']==0 and t['code']==PINS['edits/adjust.py']
        assert t['start']==sha(W/'edits'/(stem+'-start.json'))
def projected(source,name,tag):
    assert source['recipe']==RECIPES[name]
    common={'conditional','heads','hist','recipe','theta','whole'}
    if name=='XM-3127':
        assert set(source)==common
        return source,{}
    assert name=='XU-4843' and set(source)==common|{'forest','joint'}
    joint=source['joint']
    assert len(joint)==2 and all([len(q) for q in h]==[54,54,55,55,69,69,70] for h in joint)
    assert all(type(t) in (float,int) and math.isfinite(t) for layer in joint for v in layer for t in v)
    forest=source['forest']
    assert set(forest)=={'E','T','W'} and all(len(forest[t][1])==72 for t in forest)
    old={k:v for k,v in source.items() if k!='joint'}
    if tag is None:
        old['recipe']=[12,0,.70,3];ref=W/'xp/models/XP-2982.json'
    else:
        old.pop('recipe')
        ref=W/'xp/models'/(tag+'.json')
        assert sha(ref)==read(W/'xp/training.json')['folds'][tag]['sha256']
    assert jbytes(old)==jbytes(read(ref))
    active=dict(source,forest={'W':forest['W']},joint=[None,joint[1]])
    dropped={'forest.'+k:digest(forest[k]) for k in ('E','T')}
    dropped['joint.0']=digest(joint[0])
    assert jbytes(dict(active,forest=dict(active['forest'],E=forest['E'],T=forest['T']),joint=[joint[0],active['joint'][1]]))==jbytes(source)
    return active,dropped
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
            rows[key+'|'+str(tag)]=dict(file=sha(p),full=digest(original),active=digest(proj),dropped=skip)
    assert len(rows)==22
    record=dict(script=sha(Path(__file__)),pins=PINS,registration=sha(D/'active/registration.json'),rows=rows,protocol_version='1.0.0')
    print('Projected',len(rows),write_json(D/'active/projections.json',record))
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
    assert prefix in ('XM','XN','XL','XO','XP','XQ','XR','XT','XU','XV','XW','XX','XY','XZ')
    signed=read(fam/'results.json');trainlog=read(fam/'training.json')
    assert signed['lock']==sha(fam/'lock.json')
    assert signed['local_coords']==sha(fam/'local/coords.json')
    assert read(fam/'lock.json')['training']==sha(fam/'training.json')
    assert j in [str(n) for n in read(fam/'lock.json')['chosen'].values()]
    prior=read(fam/'local/coords.json')
    pins={p.relative_to(BASE).as_posix():sha(p) for p in [path,source,D/'qpaths64.py',SCRIPT,Path(__file__),
         fam/'complete.json',fam/'results.json',fam/'training.json',fam/'local/coords.json',fam/'lock.json',
         W/'registration.json',W/'data64.py',W/'flow64.py',V/'code/ground63.py',V/'code/lean63.py',V/'code/recount63.py']}
    pins.update({p.relative_to(BASE).as_posix():sha(p) for p in [D/'active/projections.json',D/'active/registration.json']+[W/n for n in PINS]})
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
