"""Static, read-only entry-point audit plus a closed list of synthetic examples. Does not run any gate."""
import os,sys,hashlib,subprocess,datetime,ast,re,json,zlib
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import pairgen63 as gen
from proofkit63 import filehash,digest,raw,read
from collect63 import w,k,ev,r
SITE=w/'publication/consumer'
CHILD=w/'code/consumerchild63.py'
PY=Path(os.environ['PY10']).resolve()
SYNS='e285d2a5a3964ec3b8cf6f77a77c17d788d6436ef6ffaf49f229eb2b0066e699'
HEAD='735172a0af234c1379d8635ccd96041cb58d3e12'
DOC='docs/runtime_provenance.md'
DOC_BLOB='809ed6e162d5ef726eef4b6039ea9cd4b4a05b86'
ARM={'branch':r,'release':k/'source/compact'}
ASSET=('boundary_config.json','decoder_config.json','model_head.json','multispan_config.json','precision_config.json',
       'ranker_weights.json','ranker_weights_v26.zlib','share_calibration.json','span_confidence.json','splits.json','type_thresholds.json')
ANCHORS=('tools/check_model_provenance.py','tools/evaluate_protocol.py','tools/protocol_common.py',
         'tools/rule39.py','tools/rule53.py','tools/freeze_data.py','tools/training_registry.py',
         'docs/protocol.md','docs/data_registry.md','.github/workflows/metrics.yml',
         'spanver/evaluate.py','spanver/module.py','spanver/ranker.py','spanver/product.py','spanver/protocol_candidates.py')
ABSENCE=('data/runtime_provenance.json','data/runtime_evidence','artifacts/model_head.json','spanver/compact63.dat')
def git(*args):
    assert os.environ['GIT_NO_LAZY_FETCH']=='1' and os.environ['GIT_ALLOW_PROTOCOL']=='file'
    c=['git','-c','safe.directory='+r.as_posix(),'-C',str(r),*args]
    return subprocess.check_output(c,creationflags=subprocess.CREATE_NO_WINDOW).decode('utf8').strip()
def blob(data):
    return hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()
def utc():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def save(p,info):
    p.parent.mkdir(exist_ok=True,parents=True)
    with p.open('xb') as out:
        out.write(raw(info));out.flush();os.fsync(out.fileno())
def inspect():
    assert git('rev-parse','HEAD')==HEAD
    pairs=git('ls-tree','-r','HEAD','--',*ANCHORS,DOC,*ABSENCE,'spanver/model_head.json','spanver/share_calibration.json')
    entries={}
    for record in pairs.splitlines():
        header,name=record.split('\t')
        mode,kind,value=header.split()
        assert mode=='100644' and kind=='blob'
        entries[name]=value
    assert entries[DOC]==DOC_BLOB
    assert set(entries)==set(ANCHORS)|{DOC,'spanver/model_head.json','spanver/share_calibration.json'}
    code={}
    for name in entries:
        path=(SITE/'runtime_provenance.md' if name==DOC else r/name)
        assert path.is_file() and not path.is_symlink()
        body=path.read_bytes()
        canonical=body if blob(body)==entries[name] else body.replace(b'\r\n',b'\n')
        assert blob(canonical)==entries[name],name
        code[name]=dict(sha256=filehash(path),git_blob=entries[name],crlf=body!=canonical)
    def src(name):return (r/name).read_text('utf8').splitlines()
    a=src('.github/workflows/metrics.yml')
    assert a[131].strip()=='held-acceptance:' and a[138].replace(' ','')=='if:'+'$'+'{{false}}'
    assert 'evaluate_protocol.py' in a[182] and 'held351_v4' in a[182]
    gate=src('tools/check_model_provenance.py')
    schema,profile=[ast.literal_eval(gate[idx].split('=',1)[1].strip()) for idx in [19,20]]
    comps=dict(ast.literal_eval('\n'.join(gate[25:32]).split('=',1)[1].strip()))
    assert len(comps)==5 and 'encoder' in gate[32]
    assert '.dat' not in gate[75] and '.json' in gate[75] and '.zlib' in gate[75]
    assert 'verify_ci_lineage' in '\n'.join(gate[258:278])
    charge=src('tools/evaluate_protocol.py')
    assert 'from spanver.evaluate import evaluate_pairs' in charge[10]
    assert 'validate_runtime()' in charge[66] and 'log_access(' in charge[72]
    assert 'load_split(' in charge[74] and 'evaluate_pairs(pairs)' in charge[80]
    assert 'from .module import verify' in src('spanver/evaluate.py')[6]
    assert 'verify(' in src('spanver/evaluate.py')[225]
    assert 'product.verify' not in '\n'.join(charge)
    return dict(head=HEAD,sources=code,missing_from_tree=ABSENCE,profile=profile,schema=schema,
             named={**comps,'encoder':['models/<encoder_directory>']},workflow_active=False,
             procedure_backend='spanver.module.verify',requested_backend='spanver.product.verify:compact',
             proposed_access=False,checked_inference=False)
