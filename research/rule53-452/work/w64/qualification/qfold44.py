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
import qfold38 as parent
import qfold41
P=D/'port44'
N=W/'xgn'
U=N/'p81'
bytehash=parent.bytehash
RECIPES={'XGN-81':[0,0,0,1,2,0,0]}
PINS={**parent.PINS,**qfold41.PINS,**read(P/'bindings.json')}
PINS['qualification/port44/bindings.json']='07fce88ce94d76f0ba35d4a8c3cc4e80007f46f6e07d66b17c5180c7c55dab38'
def check_pins():
    assert Path(__file__).resolve()==D/'qfold44.py'
    for n,h in PINS.items():assert sha(safe_file(W/n))==h,n
    parent.check_pins()
    assert qfold41.status()==PINS['qualification/qfold41.py']
    assert read(P/'registration.json')['plan']==sha(P/'plan.md')
    assert sha(P/'plan.md')=='3c0153a2a26e37629e7f9c89f732252be48307f90d1e551a781d23948db82ba5'
    for directory,batch in [('edits','eighth40'),('edits41','next40')]:
        entry=W/directory/(batch+'-start.json')
        out=read(W/directory/(batch+'-complete.json'))
        assert out['start']==sha(entry) and out['admissible'] and out['rows']==551 and out['changed']==out['signals']==0
        assert out.get('changed_legacy',0)==0 and out['decisions']==174116
        assert out['code']==sha(W/directory/'adjust.py')
        assert read(entry)['files']['xgn/complete.json']==sha(N/'complete.json')
        for n,h in read(entry)['files'].items():assert sha(safe_file(W/n))==h
    assert read(D/'port41/techgj03-complete.json')['after']==sha(D/'portable/techgj03/complete.json')
    dec=read(N/'lock.json')
    assert dec['chosen']['M']==81 and dec['definitions']['81']==RECIPES['XGN-81']
    assert read(N/'complete.json')['results']==sha(N/'results.json')
    assert read(N/'start.json')['definition']['control_recipes'][5]==parent.RECIPES['XGJ-799']
    for n,h in read(N/'start.json')['inputs'].items():assert sha(safe_file(W/n))==h,n
    pre=read(U/'projections.json')
    assert pre['reversible'] and len(pre['rows'])==11 and pre['parent']=='XGJ-799'
    assert pre['script']==sha(U/'project81.py') and pre['start']==sha(U/'start.json')
    assert read(U/'recovered.json')==dict(projections=sha(U/'projections.json'),start=sha(U/'start.json'),recovered=11,all_equal=True)
    a=read(U/'complete.json')
    assert a['source']==sha(U/'confirm81.py') and a['open_train_only'] and not a['trained'] and not a['admission']
    assert a['projections']==sha(U/'projections.json') and a['recovered']==sha(U/'recovered.json') and a['tested']==sha(U/'tested.json')
    assert a['original']==sha(N/'results.json') and a['fit_complete']==sha(N/'complete.json')
    assert a['cross_version'] and a['same_features'] and a['same_coordinates']
    assert a['numbers_per_python']==416720 and a['matched_per_python']==a['matched_parent_per_python']==2204
    for mode,file in [('test','tested'),('check','complete')]:
        x=read(U/(file+'.json'))
        assert x['weights']==sha(U/'projection-XGN-81.json')
        assert set(x['proofs'])=={'3.10.11','3.12.14'}
        for version,stamp in x['proofs'].items():assert sha(U/(mode+'-'+version+'.json'))==stamp
