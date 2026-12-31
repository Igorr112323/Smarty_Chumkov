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
from copy import deepcopy
P=D/'port47'
N=W/'xgp'
bytehash=parent.bytehash
RECIPES={'XGP-196':[0,0,1,0,1,1,2,0]}
PINS={**parent.PINS,**qfold41.PINS,**read(P/'bindings.json')}
PINS['qualification/port47/bindings.json']='4f5140e7b5820800e1a61299f3390c63e5e54869d6f9511c4e6662746a44e694'
def check_pins():
    assert Path(__file__).resolve()==D/'qfold47.py'
    for n,h in PINS.items():assert sha(safe_file(W/n))==h,n
    parent.check_pins()
    assert qfold41.status()==PINS['qualification/qfold41.py']
    assert read(P/'registration.json')['plan']==sha(P/'plan.md')
    assert read(D/'port41/techgj03-complete.json')['after']==sha(D/'portable/techgj03/complete.json')
    dec=read(N/'lock.json')
    assert dec['chosen']['M']==196 and dec['definitions']['196']==RECIPES['XGP-196']
    for n,h in read(N/'start.json')['inputs'].items():assert sha(safe_file(W/n))==h,n
    coords=read(N/'local/coords.json')
    current=read(N/'results.json')
    assert current['local_coords']==sha(N/'local/coords.json')
    assert set(coords)=={'gkf.C','v7.C','gkf.T','v7.T'}
    for idx, (family,position) in enumerate(read(N/'full.json')['controls']):
        ref=read(W/family/'results.json')['metrics']
        for s,rows in coords.items():
            cur=current['metrics'][s][str(idx)]
            assert cur==ref[s][str(position)] and cur['coords']==digest(rows[str(idx)])
    assert idx==5 and family=='xgj' and int(position)==799
    for s,rows in coords.items():
        a,b=rows['5'],rows['196']
        assert len(a)==len(b)==551
        assert all(not new or new==old for old,new in zip(a,b,strict=True))
        assert sum(old!=new for old,new in zip(a,b,strict=True))=={'v7.C':2,'gkf.C':5,'v7.T':0,'gkf.T':1}[s]
    src=(N/'xgp64.py').read_text('utf8')
    for line in ['BASE=(1,2,1,1,2,0)','assert BASE==j.menu64()[799]',
       'controls=basic+(j.decide_one(old,BASE),)','old=controls[5-base]',
       'if not extra or len(old)>1:return old','if mode!=0 and eta<-PRICE[v]:return ()',
       'elif mode==2 or eta<=PRICE[v]:return ()','return alternative[k] if loc else candidate']:
        assert src.count(line)==1,line
def admitted():
    additional={}
    def capture(p):
        assert W in safe_file(p).parents
        additional[p.relative_to(W).as_posix()]=sha(p)
        return read(p)
    proof=capture(N/'complete.json')
    assert proof['results']==sha(N/'results.json') and proof['models']==sha(N/'full.json') and proof['start']==sha(N/'start.json')
    assert proof['cross_version'] and not proof['held_access'] and not proof['val_access']
    for v in ('3.10.11','3.12.14'):
        a=capture(N/('standalone-'+v+'.json'))
        assert a==proof['standard_library'][v] and a['equal']==a['tested']==41876 and a['direct']==2204
    for directory,batch in [('edits','tenth42'),('edits41','right42')]:
        entry=W/directory/(batch+'-start.json')
        v=capture(entry)
        out=capture(W/directory/(batch+'-complete.json'))
        assert out['start']==sha(entry) and out['admissible'] and out['rows']==551 and out['changed']==out['signals']==0
        assert out.get('changed_legacy',0)==0 and out['decisions']==41876
        assert out['code']==sha(W/directory/'adjust.py')
        assert v['files']['xgp/complete.json']==sha(N/'complete.json')
        for n,h in v['files'].items():
            assert sha(safe_file(W/n))==h
            additional[n]=h
    return additional
def residue(source):
    r=deepcopy(source)
    for key in ('theta','conditional','hist','whole','tables','recipe'):r.pop(key)
    for key in ('E','H','R'):r['heads'].pop(key)
    r['forest'].pop('W')
    r['xz'][1]=None
    r['locator'][1][0]=None;r['locator'][1][1][1]=None
    r['letters'][2]=[None,None,[None,None,r['letters'][2][2][2]]]
    h=r['bidirectional'][0][1]
    assert list(map(len,h))==[46,46,3] and all(len(x)==46 for x in h[2])
    h[0]=h[1]=h[2][0]=None
    return r
def restore(out,r):
    assert r['xz'][1] is r['locator'][1][0] is r['locator'][1][1][1] is None
    r['xz'][1]=out['xz'][1];r['locator'][1][0]=out['locator'][1][0];r['locator'][1][1][1]=out['locator'][1][1][1]
    q=r['letters'][2]
    assert q[:2]==[None,None] and q[2][:2]==[None,None]
    r['letters'][2]=[*out['letters'][:2],out['letters'][2]+[q[2][2]]]
    for k in ('heads','forest'):
        assert not set(r[k])&set(out[k])
        r[k].update(out[k])
    for k in ('theta','conditional','hist','whole','tables','recipe'):
        assert k not in r
        r[k]=out[k]
    mu,inv,b=out['gate196']
    h=r['bidirectional'][0][1]
    assert h[0] is h[1] is h[2][0] is None
    h[0],h[1],h[2][0]=mu,inv,b
    return r
