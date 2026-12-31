"""Verified per-input features with checkpoints. F-only; no targets passed to workers."""
from control66 import *
import subprocess
J=R/'judgment'
PL='b1a47d45cf127b350b75a02be8340bd011844afe640a93c33ae0ef9ad81cb003'
FS='5e1904e37b4ae29e0c699916f834fe8b9f4cbb0f064f964f1e6d66a70916c098'
CS='9664615e80e29c1acf399ca903a8a2fcba2de8373bac67514f7e0738fc027c1d'
EM='10db84f69a2947f49702ad1fe261252f46a1b69af87809bd8c05fd19eeeb9fa3'
READY={'mini':'ba7d058b7fd19c64e8ba2efe3ffba9d2926e73f211ea92d397e29a6dd2a95bbc','mnli':'1db44d08d4454d92bd8b80db9f787ae65947676a8496a65356ba63e3bd3b73c7'}
def env_for(folder):
    assert folder.resolve()==folder and J in folder.parents
    folder.mkdir(parents=True)
    env={k:v for k,v in os.environ.items()if k.upper()in ('WINDIR','SYSTEMROOT','NUMBER_OF_PROCESSORS','PROCESSOR_ARCHITECTURE','SYSTEMDRIVE','COMSPEC','OS')}
    win=Path(os.environ['SystemRoot'])
    env.update(PATH=os.pathsep.join([str(win/'System32'),str(win)]),PYTHONUTF8='1',PYTHONIOENCODING='utf-8',
        PYTHONDONTWRITEBYTECODE='1',PYTHONNOUSERSITE='1',TRANSFORMERS_OFFLINE='1',HF_HUB_OFFLINE='1',
        HF_HUB_DISABLE_TELEMETRY='1',HF_HUB_DISABLE_PROGRESS_BARS='1',TOKENIZERS_PARALLELISM='false',
        USE_TF='0',USE_FLAX='0',USE_TORCH='1',TORCH_FORCE_WEIGHTS_ONLY_LOAD='1',CUDA_VISIBLE_DEVICES='')
    for k in 'TEMP TMP TMPDIR HOME USERPROFILE APPDATA LOCALAPPDATA XDG_CACHE_HOME MPLCONFIGDIR HF_HOME TORCH_HOME TORCHINDUCTOR_CACHE_DIR NUMBA_CACHE_DIR HF_DATASETS_CACHE'.split():env[k]=str(folder)
    for k in 'OMP_NUM_THREADS OPENBLAS_NUM_THREADS MKL_NUM_THREADS VECLIB_MAXIMUM_THREADS NUMEXPR_NUM_THREADS BLIS_NUM_THREADS'.split():env[k]='1'
    return env
def anchors(tag):
    pin(R/'control66.py','2bb907e8f189e14fc0a06aa539e9a0039ad06afb60b8944221f63bad599aa368')
    pin(J/'plan.md',PL);pin(J/'predict66.py',FS);pin(J/'claim66.py',CS)
    pin(R/'nli/engine66b.py',EM)
    proof=read(R/'nli'/(tag+'-b')/'ready.json',READY[tag])
    return proof['model']
def stream_data(g):
    payload=[[p['model_output'],p['document_text']]for p in g]
    assert len(payload)==551 and all(isinstance(x,str)for pair in payload for x in pair)
    return payload
def identity(tag,pay):
    return dict(plan=PL,extractor=FS,engine=EM,features=CS,release=PREV,probe=READY[tag],origin=BASESHA,
        packer=sha(Path(__file__)),tag=tag,n=len(pay),ordered_sha256=H(encode(pay)),batch=25,mode='no labels, train text only')
