"""Single-pass offline verification for permitted public roles only, apart from the training system."""
import sys,os,hashlib,re,json,zlib,subprocess,contextlib,io,datetime,collections
from pathlib import Path
from fractions import Fraction as Exact
D=Path(__file__).resolve().parent
U=D.parent/'w65'
A=D.parent/'w66'
assert D==Path('F:/Smarty_Chumkov_work/work/w67') and Path(os.environ['WORK66'])==A
F=U.parents[1]
W=F/'work/w64'
V=F/'work/w63'
P=F/'work/repo'
sys.path.insert(0,str(U))
OPEN=Path(os.environ['OLD_DEV'])/'out/data'
M7_SOURCE=Path(os.environ['COPYFROM63'])/'work/repo/tests/fixtures/semantic_acceptance.json'
HERE=Path(__file__).resolve()
PIN='c2a257cae16aa6e7c8d8e2af64e25217a3da515b9326b515109cf20da2a7356e'
FIXTURE='d1609096e8d5cc03b9073f114dd6ba0e50ba35d7a14a91de17011f0c2be6f32e'
PREDICATE='03dee2fe2a8cdb77d4586b7a01a454def4f0cab378561b3306a9ddda43cb574a'
ABI={'3.10.11':'3cce33d75d6fdae4e004d0bdf149320b3147482a9caf370079dcb9c191a1b260','3.12.14':'c42d93504af87179011bdf7cbd81a1fd1e834ce8df36e49e34f12148e32c368d'}
assert __debug__ and sys.dont_write_bytecode and sys.version.split()[0]=='3.12.14'
assert F==Path('F:/Smarty_Chumkov_work') and U==Path(os.environ['WORK65']) and P==Path(os.environ['ROOT_PROJECT'])
assert W==Path(os.environ['WORK64']) and V==Path(os.environ['WORK63']) and OPEN==F/'resources/open/out/data'
assert all(Path(os.environ[s]).drive.upper()=='F:' for s in ('TEMP','TMP'))
assert 'SEMANTIC_RESULTS_DIR' not in os.environ
SCOPES=('val','M7','M8')
class Guard:
    def __init__(self):self.phase=None;self.root=None;self.registry=False;self.official=False;self.count=collections.Counter()
    def allow(self,p):
        s=p.as_posix().lower()
        if any(x in s for x in ('/qualification/open/', '/quality/public/', '/splits.json','/held','/test301','/extra/','protected_fingerprints','old_open_150','/validation/','/open150/','/m7/','/spanver-0.2.3.zip')):
            return False
        if p.suffix.lower() in ('.jsonl','.parquet'):
            return self.official and self.phase=='registry' and self.registry and p in (OPEN/'train.jsonl',OPEN/'val.jsonl')
        if p.name.lower() in ('semantic_acceptance.json','test_semantic_acceptance.py'):
            if not self.official or self.phase!='M7':return False
            return p in (M7_SOURCE,P/'tests/test_semantic_acceptance.py')
        return True
    def audit(self,event,args):
        if event in ('socket.connect','socket.bind','socket.getaddrinfo','os.system','os.remove','os.rename','os.rmdir'):
            raise RuntimeError('offline, append-only evidence')
        if event=='open' and isinstance(args[0],(str,bytes)):
            p=Path(os.fsdecode(args[0])).absolute()
            if not self.allow(p):raise RuntimeError('no role access')
            if args[2]&(os.O_TRUNC|os.O_CREAT|os.O_WRONLY|os.O_RDWR|os.O_APPEND):
                if p==Path('nul') or p==Path('nul:'):return
                if self.root is None or self.root not in p.parents or p.drive!='F:':raise RuntimeError('only evidence')
            if p.suffix.lower()=='.jsonl':self.count[p.name]+=1
            if p==M7_SOURCE:
                self.count['fixture']+=1
                assert self.count['fixture']<=2
