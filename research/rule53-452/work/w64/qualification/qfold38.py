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
from transport799 import projection as j38
PINS={**parent.PINS,**j38.FIXED,**{
 "qualification/port38/plan.md": "7c139ea518d5c772646c79a0d08991fa120bcebb7a9550277cb0a52152779b4c",
 "qualification/qfold33.py": "1c021c8f1c0ac8e0f6a7c72cdba2eb433a23e5256742c30ccafcea5c8726ff7b",
 "qualification/port33/projections.json": "891300bb586ee4ab71c00edbac950cf4c9706e2a0f04ace12bf45844c34ef385",
 "edits/sixth36-complete.json": "c1227485f35a7bd0019a80ce5ef00f707ce4df26693e74b80a6fc681cbd401f3",
 "edits/sixth36-start.json": "d3c362587b73de9bd0e74c69281c71163ee07ccb6e44bfe2cdf59c0aece6a771",
 "xgj/models/full.json": "eade9006b776cf79166ac628b38094ae12893de008c52dc06826edd30d3b7ad6",
 "xgj/models/XGJ-799.json": "c939c0be958239af07027a1ee05df6621a06a25ec84ca74b78cc1ecdb99e47c5",
 "xgj/xgj64.py": "c909ead128fee325988e0a5d218dce4284187687ec33bcacc810a44ab4d11611",
 "xgj/observe.py": "3036354b4aea00fb1a5f7a51264ee11cf14356543497cef7298d9b0a70132d41",
 "runtime/light38/plan.md": "74dc9f51950a97c79a208ea7a43d1a657ba46643e91b9af876573fa1fb599075",
 "runtime/light38/project38.py": "4ea56f54d60778a9e6289a64a511550fc135d1f6c19ada791c2d7f0dd3de3b00",
 "runtime/light38/compliance/envelopes.json": "e7042cb333c630c98992a562fe9d805ae06949a92f70fe70843ca9fc972f7313",
 "xgj/start.json": "ac351dd41962e0d0a86d488cf73fbe84b123ab3105ec71f9cd8049d21ba6f52a",
 "xgj/lock.json": "945502e4bc046a69eeeb1788c0bd8fa39f3c244686eb8b25b7d7c0f79502031e",
 "xgj/training.json": "f3ccbca2f401028725b0bdb3c0c5714673d8baeb2b4a72721a27ce07d67150b3",
 "xgj/isolation.json": "131520b0baab50db07beb08ee3c173fe22dc85f163ffb0e627947aa302ca5039",
 "xgj/complete.json": "7dc9eaf00f56be147cdd8cffea5298be2f60e0cc86dde5eb3c049ea6bd8ea5da",
 "xgj/results.json": "b166c6846f13b3722c8672524cf2e92b0d0c0ce2f6aad71793c3ffe1e894e3f8",
 "xgj/full.json": "7a1e8d222da3a87e8987a66ee9f68a3736f46127dcf5ec9920709fa99041b32f",
 "xgj/menu.json": "5f4e991da49ba58af1fcdd0e3cf7fdcf99eec0a9b884ebbb527a1a7d38be1c5e",
 "transport799/plan.md": "9b75ce6ddff3acc6ff29fe81db07277cd711861b76c1cc5eecba34a97cc169e5",
 "transport799/registration.json": "895a03b03c2778d708e7e0d736b6c4d6c228e016a13f5a9fbc6f7e40c10d2faf",
 "transport799/projection.py": "c3e3c2d18cfe3f52909ce4721e0ec7249efcb8adca2d9b9a9e98cb4f670a8fb5",
 "transport799/projections.json": "96aa6565e8507fb1fd940b35b18547c3887b02977d2802134959363b27cbb654",
 "transport799/short799.py": "84d671362958dbec08d3c717da2b34751307ab0440eaa863ec2834de5c1a7a5d",
 "transport799/verify799.py": "572845db5611f9c174e783cf7df299374bbebc7ed4a6a6ad4da50b1e26dad5b9",
 "transport799/test799.py": "7eac68e324e7ba83115dbe29a2ab9617b5a872cd0acc44676a8149a8675ff032",
 "transport799/artificial.json": "47ee5730204ea893870d2b181474f2404c42d7f91728f002dfd981eda7b0efbb",
 "transport799/active/full.json": "6557db8ad0f577cdf5012206c545bb727a2f21ccb764f4992c8e951de3fd4ae3",
 "transport799/active/gkf0.json": "603823d83a6b4de1ba0a0d0542bddba930e1bae8a76dd5958aa97355deb3b72f",
 "transport799/active/gkf1.json": "423aa8a1af23c02bacd97445363463106847fbe8d187bc9273719b96616c9b9f",
 "transport799/active/gkf2.json": "49df79fd6078439dc705105ce94e22993a00b68000396a1c5333491acb8e675f",
 "transport799/active/gkf3.json": "b4724d8112ee12500275892e6168fa29e2f4f55fea42f3260829995fbc774a04",
 "transport799/active/gkf4.json": "77f60bcfde8de899158ed3881f4a8ea42446cf30c195fe6757b92ae4c698ee09",
 "transport799/active/v70.json": "c3c756d66b13dbd2329222f1241dd0e505d92dc24144c50b7a2d8e3904bcfb1e",
 "transport799/active/v71.json": "7030309629f4f00a6ce0b306713921c014974ae60e7adc315dafd293728e65fe",
 "transport799/active/v72.json": "0b0d08a64214c17601a4c555a4b3fffd085e6904a68e5b78c6b76ac892cfc933",
 "transport799/active/v73.json": "2d63f9e0eaad366cb1da7f7369e6f791864641f75d00560471795702a339cfa5",
 "transport799/active/v74.json": "365223f24c0f2cb69d0b64687cea7cd8f21ebe84f7c06919df889b76841807e1",
 "runtime/light38/first/L38/selected.json": "718333f2a74ef2ed4b013e8a7ae0f0505abb060f9b6531253a1ec479bef4b69e",
 "runtime/light38/first/L38/product/XGJ-799/L38/standard/receipt.json": "97088f50b4c13561d8ab752f497c6daf0f6d71bf9c8b65ffa1513bba49822600"
}}
RECIPES={'XGJ-799':[1,2,1,1,2,0]}
def check_pins():
    assert Path(j38.__file__).resolve()==W/'transport799/projection.py'
    j38.check_pins()
    for n,h in PINS.items():assert sha(safe_file(W/n))==h,n
    assert read(D/'port38/registration.json')['plan']==PINS['qualification/port38/plan.md']
    a=read(W/'edits/sixth36-complete.json')
    b=W/'edits/sixth36-start.json'
    assert a['start']==sha(b) and a['admissible'] and a['rows']==551 and a['changed']==a['signals']==0
    assert a['code']==PINS['edits/adjust.py']
    assert read(b)['files']['xgj/complete.json']==PINS['xgj/complete.json']
    for n,h in read(b)['files'].items():assert sha(safe_file(W/n))==h
    pre=read(W/'transport799/projections.json')
    assert pre['script']==PINS['transport799/projection.py'] and len(pre['rows'])==11
    assert pre['pins']==j38.FIXED
    synth=read(W/'transport799/artificial.json')
    assert synth['synthetic'] and set(synth['verified'])=={'3.10.11','3.12.14'}
    assert all(item['projection']==PINS['transport799/projections.json'] and item['code']==PINS['transport799/short799.py'] for item in synth['verified'].values())
