"""Isolated replay of frozen train predictions. No labels, evaluator or ML libraries."""
import sys,hashlib,json,math,re
from pathlib import Path
D=Path(__file__).resolve().parent
assert D==Path('F:/Smarty_Chumkov_work/work/w64/xgl')
assert sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode and __debug__
assert sys.argv[1:] in ([],['--fresh'])
fresh=sys.argv[1:]==['--fresh']
version=sys.version.split()[0]
assert version in ('3.12.14','3.10.11')
def raw(x):return json.dumps(x,sort_keys=True,ensure_ascii=False,separators=(',',':'),allow_nan=False).encode()
def digest(x):return hashlib.sha256(raw(x)).hexdigest()
def read(p):return json.loads((D/p).read_bytes())
def sha(p):return hashlib.sha256((D/p).read_bytes()).hexdigest()
def record(p,x):
    p=D/p;data=raw(x)+b'\n'
    assert p.resolve()==p and p.parent==D/'local'
    if not p.exists():
        with p.open('xb') as dst:assert dst.write(data)==len(data)
    assert p.read_bytes()==data
def verify():
    assert sha('registration.json')=='b177a4d982aafa4e07bc3084fdb7de0407f2f308ec0e996d065cf334e7a87648'
    started=read('start.json')
    assert started['registration']==sha('registration.json')
    for f,h in started['inputs'].items():
        path=D.parent/f
        assert path==path.resolve() and path.is_relative_to(D.parent) and sha(path)==h
    sys.path.insert(0,str(D/'core'))
    from spanver import xgl64 as r
    assert Path(r.__file__).resolve()==D/'core/spanver/xgl64.py'
    menu=read('menu.json')['menu']
    assert sha('menu.json')==started['menu'] and raw(r.menu64())==raw(menu)
    lock=read('lock.json');full=read('full.json');results=read('results.json')
    assert full['lock']==results['lock']==sha('lock.json')
    assert full['results']==sha('results.json') and results['local_coords']==sha('local/coords.json')
    assert sha('training.json')==lock['training'] and sha('start.json')==lock['start']
    active=read('active/folds.json')
    assert full['active']==sha('active/folds.json') and full['export_manifest']==sha('exports.json')
    assert active['lock']==sha('lock.json') and active['variant']==lock['chosen']['M']
    label=str(lock['chosen']['M'])
    trained=read('training.json')['folds']
    truth=read('local/coords.json')
    extra=read('paired-nested.json')
    assert full['paired']==sha('paired-nested.json') and extra['coords']==sha('local/paired-nested.json')
    assert extra['benefit']==sha('benefit.json')==full['benefit']
    matches=read('local/paired-nested.json')
    policy=read('benefit.json')['policies']
    assert policy['without']==extra['policy']
    data=json.load(sys.stdin)
    assert set(data)=={'splits','data'} and len(data['data'])==551
    rows=data['data'];splits=data['splits']
    assert splits==read('local/fold-indices.json')['splits']
    prepared={}
    def storage(i):
        if i not in prepared:prepared[i]=r.prep64(*rows[i])
        return prepared[i]
    def direct_batch(m,mm,i):
        (blocks,op,records),code=storage(i)
        assert len(blocks)==len(records)==1
        pair,e=blocks[0]
        # Use the active base from the exported model, never a teacher.
        sample,channels=r.z.sample_channels(rows[i][1],pair,e,m)
        invoke=r._compact(sample,pair,records[0],op,code,m)
        vals={n:r.xm.sem_apply(invoke(v),op) for n,v in mm.items()}
        return vals,tuple(channels)
    coordinates={};paired={};batch=[]
    # Checkpoint only numerical digests and counts to make preemption recoverable.
    def chunk(scope,start,func):
        key='local/probe-'+version+'-'+scope+'-'+str(start)+'.json'
        end=min(551,start+100)
        binds=dict(version=version,scope=scope,lo=start,hi=end,full=sha('full.json'),
                   file=sha(Path(__file__)),runtime=sha('core/spanver/xgl64.py'))
        if not (D/key).exists() or fresh:
            out=[];channels=[];tokens=0
            for i in range(start,end):
                values,signals=func(i)
                out.append(digest(values));channels.append(digest(signals));tokens+=len(signals)
            summary=dict(n=end-start,output=digest(out),channels=digest(channels),tokens=tokens)
            record(key,dict(binding=binds,summary=summary,hash=digest(summary)))
        state=read(key)
        assert state['binding']==binds and state['hash']==digest(state['summary'])
        assert state['summary']['n']==end-start
        print('XGL',version,scope,end,'isolated',file=sys.stderr,flush=True)
        return state['summary']
    nfixed=len(lock['frozen']);ntest=nfixed+2
    for scope,candidates in truth.items():
        scheme,part=scope.split('.')
        assert set(candidates)==set(map(str,lock['frozen']))|{'nested_M','nested_S'}
        for n,row in candidates.items():
            assert len(row)==551 and digest(row)==results['metrics'][scope][n]['coords']
            coordinates[scope+'|'+n]=digest(row)
        for n,row in matches[scope].items():
            assert len(row)==551 and digest(row)==extra['metrics'][scope][n]['coords']
            paired[scope+'|'+n]=digest(row)
        models=[]
        for k in range(5):
            tag=scheme+str(k);src='models/'+tag+'.json';dest='active/'+tag+'.json'
            assert sha(src)==trained[tag]['sha256'] and sha(dest)==active['files'][tag]['sha256']
            weights=read(src);small=read(dest);group={}
            for name in candidates:
                index=lock['nested'][name[-1]][scheme][k] if name.startswith('nested') else int(name)
                group[name]=r.active_model(weights,menu[index])
            for variant in ('M','S'):
                q=policy['without'][variant][scheme][k]
                assert q==r.position(r.without(group['nested_'+variant]['recipe']))
                group['without_'+variant]=r.active_model(weights,menu[q])
            assert raw(group[label])==raw(small)
            assert all(not {'novel','teacher','encoder','lexicon','law'}&m.keys() for m in group.values())
            assert len(group)==ntest+2
            models.append((weights,small,group))
        def verify_record(i):
            doc,answer=rows[i]
            k=(splits[scheme][i]-int(part=='C'))%5
            weights,small,group=models[k]
            prof,op=r.generate64(answer,storage(i),weights)
            compact,channels=direct_batch(small,group,i)
            for n,m in group.items():
                result=r.decide64(prof,op,m['recipe'])
                goal=matches[scope]['nested_'+n[-1]][i] if n.startswith('without') else candidates[n][i]
                assert result==compact[n]==tuple(map(tuple,goal)),(scope,k,n,'compact')
                assert all(type(l)==type(h)==int and 0<=l<=h<len(answer) for l,h in result)
            assert r.infer64(doc,answer,small)==compact[label]
            out,features=r.infer_features64(doc,answer,small)
            assert features==channels and out==compact[label] and len(features)==len(re.findall(r'\S+',answer))
            block=storage(i)[0][0][0][0][0]
            ref=tuple(r.xx.ground.channels(block['lm'],weights['theta']))
            assert features==ref and all(len(c)==5 and all(math.isfinite(v) for v in c) for c in features)
            return compact,features
        batch.extend(chunk(scope,start,verify_record) for start in range(0,551,100))
    assert sum(q['n'] for q in batch)==2204 and sum(q['tokens'] for q in batch)==83344
    # Compare all exports against their own full-training numerical path without scoring.
    allmodel=read('models/full.json');short=read('active/full.json')
    assert sha('models/full.json')==full['complete_train']['sha256']
    assert sha('active/full.json')==active['files']['full']['sha256']
    exports={}
    for name,h in full['models'].items():
        path='models/'+name+'.json';q=int(name.split('-')[1])
        assert sha(path)==h
        model=exports[str(q)]=read(path)
        assert raw(model)==raw(r.active_model(allmodel,menu[q]))
    assert len(exports)==nfixed and exports[label]==short
    def exported(i):
        doc,answer=rows[i]
        prof,op=r.generate64(answer,storage(i),allmodel)
        compact,features=direct_batch(short,exports,i)
        for key,m in exports.items():
            assert compact[key]==r.decide64(prof,op,m['recipe'])
        assert r.infer64(doc,answer,short)==compact[label]
        return compact,features
    final=[chunk('full',start,exported) for start in range(0,551,100)]
    assert sum(q['n'] for q in final)==551 and sum(q['tokens'] for q in final)==20836
    assert not {'torch','transformers','sklearn','numpy','scipy','xglcore','extractxgl'}&sys.modules.keys()
    receipt=dict(python=version,isolated=True,full=sha('full.json'),runtime=sha('core/spanver/xgl64.py'),
        equal=ntest*2204,tested=ntest*2204,direct=2204,features=2204,tokens=83344,paired=4408,
        full_active_models=nfixed*551,full_direct=551,coordinates=digest(coordinates),details=coordinates,
        nohint=digest(paired),compact=digest([q['output'] for q in batch]),
        numerical_channels=digest([q['channels'] for q in batch]),full_parity=digest(final))
    print(json.dumps(receipt,allow_nan=False))
if __name__=='__main__':verify()