g=Guard()
sys.addaudithook(g.audit)
from flow64 import sha,read,digest,jbytes,now,common_gate
from common62 import evaluate,val_components
from common63 import total25
from tools import rule53
from spanver.module import lexical_session
from uncertainty import interval65
from mixcheck import mix65
import recount63 as independent
import pathrun63 as pathrun
import continuity63 as continuity
WORKER=U/'shipchild65.py'
VERSIONS=('3.10.11','3.12.14')
WORKER_SHA='ea5d61cabcbdbde2fff80ba8c3805084a5595528a4a9b6f4cc57e1f22eb12cfe'
METHOD='rule53-ordered-452'
BASELINE='rule53'
def require_hash(p,h):
    assert re.fullmatch('[a-f0-9]{64}',h) and p.is_file() and p.resolve()==p and not p.is_symlink() and sha(p)==h
def checked(p,h):
    require_hash(p,h)
    return read(p)
def seal(p,body):
    assert p.resolve()==p and g.root in p.parents and g.root.parent==D
    with p.open('xb') as f:
        f.write(jbytes(dict(utc=now(),**body))+b'\n')
        f.flush();os.fsync(f.fileno())
    return sha(p)
def pinned(entry):
    reg=checked(D/'inputs.json',PIN)
    assert not any(reg[k]for k in ('direct_grant','allow_held','network','ci'))
    assert reg['version']=='open67.1'
    desc=checked(D/'technical-b.json',entry)
    assert desc['registration']==PIN and not desc['authorization']
    assert desc['decision']=='2e74444c331ea211a5aaacaa285f70ce56847146a716385dd83da0b3890a10b4' and desc['approval']=='2300fe816960d4a0ac312ac33ed827cc95948e5f47b7da7994025cb1120c84a2'
    require_hash(HERE,desc['controller'])
    assert HERE==D/desc['name'] and HERE.name in ('once67.py','once67b.py')
    for n,h in reg['material'].items():
        p=F/n
        assert F in p.parents
        require_hash(p,h)
    assert Path(pathrun.__file__).resolve()==V/'code/pathrun63.py'and pathrun.WORKER==V/'code/pathchild63.py'
    for mod,p in [(interval65,U/'uncertainty/interval65.py'),(mix65,U/'mixcheck/mix65.py'),(rule53,P/'tools/rule53.py'),
                (independent,V/'code/recount63.py'),(continuity,V/'code/continuity63.py')]:
        assert Path(mod.__file__).resolve()==p
    for v,p in zip(VERSIONS,[Path(os.environ['PY10']),Path(sys.executable)],strict=True):require_hash(p,ABI[v])
    current=HERE.read_text(encoding='utf8')
    old=(U/'openonce65c.py').read_text(encoding='utf8')
    for a,b in [('def candidate(','def compare('),('def analyze(','def registry('),('def registry(','def semantic_test('),('def calibration(','def error_detail(')]:
        expected=old[old.index('\n'+a):old.index('\n'+b)].strip()
        actual=current[current.index('\n'+a):current.index('\n'+b)].strip()
        assert actual==expected and actual.startswith(a)
    assert sha(WORKER)==WORKER_SHA and sha(SEM_WORKER)==SEM_WORKER_SHA
    return desc
