"""Local integration of real TXT/MD opening and JSON downloads on invented data."""
from formatbrowser63 import *
import filecases63 as cases
JS=CODE/'filepage63.cjs'
SPEC=RUN/'publication/files'
def register(create):
    _,_,reg=browser_head()
    spec=dict(utc=now(),plan=sha(SPEC/'plan.md'),code=sha(Path(__file__)),script=Path(__file__).name,js=sha(JS),
      helper=sha(CODE/'filecases63.py'),runtime=sha(PRODUCT),browser=reg,page=hashlib.sha256(PAGE.encode()).hexdigest(),
      data=cases.descriptors(),real_inputs=0,ranking=False,timing=False)
    p=SPEC/'registration.json'
    assert p.exists()!=create
    lock(p,spec)
    return sha(p),spec
def trial(tag):
    assert re.fullmatch('files63-[a-z0-9]{1,14}',tag)
    reg,spec=register(False)
    root=RUN.parent/tag
    assert not root.exists()
    root.mkdir()
    lock(root/'start.json',dict(utc=now(),tag=tag,registration=reg,product=sha(PRODUCT)))
    temp=root/'chromium'
    temp.mkdir()
    (temp/'downloads').mkdir()
    env=clean_extra(temp)
    env.update(USERPROFILE=str(temp),HOME=str(temp),PW_DIR63=str(PW.parents[1]),WEBENGINE63=str(ENGINE),
               LOCALAPPDATA=str(temp/'profile'),APPDATA=str(temp/'data'),TEMP=str(temp),TMP=str(temp))
    for label,a,d,sa,sd in cases.trials():
        with (temp/(label+'-document.md')).open('xb') as f:f.write(cases.encode(d,sd))
        with (temp/(label+'-answer.txt')).open('xb') as f:f.write(cases.encode(a,sa))
    for name,blob in cases.reject().items():
        with (temp/('invalid-'+name+'.txt')).open('xb') as f:f.write(blob)
    with loopback(command(PRODUCT,'exe'),root):
        assert request('GET','/',200)==PAGE
        packet=dict(page=spec['page'],**spec['data'])
        out=subprocess.run([str(NODEJS),str(JS)],cwd=temp,env=env,input=jbytes(packet),timeout=1620,
                capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW)
    if out.returncode!=0:
        with (root/'execution.txt').open('xb') as f:f.write(out.stderr)
        raise RuntimeError(out.stderr.decode('utf8','replace')[:580])
    stats=json.loads(out.stdout)
    assert stats==read(temp/'summary.json')
    assert stats['summary']['external']==0
    assert len(stats['negative'])==12 and len(stats['valid'])==6
    for q in stats['negative']:
        assert read(temp/f"invalid-{0 if q['field']=='document' else 1}-{q['name']}.json")==q
    for (label,a,d,*_),q in zip(cases.trials(),stats['valid'],strict=True):
        assert q['label']==label and q==read(temp/(label+'-state.json'))
        p=temp/(label+'-api.json')
        assert q['api']==sha(p)
        if q['status']==200:
            resp=read(p)
            check=stable_checked(resp,cases.normalize(a),cases.normalize(d))
            if q['report']:
                copy=temp/(label+'-save.json')
                assert q['export']==sha(copy)
                print(label,q['n'],q['rows'],q['notice'],q['exported'],q['whole'],q['match'],q['rowClick'],q['keyClick'],q['reset'],q['complete'],read(copy)==resp,check['schema'])
    blobs={p.name:p.read_bytes().decode('utf8') for p in temp.glob('*.json') if p.name=='summary.json' or p.name.endswith(('-api.json','-save.json'))}
    store=root/'files.z'
    with store.open('xb') as f:f.write(zlib.compress(jbytes(blobs),7))
    assert unpack(store)==blobs
    lock(root/'complete.json',dict(utc=now(),registration=reg,start=sha(root/'start.json'),
                 files=sha(store),summary=sha(temp/'summary.json'),product=sha(PRODUCT)))
    print(stats['summary'],sha(root/'complete.json'),now())
if __name__=='__main__':
    assert __debug__ and len(sys.argv)==2
    if sys.argv[1]=='register':print('Registered',register(True)[0])
    else:trial(sys.argv[1])
