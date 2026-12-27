"""Build the archived open training features from the original 551 inputs, offline, on F only."""
from pathlib import Path
import os,sys,re,json,datetime,hashlib
def deny(event,args):
    if event in ('socket.sendto','socket.connect','socket.getaddrinfo','socket.gethostbyname','socket.bind'):
        raise PermissionError(event)
def utc():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def digest(file):return hashlib.sha256(file.read_bytes()).hexdigest()
def read(file):return json.loads(file.read_bytes())
def write(p,d):
    with p.open('xb') as f:
        f.write(json.dumps(d,sort_keys=True,ensure_ascii=False,allow_nan=False,indent=2).encode()+b'\n')
def clean(d):return {k:v for k,v in d.items() if k not in ('utc','seconds','complete')}
def run(name):
    assert __debug__ and re.fullmatch('inputs63-[a-z0-9]{1,12}',name)
    assert sys.version_info[:3]==(3,12,14)
    sys.addaudithook(deny)
    w=Path(os.environ['WORK63']).resolve()
    root=Path(os.environ['ROOT_PROJECT']).resolve()
    inp=w/'publication/inputs';folder=w.parent/name
    assert folder.resolve().parent==w.parent and folder.drive.upper()==Path(os.environ['TEMP']).drive.upper()=='F:'
    assert not folder.exists() and not os.getenv('ISOLATION63') and not os.getenv('PLANS63')
    assert digest(inp/'registration.json')=='35e7d7546bb44408b8b8f5d9a39b36e86b44d21e41ab5e7ec118a4ee14f0949c'
    pin=read(inp/'registration.json')
    assert digest(inp/'plan.md')==pin['plan']
    for f,h in pin['old'].items():assert digest(w/f)==h
    for f,h in pin['programs'].items():assert digest(w/'code'/f)==h
    for f,h in pin['checked'].items():assert digest(root/f)==h
    assert digest(inp/'encoders.json')==pin['archive']
    folder.mkdir()
    (folder/'oldref').mkdir()
    os.environ.update(ISOLATION63=str(w/'audit/isolation.json'),PLANS63=str(w/'plans'),WORK63=str(folder),
        W60_TMP=str(folder/'oldref'),W60_ROOT=str(root),RUN62=str(folder/'oldrun'),JOB_WORK=str(folder),
        META63=str(inp/'encoders.json'),COPYFROM63=str(folder),REPO63=str(w/'code'))
    os.chdir(folder)
    start=dict(utc=utc(),script=digest(Path(__file__)),notice=digest(inp/'registration.json'),source=pin['old'])
    write(folder/'start.json',start)
    sys.path.insert(0,str(w/'code'))
    from continuity63 import source
    import common63
    assert common63.RUN==folder and common63.ROOT==root
    g,v,t,splits,groups,rec=source()
    assert len(g)==551 and len(groups)==533 and rec['val_intersections']==0
    print('Registry checked',len(g),utc(),flush=True)
    sys.path.insert(0,os.environ['W61_PREV'])
    import inputs60
    assert digest(Path(inputs60.__file__))==pin['features'] and inputs60.TMP==folder/'oldref'
    inputs60.environment()
    old=read(w/'oldref/train.features.json')
    references=read(Path(os.environ['W61_CODE'])/'proof.json')
    assert old==references['train.features']
    temp=inputs60.features(g,'train')
    assert len(temp)==551 and read(folder/'oldref/train.features.json')==old
    assert digest(folder/'oldref/train.in.z')==old['sha256']
    del temp
    print('R re-created',old['candidates'],old['sha256'],utc(),flush=True)
    import signals62
    assert digest(Path(signals62.__file__))==pin['checked']['tools/wave62/signals62.py']
    assert signals62.RUN==folder/'oldrun'
    def registered():return g,v,t,rec['receipt']
    signals62.registry=registered
    signals62.extract('L','train')
    lex=read(folder/'oldrun/A/train_L.json')
    assert clean(lex)==clean(read(w/'oldrun/A/train_L.json'))==clean(read(inp/'encoders.json')['records']['train_L'])
    assert len(signals62.load('L','train'))==551
    print('L re-created',lex['sha256'],utc(),flush=True)
    import rebuildB63
    assert rebuildB63.FOLDER==folder/'rubert'
    rebuildB63.go()
    ru=read(folder/'rubert/proof.json')
    assert ru['all_equal'] and ru['start']==digest(folder/'rubert/start.json')
    assert clean(read(folder/'rubert/start.json'))==clean(read(w/'rubert/start.json'))
    assert [clean(x) for x in ru['results']]==[clean(x) for x in read(w/'rubert/proof.json')['results']]
    hashes={}
    for n in ('oldref/train.in.z','oldrun/A/train_L.z','rubert/train_B1.z','rubert/train_B2.z'):
        p=folder/n
        assert p.read_bytes()==(w/n).read_bytes()
        hashes[n]=dict(sha256=digest(p),size=p.stat().st_size)
    records={x:digest(folder/x) for x in ['start.json','oldref/train.features.json','oldrun/A/train_L.json','rubert/start.json','rubert/proof.json']}
    write(folder/'complete.json',dict(utc=utc(),reproduction=pin['reproduction'],freeze=pin['old']['frozen.json'],
        records=records,hashes=hashes,groups=len(groups),pairs=len(g),equal=True,data='train core',network=False,
        validation_inference=0,semantic_inference=0,acceptance_access=False))
    print('Inputs verified',len(hashes),digest(folder/'complete.json'),utc(),flush=True)
if __name__=='__main__':run(sys.argv[1])