def bind(entry,key,demo):
    desc=checked(D/'technical-b.json',entry)
    baseline=U/'package/integrated/i9a/copy-1'
    source=read(baseline/'receipt.json')
    assert source['recipe']['fold']=='full' and source['recipe']['method']=='rule53-vessel-2'
    assert source['recipe']['model']=='7427c6aac0806cb620114cbe2f7f23b3c9789a91f73edb21dc06400bc32ff0e1'
    fast=sha(baseline/'base/fast.json')
    assert fast==source['recipe']['fast']
    idx=baseline/'base/OOF-SHA256.txt'
    items=idx.read_text(encoding='utf-8').splitlines()
    assert len(items)==85
    for item in items:
        sig,path=item.split('  ')
        target=idx.parent/path
        assert idx.parent in target.parents and path not in ('spanver/splits.json',)and target.suffix in ('.py','.json','.zlib','.txt')
        require_hash(target,sig)
    frozen=checked(F/'outputs/wave66/FREEZE.json',key)
    assert key==desc['decision'] and frozen['method']==METHOD and not frozen['authorization']
    assert not any(frozen[k]for k in ('val','M7','M8','held','CI','ready'))
    path=A/'qa/bind452.py'
    locked=desc['approval']
    require_hash(A/'qa/a2/input.json',locked)
    proc=subprocess.run([sys.executable,'-I','-S','-B','-X','utf8',str(path),'a2',locked],cwd=path.parent,
        stdin=subprocess.DEVNULL,capture_output=True,timeout=80,creationflags=subprocess.CREATE_NO_WINDOW)
    assert not proc.returncode
    approval,loc,rec,members,exe,native=json.loads(proc.stdout)
    box=Path(loc)
    assert box==A/'shipment/full/p2/1'and box.resolve()==box
    assert rec==checked(box/'receipt.json',approval['receipt'])
    assert approval['method']==rec['method']==METHOD
    assert rec['zip']==frozen['zip']==approval['zip']==sha(box/'spanver-0.2.3+rule53.zip')
    assert rec['config']==frozen['rule']==members['spanver/rule53.py']
    assert rec['model']==frozen['model']==members['spanver/learn66.json']
    assert rec['base']==source['zip'] and rec['recipe']['full']and rec['option']==frozen['option']
    assert frozen['exe']==native['exe']==sha(Path(exe))
    assert rec['manifest']==sha(box/'expanded/SHA256SUMS.txt')
    assert len(members)==126 and members==checked(box/'members.json',rec['members'])
    for name,h in members.items():
        p=box/'expanded'/name
        assert box/'expanded'in p.parents
        require_hash(p,h)
    import csv
    home=F/'outputs/wave66/ordered/e1'
    counts=list(csv.DictReader((home/'counts.csv').read_text(encoding='utf-8-sig').splitlines()))
    votes=frozen['training_cutoffs']
    assert len(votes)==4
    for scheme in ('v7','gkf'):
        for method in ('fixed-all','nested-all'):
            vote=votes[scheme+'.'+method]
            subset={r['unit']:r for r in counts if r['scheme']==scheme and r['fold']=='sum'and r['part']=='T'and r['method']==method}
            assert len(subset)==6
            pos,fp,neg=(int(subset['iou'][x])for x in ('TP','FP','FN'))
            false,true=(int(subset['tokens'][x])for x in ('FP','TN'))
            assert vote['n']==551 and pos+neg==213 and false+true==13338 and vote['meets']
            assert Exact(vote['iou'])==Exact(2*pos,2*pos+fp+neg)>Exact(93,250)
            assert Exact(vote['token_fpr'])==Exact(false,false+true)<=Exact(2,5)
    record=dict(baseline=str(baseline),base=dict(fast=fast,manifest=sha(idx)),zip=rec['zip'],method=METHOD,
        decision=key,full=rec['recipe']['weights'],utc=frozen['utc'],entry=entry,registered=desc['approval'])
    child=dict(manifest=rec['manifest'],recipe=dict(method=METHOD,fast=fast))
    return record,box,child
def decision(body,rec,entry,key):
    assert body['entry']==entry and body['binding']==key and body['decision']==rec['decision']
    assert body['source']=='direct-user-reply' and body['authorized'] is True and body['one_pass'] is True and body['answer'].strip()
    assert body['held'] is False and body['ci'] is False and body['training'] is False and body['network'] is False
    q=body['roles']
    assert q==list(SCOPES) and body['method']==METHOD and body['zip']==rec['zip']
    assert body['purpose']=='one aggregate confirmation' and body['post_training'] is True
    assert datetime.datetime.fromisoformat(body['utc'])>datetime.datetime.fromisoformat(rec['utc'])
    return q