def snapshot(path,label):
    assets=ASSET+(() if label=='branch' else ('compact63.dat',))
    codekeys=('__init__.py','product.py','module.py','evaluate.py','ranker.py','protocol_candidates.py')
    return {n:filehash(path/'spanver'/n) for n in (*codekeys,*assets)}
def register(create=False):
    assert __debug__ and w.drive.upper()==r.drive.upper()==k.drive.upper()=='F:'
    assert filehash(PY)==read(ev/'audit/environmentF.json')['python310_exe']
    assert filehash(ev/'contrasts/registration.json')==SYNS
    cases=gen.cases()
    assert gen.audit(cases)==read(ev/'contrasts/registration.json')['sample']
    roles={n:snapshot(path,n) for n,path in ARM.items()}
    for n in ('module.py','evaluate.py','protocol_candidates.py','ranker.py','ranker_weights.json'):
        assert roles['branch'][n]==roles['release'][n]
    details=inspect()
    frozen=ev/'frozen.json'
    info=dict(utc=utc(),script=Path(__file__).name,code=filehash(Path(__file__)),plan=filehash(SITE/'plan.md'),
         child=filehash(CHILD),sample=gen.digest(cases),generator=filehash(Path(gen.__file__)),python=filehash(PY),
         checks=details,roles=roles,freeze=filehash(frozen),contrasts=SYNS,artificial=filehash(ev/'contrasts/artificial.z'))
    p=SITE/'registration.json'
    if create:save(p,info)
    else:assert p.is_file() and read(p)==json.loads(raw(dict(info,utc=read(p)['utc'])))
    return info,cases,filehash(p)
def run(tag,mode):
    assert re.fullmatch('entry63-[a-z0-9]{1,12}',tag)
    info,rows,reg=register()
    root=w.parent/tag
    pre=root/'start.json'
    if mode=='new':
        assert not root.exists()
        save(pre,dict(utc=utc(),tag=tag,code=info['code'],registration=reg))
    else:assert mode=='resume' and read(pre)['registration']==reg
    start=filehash(pre)
    env={z:m for z,m in os.environ.items() if z.upper() in
        ('WINDIR','SYSTEMROOT','SYSTEMDRIVE','NUMBER_OF_PROCESSORS','PROCESSOR_ARCHITECTURE','PATHEXT','COMSPEC','TEMP','TMP','TMPDIR','APPDATA','LOCALAPPDATA')}
    env['PATH']=str(PY.parent)+os.pathsep+os.path.join(os.environ['SystemRoot'],'System32')
    env.update(PYTHONNOUSERSITE='1',PYTHONDONTWRITEBYTECODE='1',PYTHONUTF8='1',PYTHONIOENCODING='utf-8')
    data=[{n:q[n] for n in ('model_output','document_text','spans')} for q in rows]
    anchors={}
    for label,folder in ARM.items():
        out=root/(label+'.json')
        if not out.is_file():
            assert snapshot(folder,label)==info['roles'][label]
            msg=raw(dict(rows=data,allow=list(info['roles'][label]),hashes=digest(info['roles'][label])))
            print('Synthetic only',label,len(rows),utc(),flush=True)
            result=subprocess.run([str(PY),'-I','-B','-S','-X','utf8',str(CHILD)],input=msg,env=env,cwd=folder,
                            creationflags=subprocess.CREATE_NO_WINDOW,timeout=3600,capture_output=True)
            if result.returncode:
                print('Child error',result.returncode,result.stderr.decode('utf8','replace')[-550:],flush=True)
                raise SystemExit(1)
            response=json.loads(result.stdout)
            assert response['n']==len(response['coordinates'])==1536
            assert snapshot(folder,label)==info['roles'][label]
            save(out,dict(utc=utc(),label=label,start=start,response=response))
        assert read(out)['start']==start
        anchors[label]=filehash(out)
        result=read(out)['response']
        print(label,result['events'],sorted(result['opened']),anchors[label],utc(),flush=True)
    save(root/'complete.json',dict(utc=utc(),start=start,anchors=anchors,artificial=3072,real_input_count=0,
           m7_calls=0,ranking=False,network=False,activated_workflows=0,protected_access=False))
    print('Completed',filehash(root/'complete.json'),flush=True)
if __name__=='__main__':
    assert __debug__
    if sys.argv[1:]==['register']:print('Registered',register(True)[-1])
    else:run(*sys.argv[1:])
