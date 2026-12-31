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
def projected(source,model):
    if isinstance(model,dict):
        assert isinstance(source,dict)
        return {k:projected(source[k],v) for k,v in model.items()}
    return source
def get(model_name,raw):
    prefix,j=model_name.split('-')
    family=W/prefix.lower()
    assert family.parent==W and family.is_dir() and prefix.isalpha() and j.isdigit()
    source=family/'models'/(model_name+'.json')
    assert sha(source)==read(family/'full.json')['models'][model_name]
    master=read(source)
    release=raw['model']
    assert release['recipe']==read(family/'menu.json')['menu'][int(j)]
    assert projected(master,release)==release
    assert master['theta']==raw['theta']
    return family,j,source
def run(tag,model_name,path,h,*,dry=False):
    assert re.fullmatch(r'[-A-Za-z0-9]+',tag)
    dest=D/'portable'/tag
    folder=dest/'package'
    raw,info=unpack64(path,h,folder)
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
            product=projected(model,raw['model'])
            cfgs[code]=dict(raw,model=product,theta=product['theta'])
            configs[code]=dict(sha=sha(p),fit=digest(tr),n=len(tr),envelope=digest(cfgs[code]),engine=digest(product),theta=digest(product['theta']))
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
    mode,tag,model,path,h=sys.argv[1:]
    assert mode in ('test','full')
    run(tag,model,Path(path),h,dry=mode=='test')