bytehash=parent.bytehash
def projected(source,name,tag):
    assert name=='XGJ-799' and source['recipe']==RECIPES[name]==j38.RECIPE
    active,omit=j38.project(source,tag)
    key=tag or 'full'
    rec=read(W/'transport799/projections.json')['rows'][key]
    assert rec['full']==bytehash(source)
    q=W/'transport799/active'/(key+'.json')
    assert bytehash(active)==rec['active']==sha(q)
    assert digest(active)==rec['no_lf'] and omit==rec['omitted']
    if tag is None:
        assert rec['active']=='6557db8ad0f577cdf5012206c545bb727a2f21ccb764f4992c8e951de3fd4ae3'
        assert rec['no_lf']=='d33b605e8d3f7535dcf374b8aa5c71fd03b44f3d63218b3300914d197f685637'
    return active,omit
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
    record=dict(script=sha(Path(__file__)),pins=PINS,registration=sha(D/'port38/registration.json'),rows=rows,protocol_version='1.0.0')
    print('Projected',len(rows),write_json(D/'port38/projections.json',record))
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
    assert prefix=='XGJ'
    signed=read(fam/'results.json');trainlog=read(fam/'training.json')
    assert signed['lock']==sha(fam/'lock.json')
    assert signed['local_coords']==sha(fam/'local/coords.json')
    assert read(fam/'lock.json')['training']==sha(fam/'training.json')
    assert j in [str(n) for n in read(fam/'lock.json')['chosen'].values()]
    prior=read(fam/'local/coords.json')
    pins={p.relative_to(BASE).as_posix():sha(p) for p in [path,source,D/'qpaths64.py',SCRIPT,Path(__file__),
         fam/'complete.json',fam/'results.json',fam/'training.json',fam/'local/coords.json',fam/'lock.json',
         W/'registration.json',W/'data64.py',W/'flow64.py',V/'code/ground63.py',V/'code/lean63.py',V/'code/recount63.py']}
    pins.update({p.relative_to(BASE).as_posix():sha(p) for p in [D/'port38/projections.json',D/'port38/registration.json']+[W/n for n in PINS]})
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
