"""Read-only layout diagnosis in an unmodified browser tab of our own synthetic test EXE."""
from formatbrowser63 import *
PROBE=CODE/'layoutprobe63.cjs'
STATICS=RUN/'publication/layout'
WIDTHS=[320,390,600,760,761,768,1440]
def register(create):
    rows,_,reg=browser_head()
    orig=RUN.parent/'formats63-01/browser'
    meta=orig/'complete.json'
    assert sha(meta)=='31b392e095b94ae358c3d768c4874b51e5e0b0eed0771af69603e98673255b7b'
    link=orig/'390/complete.json'
    assert sha(link)==read(meta)['reports']['390']
    values={}
    for topic,h in read(link)['groups'].items():
        f=orig/'390/responses'/(topic+'.z')
        assert sha(f)==h
        for item in unpack(f)['feedback']:values[item['i']]=item
    assert len(values)==1536
    failed=[i for i in range(len(rows)) if values[i]['overflow']>0]
    initial=[min(i for i in range(len(rows)) if rows[i]['group']==t and not values[i]['overflow']) for t in generator.GROUPS]
    example=max(failed,key=lambda i:values[i]['overflow'])
    assert len(initial)==8 and len(failed)==214 and example==484
    selected=sorted(initial+failed)
    spec=dict(utc=now(),plan=sha(STATICS/'plan.md'),script=Path(__file__).name,code=sha(Path(__file__)),js=sha(PROBE),
         previous=sha(meta),registration=reg,chosen=selected,reference=initial,illustration=example,widths=WIDTHS,
         page=hashlib.sha256(PAGE.encode()).hexdigest())
    prior=STATICS/'registration.json'
    assert create!=prior.exists()
    lock(prior,spec)
    return spec,sha(prior),rows,values
def run(name):
    assert re.fullmatch('width63-[a-z0-9]{1,14}',name)
    s,reg,rows,values=register(False)
    dest=RUN.parent/name
    assert not dest.exists()
    dest.mkdir()
    lock(dest/'start.json',dict(utc=now(),name=name,registration=reg))
    items=[[i,normalize(rows[i]['model_output']),normalize(rows[i]['document_text'])] for i in s['chosen']]
    area=dest/'window'
    area.mkdir()
    env=clean_extra(area)
    env.update(USERPROFILE=str(area),HOME=str(area),PW_DIR63=str(PW.parents[1]),WEBENGINE63=str(ENGINE),
           LOCALAPPDATA=str(area/'profile'),APPDATA=str(area/'data'),TEMP=str(area),TMP=str(area))
    data=dict(cases=items,example=s['illustration'],widths=WIDTHS,page=s['page'])
    print('Local, unchanged page',sha(PRODUCT),len(items),now(),flush=True)
    with loopback(command(PRODUCT,'exe'),dest):
        assert request('GET','/',200)==PAGE
        proc=subprocess.run([str(NODEJS),str(PROBE)],cwd=area,env=env,input=jbytes(data),timeout=1200,
                   capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW)
    if proc.returncode:
        with (dest/'technical.txt').open('xb') as f:f.write(proc.stderr)
        raise RuntimeError(proc.stderr.decode('utf8','replace')[:420])
    result=json.loads(proc.stdout)
    assert result['posts']==len(result['output'])==222
    assert len(result['screens'])==3 and not result['crashes'] and not result['external']
    for img in result['screens']:
        assert img['sha']==sha(area/img['file'])
    for obj,(i,a,d) in zip(result['output'],items,strict=True):
        response=json.loads(obj.pop('text'))
        assert obj['i']==i
        obj['fields']=schema(response,a,d,'Q-18651')
        obj['same']=obj['fields']==values[i]['fields']
        assert [q['view'] for q in obj['values']]==WIDTHS
    out=dest/'geometry.z'
    with out.open('xb') as f:f.write(zlib.compress(jbytes(result),7))
    assert unpack(out)==result
    lock(dest/'complete.json',dict(utc=now(),start=sha(dest/'start.json'),registration=reg,
              inputs=len(items),synth_only=True,geometry=sha(out),sha256=sha(PRODUCT)))
    print('Confirmed responses',sum(t['same'] for t in result['output']),sha(dest/'complete.json'),now())
if __name__=='__main__':
    assert __debug__ and len(sys.argv)==2
    if sys.argv[1]=='register':print('Registered layout',register(True)[1])
    else:run(sys.argv[1])