def projected(source,name,tag):
    assert name=='XGN-81' and source['recipe']==RECIPES[name]
    key=tag or 'full'
    rec=read(U/'projections.json')['rows'][key]
    raw=dict(source);raw.pop('recipe')
    record=read(N/'training.json')['folds'][key] if tag else read(N/'full.json')['complete_train']
    jrec=read(W/'xgj/training.json')['folds'][key] if tag else read(W/'xgj/full.json')['complete_train']
    assert record['twice'] and record['n']==jrec['n'] and record['fit_rows']==jrec['fit_rows']
    assert rec['raw']==record['sha256']==bytehash(raw)==sha(N/'models'/(key+'.json'))
    assert rec['has_recipe']==(tag is None) and bytehash(raw if tag else source)==rec['original']
    tree=raw.pop('witness')
    assert bytehash(raw)==record['details']['sha_xgj']==jrec['sha256']==sha(W/'xgj/models'/(key+'.json'))
    base,omitted=parent.projected(dict(raw,recipe=parent.RECIPES['XGJ-799']),'XGJ-799',tag)
    assert bytehash(base)==rec['parent']
    gate=tree[0][0][0]
    assert all(len(seq)==44 and all(type(v) is float and math.isfinite(v) for v in seq) for seq in gate)
    assert len(gate)==3 and all(v>0 for v in gate[1])
    assert digest(gate)==rec['gate81']==record['details']['conditional']['training'][0][0]['gate']['coeff']
    out=dict(base,gate81=gate,recipe=RECIPES[name])
    assert rec['active']==bytehash(out)==sha(U/'active'/(key+'.json'))
    assert rec['without_lf']==digest(out)
    if tag is None:assert bytehash(out)==sha(U/'projection-XGN-81.json')
    # Independent reconstruction from active values and the archived residual. No reference model is needed.
    rest=U/'inactive'/(key+'.json.z')
    assert sha(rest)==rec['residual']
    blob=zlib.decompress(rest.read_bytes())
    assert H(blob)==rec['residual_raw']
    row=strict(blob)
    assert row['contains_recipe']==(tag is None)
    r=row['residual']
    holes=r['witness']
    assert holes[0][0][0] is None
    holes[0][0][0]=out['gate81']
    assert jbytes(holes)==jbytes(tree)
    assert r['xz'][1] is r['locator'][1][0] is r['locator'][1][1][1] is None
    r['xz'][1]=out['xz'][1];r['locator'][1][0]=out['locator'][1][0];r['locator'][1][1][1]=out['locator'][1][1][1]
    q=r['letters'][2]
    assert q[:2]==[None,None] and q[2][:2]==[None,None]
    r['letters'][2]=[*out['letters'][:2],out['letters'][2]+[q[2][2]]]
    for k in ('heads','forest'):
        assert not set(r[k])&set(out[k])
        r[k].update(out[k])
    for k in ('theta','conditional','hist','whole','tables'):
        assert k not in r
        r[k]=out[k]
    assert bytehash(r)==rec['raw']
    if tag is None:r.update(recipe=out['recipe'])
    assert bytehash(r)==rec['original']
    omitted.update(witness_residual=rec['residual'],witness_archive=rec['residual_raw'])
    return out,omitted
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
    record=dict(script=sha(Path(__file__)),pins=PINS,registration=sha(D/'port44/registration.json'),rows=rows,protocol_version='1.0.0')
    print('Projected',len(rows),write_json(D/'port44/projections.json',record))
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
    assert info['bytes']<=600000 and info['recipe']==RECIPES[model_name]
    fam,j,source=get(model_name,raw)
    prefix=model_name.split('-')[0]
    assert prefix=='XGN'
    signed=read(fam/'results.json');trainlog=read(fam/'training.json')
    assert signed['lock']==sha(fam/'lock.json')
    assert signed['local_coords']==sha(fam/'local/coords.json')
    assert read(fam/'lock.json')['training']==sha(fam/'training.json')
    assert j in [str(n) for n in read(fam/'lock.json')['chosen'].values()]
    prior=read(fam/'local/coords.json')
    pins={p.relative_to(BASE).as_posix():sha(p) for p in [path,source,D/'qpaths64.py',SCRIPT,Path(__file__),
         fam/'complete.json',fam/'results.json',fam/'training.json',fam/'local/coords.json',fam/'lock.json',
         W/'registration.json',W/'data64.py',W/'flow64.py',V/'code/ground63.py',V/'code/lean63.py',V/'code/recount63.py']}
    pins.update({p.relative_to(BASE).as_posix():sha(p) for p in [D/'port44/projections.json',D/'port44/registration.json']+[W/n for n in PINS]})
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
