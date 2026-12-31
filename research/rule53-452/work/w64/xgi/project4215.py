"""Independent projection check. Never trains, adjusts or selects a new recipe."""
import hashlib,json,sys,os,subprocess,datetime,zlib
from pathlib import Path
D=Path(__file__).resolve().parent
W=D.parent
assert D==Path('F:/Smarty_Chumkov_work/work/w64/xgi')==Path.cwd()
assert __debug__ and sys.dont_write_bytecode and sys.version_info[:3]==(3,12,14)
assert all(Path(os.environ[k]).resolve().is_relative_to(D) for k in ('TMP','TEMP','TMPDIR'))
def boundary(event,args):
    if event in ('socket.connect','socket.bind','socket.getaddrinfo','os.system','socket.sendto'):raise PermissionError('XGI-4215 offline')
    if event=='open' and not isinstance(args[0],int) and args[2]&(os.O_WRONLY|os.O_RDWR|os.O_TRUNC|os.O_CREAT|os.O_APPEND):
        p=Path(os.fsdecode(args[0])).resolve()
        if os.fsdecode(args[0]).casefold()!=os.devnull.casefold() and not p.is_relative_to(D):raise PermissionError('XGI-4215 scope')
sys.addaudithook(boundary)
def sha(p):return hashlib.sha256((D/p).read_bytes()).hexdigest()
def read(p):return json.loads((D/p).read_bytes())
def enc(t):return json.dumps(t,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode('utf-8')
def save(p,t):
    body=enc(t)+b'\n'
    if not (D/p).exists():
        with (D/p).open('xb') as f:f.write(body)
    assert (D/p).read_bytes()==body
    print(p,sha(p),flush=True)
    return sha(p)
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()
EXE=[os.environ['PY10'],sys.executable]
PIN={'projection-plan.md':'1a3809e89e6cb27f7c684f1a838bfe4d150481675b55ac59d6d3bd993562c9eb',
    'xgi4215.py':'93969935262cbd027359ce195fe92edf2a197419b0eed097be3e26e1bbdbaf66',
    'check4215.py':'4d1d260a77fe9b52cfaeb93f9befa4db3f88e675ab93e24dcbc3dbc2d4db977f',
    'start.json':'7055743e18733202b05c533c5891eca7239b1f7abf9e2abbe9cd4a15d0b4b552',
    'lock.json':'0b235632150c8b4da31e407d55c3f513d91c2f6e847fa5de44079464a1b3954e',
    'results.json':'523208cd0128cd7299e3c7cd632590fe9edd31a5aa5cacda923127e47b1f96dc',
    'full.json':'8b70c63125ca04f9936e69bcd378e5d442da3c6943a65a6505876eca87c047e9',
    'models/XGI-4215.json':'f11707c656acdff6353a45c155aedc7fcd063dde4f86114d0cee910c02fccc9d'}
def inputs():
    for n,h in PIN.items():assert sha(n)==h,n
    for n,h in read('start.json')['inputs'].items():assert sha(W/n)==h,n
    assert read('start.json')['definition']['versions']==[sha(Path(n)) for n in EXE]
    assert read('lock.json')['chosen']['M']==4215 and read('lock.json')['definitions']['4215']==[1,3,2,2,2,2,2]
    paths=list(PIN)+['project4215.py','xgi64.py','cuts64.py','training.json','local/coords.json','local/fold-indices.json']
    paths+=['models/'+k+'.json' for k in [*read('training.json')['folds'],'full']]
    assert sha('training.json')==read('lock.json')['training'] and sha('local/coords.json')==read('results.json')['local_coords']
    stamps={k:sha(k) for k in paths}
    if not (D/'projection-start.json').exists():
        save('projection-start.json',dict(utc=now(),sources=stamps,plan=PIN['projection-plan.md'],chosen=4215,fit=False))
    assert stamps==read('projection-start.json')['sources']
    return sha('projection-start.json')
def run(mode,payload):
    runs={}
    for path,key in zip(EXE,['3.10.11','3.12.14'],strict=True):
        job=subprocess.run([path,'-I','-B','-S','-X','utf8',str(D/'check4215.py'),mode],cwd=D,input=payload,
                stdout=subprocess.PIPE,check=True,creationflags=subprocess.CREATE_NO_WINDOW)
        proof=json.loads(job.stdout)
        assert proof['python']==key
        save('projection-'+mode+'-'+key+'.json',proof)
        runs[key]=proof
    a,b=runs.values()
    assert a['models']==b['models'] and a['synthetic']==b['synthetic']
    return runs
def main():
    mode=sys.argv[1:]
    assert mode in (['test'],['check'])
    start=inputs()
    if mode==['test']:
        assert sys.flags.isolated and sys.flags.no_site
        sys.path[:0]=[str(D/'core'),str(D)]
        import xgi4215
        weight=xgi4215.project(read('models/XGI-4215.json'))
        h=save('projection-XGI-4215.json',weight)
        runs=run('test',b'')
        note=dict(start=start,weights=h,bytes=len(enc(weight))+1,zlib9=len(zlib.compress(enc(weight)+b'\n',9)),proof=runs)
        save('projection-tested.json',note);return
    evidence=read('projection-tested.json')
    assert evidence['start']==start and evidence['weights']==sha('projection-XGI-4215.json')
    finished=read('complete.json')
    assert finished['cross_version'] and finished['models']==sha('full.json') and finished['results']==sha('results.json')
    assert finished['start']==sha('start.json') and not finished['held_access'] and not finished['val_access']
    sys.path[:0]=[str(W)]
    from data64 import source_train
    g,none,_,splits,groups,_=source_train()
    assert len(g)==551 and len(groups)==533 and none==[] and all(row['split']=='train' for row in g)
    payload=enc(dict(data=[[row['document_text'],row['model_output']] for row in g],splits=splits))
    runs=run('check',payload)
    for k,v in runs.items():
        assert v['models']==evidence['proof'][k]['models']
        assert v['synthetic']==evidence['proof'][k]['synthetic']
        assert v['matched']==2204 and v['tokens']==83344 and v['channels']==416720
    a,b=runs.values()
    assert a['panels']==b['panels']
    final=dict(start=start,test=sha('projection-tested.json'),complete=sha('complete.json'),weights=evidence['weights'],
            results=sha('results.json'),checks={k:sha('projection-check-'+k+'.json') for k in runs},
            same_coordinates=True,same_five_features=True,open_train_only=True,fit=False,chosen=4215,
            matched_per_python=a['matched'],features_per_python=a['channels'])
    save('projection-complete.json',final)
if __name__=='__main__':main()