def projected(source,name,tag):
    assert name=='XGP-196' and source['recipe']==RECIPES[name]
    key=tag or 'full'
    raw=dict(source);raw.pop('recipe')
    record=read(N/'training.json')['folds'][key] if tag else read(N/'full.json')['complete_train']
    jrec=read(W/'xgj/training.json')['folds'][key] if tag else read(W/'xgj/full.json')['complete_train']
    assert record['twice'] and record['n']==jrec['n'] and record['fit_rows']==jrec['fit_rows']
    assert set(record['details'])==set(jrec['details'])|{'sha_xgj','directions','token_inputs'}
    assert jbytes(jrec['details'])==jbytes({k:record['details'][k] for k in jrec['details']})
    assert record['sha256']==bytehash(raw)==sha(N/'models'/(key+'.json'))
    extra=raw.pop('bidirectional')
    assert bytehash(raw)==record['details']['sha_xgj']==jrec['sha256']==sha(W/'xgj/models'/(key+'.json'))
    base,omitted=parent.projected(dict(raw,recipe=parent.RECIPES['XGJ-799']),'XGJ-799',tag)
    assert jbytes(base)==jbytes(read(W/'transport799/active'/(key+'.json')))
    mu,scale,coef=extra[0][1]
    assert all(type(x) in (float,int) and math.isfinite(x) for t in [mu,scale,coef[0]] for x in t)
    assert record['details']['directions'][0][1]['penalty']==120.
    out=dict(base,recipe=RECIPES[name],gate196=[mu,scale,coef[0]])
    if tag is None:
        assert bytehash(out)=='d3f39b345b827c6764d03c4bc85fb918be05a05735506c1da885fe0ab9297b7f'
        assert digest(out)=='97bcf2e4b54cf3cb75cf0ea5d61ae34cb0acdcb12a0d52a6ca1fa7de64c1d0d5'
    dest=P/'active'/(key+'.json')
    active=write_json(dest,out)
    assert active==bytehash(out)
    body=jbytes(residue(source))+b'\n'
    zp=P/'inactive'/(key+'.json.z')
    packed=save_bytes(zp,zlib.compress(body,9))
    recovered=restore(read(dest),strict(zlib.decompress(zp.read_bytes())))
    assert jbytes(recovered)==jbytes(source)
    recovered.pop('recipe')
    assert bytehash(recovered)==record['sha256']
    omitted.update(inactive=packed,raw=H(body),heads_left_right=digest(extra))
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
    print('XGP-196 active with LF',sha(P/'active/full.json'),'without LF',digest(read(P/'active/full.json')))
    record=dict(script=sha(Path(__file__)),pins=PINS,registration=sha(D/'port47/registration.json'),rows=rows,protocol_version='1.0.0')
    print('Projected',len(rows),write_json(D/'port47/projections.json',record))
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
    new=admitted()
    dest=D/'portable'/tag
    folder=dest/'package'
    raw,info=unpack64(path,h,folder)
    assert info['name'] in (model_name,'TECH-'+model_name) and info['entries']==86
    assert info['bytes']<=600000 and info['recipe']==RECIPES[model_name]
    fam,j,source=get(model_name,raw)
    prefix=model_name.split('-')[0]
    assert prefix=='XGP'
    signed=read(fam/'results.json');trainlog=read(fam/'training.json')
    assert signed['lock']==sha(fam/'lock.json')
    assert signed['local_coords']==sha(fam/'local/coords.json')
    assert read(fam/'lock.json')['training']==sha(fam/'training.json')
    assert j in [str(n) for n in read(fam/'lock.json')['chosen'].values()]
    prior=read(fam/'local/coords.json')
    pins={p.relative_to(BASE).as_posix():sha(p) for p in [path,source,D/'qpaths64.py',SCRIPT,Path(__file__),
         fam/'complete.json',fam/'results.json',fam/'training.json',fam/'local/coords.json',fam/'lock.json',
         W/'registration.json',W/'data64.py',W/'flow64.py',V/'code/ground63.py',V/'code/lean63.py',V/'code/recount63.py']}
    pins.update({p.relative_to(BASE).as_posix():sha(p) for p in [D/'port47/projections.json',D/'port47/registration.json']+[W/n for n in set(PINS)|set(new)]+list((P/'active').glob('*.json'))+list((P/'inactive').glob('*.json.z'))})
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
    prev=D/'portable/techgj03'
    precedent=read(prev/'complete.json')
    assert precedent['source_model']=='XGJ-799' and precedent['model']['name']=='TECH-XGJ-799'
    assert precedent['model']['calibration']==info['calibration']
    assert all(precedent['configs'][n]['theta']==cfg['theta'] for n,cfg in configs.items())
    for exe in (os.environ['PY10'],sys.executable):
        call=[exe,'-I','-B','-S','-X','utf8',str(SCRIPT)]
        r=subprocess.run(call,cwd=folder,env=env_clean(),input=message,capture_output=True,timeout=1800)
        if r.returncode:
            issue=r.stderr.decode('utf8','replace').splitlines()
            raise ValueError(('isolated',r.returncode,[l[:180] for l in issue if 'qchild64.py' in l],issue[-1].split(':')[0] if issue else ''))
        rec=strict(r.stdout)
        assert rec['no_full_fit'] and rec['version']=='0.4.1'
        ver=rec['python'];assert ver in ['3.10.11','3.12.14']
        assert sha(prev/(ver+'.json'))==precedent['reports'][ver]
        verified=read(prev/(ver+'.json'))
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
            if not dry:
                v=verified[s]
                for field in ('vector_hash','tokens','pairs'):
                    assert v[field]==stats[field],(s,field)
                if s=='v7.T':
                    renamed=deepcopy(actual)
                    for result in renamed:
                        assert result['meta']['method']==info['name']
                        result['meta']['method']=precedent['model']['name']
                    assert digest(renamed)==v['output'],(s,'unchanged public result')
                    stats['matches_techgj03']=v['output']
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