def candidate(box,ver,items,receipt):
    assert sha(WORKER)==WORKER_SHA
    exe=Path(os.environ['PY10']) if ver==VERSIONS[0] else Path(sys.executable)
    fast=receipt['recipe']['fast']
    cmd=[str(exe),'-I','-B','-S','-X','utf8',str(WORKER),receipt['manifest'],fast,receipt['recipe']['method']]
    proc=subprocess.run(cmd,cwd=box/'expanded',input=zlib.compress(jbytes(items),2),capture_output=True,timeout=1800)
    if proc.returncode:
        tt=proc.stderr.decode('utf8','replace').splitlines()
        print([s[:180]for s in tt if ('shipchild65.py' in s or s.strip().startswith('assert ') or s.startswith('AssertionError') or 'Error:' in s)][-6:])
        raise RuntimeError('execution of complete candidate')
    result=json.loads(zlib.decompress(proc.stdout))
    assert result['version']==ver and result['executable']==sha(exe) and result['fast']==fast
    assert result['calls']==len(result['outputs'])==len(items) and result['manifest']==receipt['manifest']
    return result
def score(g,p):
    assert len(g)==len(p)>0
    actual=evaluate(g,p)
    v=list(total25(actual))
    audit=independent.matrix(g,p)
    assert v==list(independent.total(audit))
    independent.verify_levels(actual,v)
    good,n=independent.type_correct(g,p)
    assert n==v[8] and good==actual['type_correct']
    return dict(total=v,coords=digest([independent.tos(a) for a in p]),pairs=len(g),observations=digest(audit),
         type_correct=good,type_denominator=n,accept=common_gate(v),predicted=sum(len(x) for x in p))
def imported():
    from calibration import m8_64
    assert Path(m8_64.__file__).resolve()==W/'calibration/m8_64.py'
    return m8_64
SEM_WORKER=U/'shipsemantic65.py'
SEM_WORKER_SHA='8a90d13f7e81953725ed392b562112bf5ca894153b18986f8ddc939bea043f53'
def semantic_candidate(box,ver,items,receipt):
    assert sha(SEM_WORKER)==SEM_WORKER_SHA
    exe=Path(os.environ['PY10']) if ver==VERSIONS[0] else Path(sys.executable)
    fast=receipt['recipe']['fast']
    cmd=[str(exe),'-I','-B','-S','-X','utf8',str(SEM_WORKER),receipt['manifest'],fast,receipt['recipe']['method']]
    proc=subprocess.run(cmd,cwd=box/'expanded',input=zlib.compress(jbytes(items),2),capture_output=True,timeout=1800)
    if proc.returncode:
        tt=proc.stderr.decode('utf8','replace').splitlines()
        print([s[:180]for s in tt if ('shipchild65.py' in s or s.strip().startswith('assert ') or s.startswith('AssertionError') or 'Error:' in s)][-6:])
        raise RuntimeError('execution of complete candidate')
    result=json.loads(zlib.decompress(proc.stdout))
    assert result['version']==ver and result['executable']==sha(exe) and result['fast']==fast
    assert result['calls']==len(result['outputs'])==len(items) and result['manifest']==receipt['manifest']
    for r in result['outputs']:
        observed=r['meta']['elapsed_ms']
        assert type(observed)in (int,float) and 0<=observed<float('inf')
    return result
def inputs(rows):
    return [(r['model_output'],r['document_text'])for r in rows]
def predict(rec,box,r,items):
    result=(semantic_candidate if g.phase=='M7' else candidate)(box,'3.10.11',items,r)
    assert result['calls']==len(items) and result['version']=='3.10.11'
    assert result['scalar_features']==sum(5*len(a.split())for a,_ in items)
    return result['outputs'],dict(scalars=result['scalar_features'],method=rec['method'],pairs=len(items),
          python=result['version'],manifest=result['manifest'],sha=rec['zip'])
def compare(rec,box,r,items):
    history=pathrun.run(Path(rec['baseline'])/'base',rec['base'],'3.10.11',items)
    assert history['version']=='3.10.11' and history['count']==len(items)
    spans=[]
    for record,(a,d)in zip(history['outputs'],items,strict=True):
        with lexical_session():spans.append(rule53.transform(record['spans'],a,d))
    return spans,dict(pairs=len(items),python=history['version'],method='ref61-rule53',manifest=history['manifest'],
          transform=sha(P/'tools/rule53.py'),fast=rec['base']['fast'])