def checked(result,rows):
    items=result['items'];stat=result['stats']
    assert set(result)=={'items','stats'}and len(rows)==len(items)==stat['total']
    assert all(type(k)==str and type(v)==int and v>=0 for k,v in stat.items())
    assert sum(map(bool,items))==stat['total']-stat.get('fallback',0)
    assert sum(len(m)-1 for m in items if m)==stat.get('units',0)
    assert 3*sum(map(len,items))==stat.get('positions',0)>=stat.get('unique',0)
    for (a,d),it in zip(rows,items,strict=True):
        if len(a)>2500 or len(d)>24000 or not a.strip()or not d.strip():assert not it;continue
        assert 2<=len(it)<=17 and it[0][:2]==[it[1][0],it[-1][1]]
        last=0
        for j,(l,h,f,raw)in enumerate(it):
            assert 0<=l<=h<len(a)and len(f)==69 and len(raw)==3 and all(len(z)==3 for z in raw)
            assert all(math.isfinite(x)for x in f+sum(raw,[]))
            if j:
                assert last<=l and not a[last:l].strip()
                last=h+1
        assert not a[last:].strip()
    return items
def walk(tag,pay,save_new=None):
    path=J/tag
    meta=read(path/'identity.json')
    assert meta==identity(tag,pay)
    previous=sha(path/'identity.json');stats=collections.Counter();rows=[];files={}
    for k in range(0,len(pay),25):
        sample=pay[k:k+25]
        p=path/f'block-{k:03}.json'
        receipt=p.with_suffix('.receipt')
        if not p.exists():
            assert save_new is not None
            start=time.perf_counter()
            data=save_new(sample)
            checked(data,sample)
            sign=seal(p,dict(response=data,previous=previous,index=k))
            seal(receipt,dict(sha256=sign))
            print(tag,k+len(sample),'of',len(pay),'block',round(time.perf_counter()-start,2),now(),flush=True)
        sig=read(receipt)['sha256'];block=read(p,sig)
        assert block['previous']==previous and block['index']==k
        rows.extend(checked(block['response'],sample));stats.update(block['response']['stats'])
        previous=sig;files[p.name]=sig
    assert len(rows)==len(pay)
    return rows,dict(stats=dict(stats),identity=sha(path/'identity.json'),blocks=files,tail=previous)
def load_rows(tag,g,seal_hash):
    m=read(OUT/('features-'+tag+'.json'),seal_hash)
    assert m['model']==anchors(tag)
    rows,details=walk(tag,stream_data(g))
    assert details==m['cache']
    return rows
def main(tag,job):
    assert re.fullmatch('r[0-9]{2}',job)
    model=anchors(tag)
    path=J/tag;work=path/job
    assert not work.exists()and not(OUT/('features-'+tag+'.json')).exists()
    env=env_for(work)
    seal(work/'start.json',dict(utc=now(),tag=tag,plan=PL,extractor=FS,version=sha(Path(__file__))))
    with (work/'error.log').open('xb')as err,subprocess.Popen([sys.executable,'-I','-S','-B','-X','utf8','-u',str(J/'predict66.py'),tag],
          env=env,cwd=work,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=err,creationflags=subprocess.CREATE_NO_WINDOW)as proc:
        def readback():
            data=proc.stdout.readline()
            if not data:
                raise RuntimeError('Worker failed before reply, see error.log')
            return json.loads(data)
        def compute(rows):
            proc.stdin.write(encode(rows)+b'\n');proc.stdin.flush()
            return readback()
        try:
            check=readback()
            assert set(check)=={'model','selftest'}and check['model']==model and check['selftest']['reproducible']
            print(tag,'worker checked',seal(work/'probe.json',check),now(),flush=True)
            g,*_=source()
            pay=stream_data(g);meta=identity(tag,pay)
            if not(path/'identity.json').exists():seal(path/'identity.json',meta)
            data,result=walk(tag,pay,compute)
        finally:
            proc.stdin.close()
        assert not proc.stdout.read()and proc.wait(timeout=180)==0
    pub=dict(utc=now(),probe=sha(work/'probe.json'),start=sha(work/'start.json'),run=job,model=model,
             cache=result,plan=PL,program=sha(Path(__file__)),stderr=sha(work/'error.log'))
    print('complete',tag,seal(OUT/('features-'+tag+'.json'),pub),result['stats'])
if __name__=='__main__':main(*sys.argv[1:])
