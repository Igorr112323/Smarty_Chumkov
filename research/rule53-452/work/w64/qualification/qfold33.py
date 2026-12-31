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
import qfoldxx as old
PINS={**old.PINS,**{
 "qualification/port33/plan.md": "446317cb734ab3c535e3288cca089e4f9faf6039d58740ec34d202b648ea0303",
 "qualification/qfoldxx.py": "4a601c6cd98bfa729cf7b9e71a6815fe9a0d21f299173a626a099b2beb2c5699",
 "edits/fourth30-complete.json": "8a9752a73f4ab18ae286aefced7741e616c39d20b9d35c6aeb4ae24dbc15de44",
 "review/standings/round7/order.json": "d8db68b98b24ba5e023cd7c0abe238ddd4c5860b678754fb51ec5b03a410437b",
 "runtime/light33/project33.py": "77ed59506e9209896567da513f8e4100e91190677a7fbba0c8ad7a90c2ba760f",
 "xz/active/folds.json": "08113db7c168d5b1743bb0fbe0326138c9a284848d02ea2d0bda3d2aefddb401",
 "xz/transport/spanver/xz64.py": "7a99076894ec0d186b4ab3c953446d665eb7eee358ce5683912bdd2090b6ae85",
 "xgd/xgd64.py": "22a45d85537816d3d305756664d807716d5d86b3272fad9fb2fabf1f6082776f",
 "xga/xga64.py": "06c2746f52aeaf9f76f4377edef66f44bbb1e154d2f85917f50ca70db1d435b6",
 "xgd/training.json": "5f2ce5b6303e957311fabb25f904e20773c2c9d1938ac894ba8f428b83d0f706",
 "xgd/results.json": "358e6da876de33321bb34ce7a84e860beabc28a03027f68b98eb272172509673",
 "xgd/lock.json": "a20337264552f9f1dabd2001f4338b4bfa6823c8a7fda86b5d684bc50373bcfb",
 "xgd/menu.json": "d7f0e44f03458b9b9de2c229ccdbb3efd272647bb09995e22b189a99e6853dbe",
 "xgd/complete.json": "f8606c923c5c4aa867a04b038f07498bb74bdecf00fb1f7d388b6d6babc8c184",
 "xgd/full.json": "3df01615547c706b35073003a36af17901fe7147ac9eccde669ba5ed560d6a7a",
 "xgd/models/full.json": "91244e1a7f46095717d741453da72a815ce22b860e69d63666ca1f0e86506191",
 "xgd/models/XGD-523.json": "6d82573936d05690681ff96a7f49deda1db3db8c55340778a758dd177f3421bc",
 "xz/training.json": "685772680e26b02e8d9ecc2026689737bd5c4c3addfb656359dce5b6caefe8f6",
 "xz/results.json": "52f3953087b1459e20165b5d4f9f23e5a3f36ca511cc9e4dfd6ed97271fe7c04",
 "xz/lock.json": "2333f310f27014022572ad08a9d3b5773fc0b16ce5404661fa8059d6f0b8c9ef",
 "xz/menu.json": "7e903f487fa7dd83f1068041473787a321f31a6f56c49579b1e901ecf5fb8f33",
 "xz/complete.json": "2cd5fe059cc0ec48f169654b54096ea2eabd85673eae83ffb3e826be0a2ce9be",
 "xz/full.json": "bebf8f4a74b3ffc1dc892a5a7f16b1880791f9c21b122f06b5f87604731fbb1b",
 "xz/models/full.json": "91244e1a7f46095717d741453da72a815ce22b860e69d63666ca1f0e86506191",
 "xz/models/XZ-2901.json": "4d15bff53f19b2d75562f2902f91668e59f20d0fe2a0f073410a06bb9a92dc59",
 "xga/training.json": "d257c0547e54f8636deb582a39be84c99519c5c0a315f7e80223fe1dcf2eb091",
 "xga/results.json": "a285873b78c07c4b49c2faa8b4d5e23cca45fe140423c63c31267be77a7859f1",
 "xga/lock.json": "28d2172f016fd178762c7b6c9fa8ca733adca0633257db0ce1bea4923ca13566",
 "xga/menu.json": "8b9bd3eec2b318616c0abcfeab5f34f7233b759da49441ffaa880d668cb84bea",
 "xga/complete.json": "5cc27c59c410c8a3114ad41daa32a56dc92f80003dbd3a1c0f50e3e3bae07a78",
 "xga/full.json": "b926fbf9309402a4ff980971f6dc9a34619a36637e362e0de8b48d56e4775a47",
 "xga/models/full.json": "85eccb8eca9a42d0ec4284b6b67bde2685ce797530fd60ee36992ccb3628366c",
 "xga/models/XGA-159.json": "81c25b16f326b530c50d845b4d8107d3cd5796f9f6a672e69f6ba4f59438545e",
 "xx/training.json": "a7b0c79511dbd90aefc41c3e87126a8c79e5bdb4e1f326641748b2ee04bb5c8c",
 "xx/results.json": "ac2c8addf5b37ac96d63ba95c48e85b7243804cb65609e3396312472141c58d5",
 "xx/lock.json": "944c2d0770b3c4af11cc42c9f9ef177d52e4ad1424b6ce8afba4166a34f14ea2",
 "xx/menu.json": "c9b70ac704c88c24ca7c7dcb500969583079cd535a353232568334c9e75890a9",
 "xx/complete.json": "a5927fc10fce7e14d0893827a642f49eb317eb918876e261e0574a58e8cde3d2",
 "xx/full.json": "22d685266ca64567f4aebdc59473e6bab2e39d3a5b4381a69abfb264ff62c251",
 "xx/models/full.json": "a0f7f2a9f67eea06fb919c67d67a138b54d49abe60ea354f2f8f9dbf6c9f0026",
 "xx/models/XX-1208.json": "6e2b573a4867e4e2eae5ce92cfdf58e2150189c7f7dd138bbd207e7e4a934756",
 "xp/training.json": "cf341f5aa479dced12f541b6d2f43ba0758199ce363700b294b42ebe5df2a14f",
 "xp/results.json": "40da0e58e063f12eb075c8f5980ffad58f720239efb66dc68d6a4d4e99209d62",
 "xp/lock.json": "5c4f9c9d5ff1e549b4dc696f44780feace9ec5b0a798113318d32778dbaef37d",
 "xp/menu.json": "0fc722e6a0f6e32506cf9387c66f2dadbe6fdd47382000ebe2aedb190b178339",
 "xp/complete.json": "23c883d9a6ba283ec0d7bacb34195c583d2ca132802ecf8088822be4ec5d7fe4",
 "xp/full.json": "1383fdda75564d18162b695caa63f216da9bee25ab7d5351d2ea3e9b7bca0e6a",
 "xp/models/full.json": "8288d027500fe77179d11b7ee747d94842d070fc19fec21b633f2c28b773ba54",
 "xp/models/XP-2982.json": "b185bab05c360e58eade48b18f7d3bc69fa3684b433254842f38be7ba00f47b4"
}}
RECIPES={'XGD-523':[0,0,2,0,2,2,3],'XZ-2901':[1,2,2,0,2,1,1],'XGA-159':[0,12,0,.7,2,3]}
ACTIVE={'XGD-523':'a2322bad9fc763a844220849af754b3eb21dde9812bed87b2bd08c7e1e0dfe7b',
        'XZ-2901':'4d15bff53f19b2d75562f2902f91668e59f20d0fe2a0f073410a06bb9a92dc59',
        'XGA-159':'3b0f9fecb631e4bf3bf406f0821a9500fb2345207fa8854eab642bedd90fbafc'}