def analyze(rows,spans,official):
    result=score(rows,spans)
    mat=[list(map(int,row))for row in independent.matrix(rows,spans)]
    v=result['total']
    assert v==list(map(sum,zip(*mat,strict=True))) and result['observations']==digest(mat)
    assert all(len(a)==25 and sum(a[16:20])==1 for a in mat)
    assert sum(v[16:20])==len(rows) and v[0]+v[2]==v[4]+v[6]==v[8]+v[10]
    assert v[4]+v[5]==v[8]+v[9]==result['predicted']
    if official:
        assert len(rows)==150 and v[0]+v[2]==49
        assert v[12]+v[14]==1519 and v[13]+v[15]==3445
        assert v[16]+v[18]==46 and v[17]+v[19]==104 and v[20]+v[22]==85 and v[21]+v[23]==1289
    return result,mat
def classify(rows,group,package,official):
    rec,box,r=package
    outcomes={};data={};issues={}
    for name in (rec['method'],BASELINE):
        mark=seal(g.root/('call-'+name+'.json'),dict(calls=len(rows),name=name,phase=g.phase,official=official))
        try:
            if name==BASELINE:spans,account=compare(rec,box,r,inputs(rows))
            else:
                outputs,account=predict(rec,box,r,inputs(rows))
                spans=[o['spans']for o in outputs]
                if not official:
                    full=semantic_candidate(box,'3.10.11',inputs(rows),r)['outputs']
                    for original,extra in zip(outputs,full,strict=True):
                        assert 'elapsed_ms' in extra['meta']
                        extra['meta'].pop('elapsed_ms')
                        assert jbytes(original)==jbytes(extra)
                    for i,((a,d),output) in enumerate(zip(inputs(rows),outputs,strict=True)):
                        sample=mix65.observe('fiction',0,Exact(i%2),a,d)
                        assert mix65.check_public(sample,output)['estimate']==sample['raw']
            x,mat=analyze(rows,spans,official)
            proof=seal(g.root/('aggregate-'+name+'.json'),dict(start=mark,summary=x,account=account,official=official))
            data[name]=mat;outcomes[name]=dict(aggregate=proof,summary=x)
        except Exception as exc:
            if not official:raise
            issues[name]=error_detail(exc)
    result=dict(methods=outcomes,issues=issues,pairs=len(rows),groups=len(group),official=official)
    if not issues:
        interval=interval65.compute(data,[list(map(int,v))for v in group],base=BASELINE)
        assert interval['group_count']==len(group) and all(interval['checks'].values())
        assert interval['totals']=={name:res['summary']['total']for name,res in outcomes.items()}
        result['intervals']=seal(g.root/'intervals.json',dict(methods=interval,part=g.phase,official=official))
    return result
def registry():
    assert g.official and g.phase=='registry' and g.registry
    core,val,train,splits,groups,rc=continuity.source()
    assert rc['schemes']==read(W/'registration.json')['schemes'] and all(v['split']=='val'for v in val)
    clusters=val_components(val)
    assert g.count['val.jsonl']>0 and g.count['train.jsonl']>0
    meta=dict(core=len(core),train=len(train),val=len(val),groups=len(groups),val_components=len(clusters),
        receipt=digest(rc['receipt']),registry=rc['receipt']['training_data_sha256'],no_intersection=True)
    return meta,(val,train,clusters)
def semantic_test(package):
    assert g.official and g.phase=='M7' and not g.count['fixture']
    import semantic63 as sem
    from functional62 import m7_counters
    assert Path(sem.__file__).resolve()==V/'code/semantic63.py'
    assert sem.TEST==PREDICATE==sha(P/'tests/test_semantic_acceptance.py')
    assert sem.PREDICATE==P/'tests/test_semantic_acceptance.py'
    assert sem.ORIGINAL_COUNTERS==sha(P/'tools/wave62/functional62.py')
    assert M7_SOURCE.resolve(strict=True)==M7_SOURCE and not M7_SOURCE.is_symlink()
    raw=M7_SOURCE.read_bytes()
    assert hashlib.sha256(raw).hexdigest()==FIXTURE==sem.FIXTURE and g.count['fixture']==1
    # Load the exact predicate once with its original relative fixture path. No copy of the inputs.
    import types
    filename=M7_SOURCE.parents[1]/'test_semantic_acceptance.py'
    script=sem.PREDICATE.read_bytes()
    assert hashlib.sha256(script).hexdigest()==PREDICATE
    mod=types.ModuleType('check_original_m7')
    mod.__file__=str(filename)
    exec(compile(script,str(filename),'exec'),mod.__dict__)
    assert g.count['fixture']==2
    rows=[dict(model_output=c['answer'],document_text=c['document'],spans=c['oracle_spans'],pair_id=str(i))
          for i,c in enumerate(mod.CASES)]
    assert len(rows)==32 and sum(not r['spans'] for r in rows)==8
    actual,account=predict(*package,inputs(rows))
    stats=m7_counters(mod,actual,rows)
    tally=stats['counts']
    assert tally['passed']+tally['failed']==tally['rows']==32 and tally['clean']==8
    assert tally['passed']<=min(tally['schema'],tally['semantic'])
    summary,_=analyze(rows,[z['spans']for z in actual],False)
    independent.verify_levels(stats['metrics'],summary['total'])
    assert stats['metrics']['type_correct']==summary['type_correct'] and g.count['fixture']==2
    return dict(official=True,account=account,summary=summary,counts=tally,positive_pass=tally['passed']-tally['clean_pass'],
          target=32,passed=tally['passed']==32,missing=32-tally['passed'],fixture=FIXTURE,predicate=PREDICATE)
def calibration(package,val,train):
    assert g.official and g.phase=='M8'
    core=imported()
    core.check_files()
    before=dict(g.count)
    obs,source=core.construct(dict(train=train,val=val),True)
    assert source['stream']==core.MIX=='3fdb53b44ac260efb102572989b1d9329a9c85f482dbc3c56100beeded4e0ae4'
    rows=[z for seq in obs.values() for z in seq]
    assert len(rows)==330 and len(obs['train'])==60 and len(obs['val'])==30
    response,account=predict(*package,[(z['answer'],z['document'])for z in rows])
    for row,output in zip(rows,response,strict=True):row.update(mix65.check_public(row,output))
    result=core.assess(obs,source,True)
    assert result['limit']=='3/20' and dict(g.count)==before
    return dict(official=True,account=account,result=result,stream=source['stream'],
        config=source['config_sha256'],separation=source['separation'],source_counts=source['rows'],groups=source['groups'],
        proof=digest(source['calibration_observations']),leaveouts=source['calibration_observations']['distinct_subsets'],
        common_sentences=source['common_normalized_sentences'])
def error_detail(exc):
    frames=[]
    trace=exc.__traceback__
    while trace:
        frames.append([Path(trace.tb_frame.f_code.co_filename).name,trace.tb_lineno])
        trace=trace.tb_next
    return dict(kind=type(exc).__name__,frames=frames[-6:])
def official_run(entry,binding,authority):
    code=pinned(entry)
    pack=bind(entry,binding,False)
    auth=checked(D/'owner.json',authority)
    roles=decision(auth,pack[0],entry,binding)
    assert not (D/'only').exists()
    g.root=D/'only'
    g.root.mkdir()
    start=seal(g.root/'begin.json',dict(roles=roles,entry=entry,decision=pack[0]['decision'],binding=binding,
        approval=authority,zip=pack[0]['zip'],mode='single',network=False,held=False))
    proofs={};errors={}
    print('Registered public phases',roles,start,flush=True)
    def stage(name,process):
        assert name in ('registry',*roles) and g.phase is None and name not in proofs
        marker=seal(g.root/(name+'-begin.json'),dict(begin=start,role=name,approval=authority,entry=entry))
        try:
            g.phase=name
            g.registry=name=='registry'
            with contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()):
                result=process()
                report=result[0] if name=='registry' else result
                if report.get('issues'):errors[name]=report['issues']
                receipt=seal(g.root/(name+'-report.json'),dict(marker=marker,role=name,report=report))
            proofs[name]=receipt
            print('Recorded',name,receipt,flush=True)
            return result
        except Exception as exc:
            errors[name]=error_detail(exc)
            proofs[name]=seal(g.root/(name+'-failed.json'),dict(marker=marker,role=name,issue=errors[name]))
            print('Unconfirmed',name,errors[name],flush=True)
        finally:
            g.phase=None;g.registry=False
    g.official=True
    source=stage('registry',registry) if ('val' in roles or 'M8' in roles) else None
    for role in roles:
        if role=='M7':stage(role,lambda:semantic_test(pack))
        elif source is None:errors[role]='registry unavailable'
        elif role=='val':stage(role,lambda:classify(source[1][0],source[1][2],pack,True))
        elif role=='M8':stage(role,lambda:calibration(pack,*source[1][:2]))
        else:raise RuntimeError('unknown role')
    g.official=False
    assert g.count['fixture']==2*int('M7' in roles) or 'M7' in errors
    assert code==pinned(entry) and pack==bind(entry,binding,False)
    assert checked(D/'owner.json',authority)==auth and sha(g.root/'begin.json')==start
    marker=seal(g.root/'complete.json',dict(entry=entry,roles=roles,approval=authority,decision=pack[0]['decision'],
          begin=start,proofs=proofs,issues=errors,completed=not errors,registry_calls=int('registry' in proofs),
          reads=dict(g.count),held=False,network=False,training=False,independent=False))
    print('Completed public stages',marker,'issues',errors,flush=True)
    if errors:sys.exit(3)