def bytehash(x):
    return H((json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False,ensure_ascii=False)+'\n').encode())
def check_pins():
    old.check_pins()
    for n,h in PINS.items():assert sha(safe_file(W/n))==h,n
    assert read(D/'port33/registration.json')['plan']==PINS['qualification/port33/plan.md']
    t=read(W/'edits/fourth30-complete.json')
    assert t['admissible'] and t['rows']==551 and t['signals']==t['changed']==0 and t['code']==PINS['edits/adjust.py']
    assert t['start']==sha(W/'edits/fourth30-start.json')
def trained(fam,tag):
    d=W/fam
    base=d/'models'/((tag or 'full')+'.json')
    rec=read(d/'training.json')['folds'][tag] if tag else read(d/'full.json')['complete_train']
    assert rec['twice'] and rec['sha256']==sha(safe_file(base))
    data=read(base)
    assert bytehash(data)==rec['sha256']
    return data,rec
def projected(source,name,tag):
    assert source['recipe']==RECIPES[name]
    case=name.split('-')[0].lower()
    orig,rec=trained(case,tag)
    parent,xx=trained('xx',tag)
    assert rec['fit_rows']==xx['fit_rows'] and rec['n']==xx['n']
    if case=='xga':
        extra={'qda'}
        assert len(orig['qda'])==2 and all(len(q)==5 for q in orig['qda'])
    else:
        extra={'schema','law','xz'}
        assert orig['schema']=='xz64.1' and len(orig['law'])==7 and len(orig['xz'])==5
        for family in ('xgd','xz'):
            sister,frec=trained(family,tag)
            assert rec['fit_rows']==frec['fit_rows'] and rec['sha256']==frec['sha256']
        for (mu,s,a,b),n in zip(orig['xz'],(22,52,66,52,14),strict=True):
            assert len(mu)==len(s)==n and len(a)==len(b)==5 and all(len(row)==n+1 for row in a+b)
    assert set(orig)==set(parent)|extra and not extra.intersection(parent)
    assert bytehash({k:v for k,v in orig.items() if k not in extra})==xx['sha256']
    base,skip=old.projected(dict(parent,recipe=old.RECIPES['XX-1208']),'XX-1208',tag)
    proj=dict(base,recipe=RECIPES[name])
    restore={k:orig[k] for k in extra if k!='xz' and not (case=='xz' and k=='schema')}
    skip.update({k:digest(v) for k,v in restore.items()})
    if case!='xga':
        xz=orig['xz']
        skip.update({'xz.'+str(i):digest(v) for i,v in enumerate(xz) if i!=1})
        if case=='xz':
            rank,heads=proj.pop('locator')[1]
            proj.update(schema=orig['schema'],xx=[rank,heads[1]],switch=xz[1])
            if tag:
                ah=read(W/'xz/active/folds.json')['files'][tag]
                assert sha(W/'xz/active'/(tag+'.json'))==ah==bytehash(proj)
        else:proj['xz']=[None,xz[1],None,None,None]
    actual=dict(proj)
    if case=='xz':
        rank,head=actual.pop('xx')
        actual['locator']=[None,[rank,[None,head]]]
        actual['xz']=[None,actual.pop('switch'),None,None,None]
    if case!='xga':actual['xz']=[v if i!=1 else actual['xz'][1] for i,v in enumerate(orig['xz'])]
    actual.update(restore)
    actual.pop('recipe')
    kept=actual['locator'][1]
    loc=orig['locator']
    actual['locator']=[loc[0],[kept[0],[loc[1][1][0],kept[1][1]]]]
    actual['forest']=dict(actual['forest'],E=orig['forest']['E'],T=orig['forest']['T'])
    assert bytehash(actual)==rec['sha256']
    expected=proj if case=='xz' and tag is None else dict(orig,recipe=RECIPES[name])
    assert bytehash(source)==bytehash(expected)
    if tag is None:assert bytehash(proj)==ACTIVE[name]
    return proj,skip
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
    assert len(rows)==33
    record=dict(script=sha(Path(__file__)),pins=PINS,registration=sha(D/'port33/registration.json'),rows=rows,protocol_version='1.0.0')
    print('Projected',len(rows),write_json(D/'port33/projections.json',record))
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
    assert prefix in ('XZ','XGA','XGD')
    signed=read(fam/'results.json');trainlog=read(fam/'training.json')
    assert signed['lock']==sha(fam/'lock.json')
    assert signed['local_coords']==sha(fam/'local/coords.json')
    assert read(fam/'lock.json')['training']==sha(fam/'training.json')
    assert j in [str(n) for n in read(fam/'lock.json')['chosen'].values()]
    prior=read(fam/'local/coords.json')
    pins={p.relative_to(BASE).as_posix():sha(p) for p in [path,source,D/'qpaths64.py',SCRIPT,Path(__file__),
         fam/'complete.json',fam/'results.json',fam/'training.json',fam/'local/coords.json',fam/'lock.json',
         W/'registration.json',W/'data64.py',W/'flow64.py',V/'code/ground63.py',V/'code/lean63.py',V/'code/recount63.py']}
    pins.update({p.relative_to(BASE).as_posix():sha(p) for p in [D/'port33/projections.json',D/'port33/registration.json']+[W/n for n in PINS]})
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