def rehearsal(entry,binding,tag):
    assert re.fullmatch('rehearse[0-9]+',tag)
    code=pinned(entry)
    pack=bind(entry,binding,True)
    g.root=D/tag
    g.root.mkdir()
    begin=seal(g.root/'begin.json',dict(entry=entry,demo=binding,official=False))
    failures=[]
    def refusal(fn,err,kind):
        try:fn()
        except err:failures.append(kind);return
        raise AssertionError('did not block '+kind)
    refusal(lambda:seal(g.root/'begin.json',{}),FileExistsError,'duplicate')
    refusal(lambda:decision(dict(entry=entry,binding=binding,decision='fiction',source='invalid'),pack[0],entry,binding),
         AssertionError,'authority')
    assert not g.allow(OPEN/'val.jsonl') and not g.allow(M7_SOURCE)
    assert not g.allow(OPEN/'train.jsonl')
    failures.append('before_registration')
    refusal(lambda:require_hash(HERE,'0'*64),AssertionError,'digest')
    assert not g.official and not g.registry and not g.count
    assert len(failures)==4
    rows=[]
    for j in range(6):
        d='В учебной мастерской установили '+str(45+j)+' светильников.'
        for error in (False,True):
            a=d.replace(str(45+j),str(90+j)) if error else d
            l=a.index(str(90+j)) if error else 0
            rows.append(dict(model_output=a,document_text=d,pair_id='fiction-'+str(len(rows)),
                 spans=[dict(start=l,end=l+1,type='number')] if error else []))
    g.phase='rehearsal'
    report=classify(rows,[[2*j,2*j+1]for j in range(6)],pack,False)
    assert not report['issues'] and report['pairs']==12 and report['groups']==6
    metadata=[mix65.observe('fiction',0,Exact(int(i%2)),a,d)for i,(a,d) in enumerate(inputs(rows))]
    core=imported()
    assert core.MIX=='3fdb53b44ac260efb102572989b1d9329a9c85f482dbc3c56100beeded4e0ae4'
    require_hash(U/'shipchild65.py',WORKER_SHA)
    assert not g.count and not g.official and not g.registry and all(row['raw']==row['target']for row in metadata)
    assert pack==bind(entry,binding,True) and code==pinned(entry)
    complete=seal(g.root/'complete.json',dict(begin=begin,fiction_only=True,roles_read=dict(g.count),
          guards=failures,checked=len(rows),preserved_elapsed=len(rows),test=report,entry=entry,public_permission=False))
    print('Checked coordinator only',len(rows),failures,complete)
if __name__=='__main__':
    assert len(sys.argv)==5
    if sys.argv[1]=='demo':rehearsal(*sys.argv[2:])
    elif sys.argv[1]=='confirm':official_run(*sys.argv[2:])
    else:raise ValueError('unknown mode')
