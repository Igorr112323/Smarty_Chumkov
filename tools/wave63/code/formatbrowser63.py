"""Exercise native EXE and unchanged web UI only on artificial data. Runs in a local headless browser."""
from formatrun63 import *
PAGEJS=CODE/'formatpage63.cjs'
NODEJS=Path(os.environ['NODE63'])
ENGINE=Path(os.environ['WEBENGINE63'])
PW=Path(os.environ['PW_DIR63'])/'playwright/package.json'
def browser_head(create=False):
    rows,ref,tree,reg=head()
    registration=SITE/'browser.json'
    assert reg=='4c2a9d593b8f9338e8787d60424375242a0e17abe682f2bc4a5e1948c7b499dc'
    assert registration.exists()!=create
    info=read(K/'evidence/function/operations/browser/start.json')
    conf=dict(utc=now(),registration=reg,script=Path(__file__).name,code=sha(Path(__file__)),js=sha(PAGEJS),
              node=sha(NODEJS),browser=sha(ENGINE),pw=sha(PW),widths=[390,1440],pairs=1536)
    for key in ('browser','node','pw'):assert info[key]==conf[key]
    lock(registration,conf)
    return rows,ref,sha(registration)
def batch(items,expected,width,area):
    area.mkdir(parents=True,exist_ok=True)
    env=clean_extra(area)
    env.update(USERPROFILE=str(area),HOME=str(area),PW_DIR63=str(PW.parents[1]),WEBENGINE63=str(ENGINE),
               LOCALAPPDATA=str(area/'profile'),APPDATA=str(area/'data'),TEMP=str(area),TMP=str(area))
    payload=dict(page=hashlib.sha256(PAGE.encode()).hexdigest(),rows=items,width=width)
    out=subprocess.run([str(NODEJS),str(PAGEJS)],cwd=area,env=env,input=jbytes(payload),timeout=1200,
                capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW)
    if out.returncode!=0:
        note=area/('failure-'+hashlib.sha256(out.stderr).hexdigest()[:14]+'.txt')
        if not note.exists():
            with note.open('xb') as f:f.write(out.stderr)
        raise RuntimeError((out.returncode,out.stderr.decode('utf8','replace')[:526]))
    block=json.loads(out.stdout)
    assert block['outside']==0 and block['posts']==len(items)==len(block['feedback'])
    assert block['width']==width
    for record,(ix,a,d) in zip(block['feedback'],items,strict=True):
        assert record['i']==ix
        if record['code']!=200:continue
        row=json.loads(record.pop('text'))
        record['ok']=stable_checked(row,normalize(a),normalize(d))['schema']
        record['fields']=digest(stable(row))
        record['same']=record['fields']==digest(expected[ix])
        if not record['same']:record['received']=stable(row)
    return block
def browser(tag,mode):
    assert mode in ('new','resume')
    rows,control,reg=browser_head()
    folder=destination(tag)
    net=folder/'http'
    assert read(net/'complete.json')['reports']['lf']==sha(net/'lf/complete.json')
    patch=net/'lf/differences.z'
    assert sha(patch)==read(net/'lf/complete.json')['delta']
    lf=unpack(patch)
    ids=[i for i,r in enumerate(rows) if r['form']=='unicode']
    assert len(lf)==len(ids)==192 and all(r['schema'] for r in lf)
    for j,x in zip(ids,lf,strict=True):control[j]=x['output']
    root=folder/'browser'
    if mode=='new':assert not root.exists()
    else:assert (root/'start.json').is_file()
    header=dict(utc=now(),registration=reg,tag=tag,http=sha(net/'complete.json'),lf=sha(patch),control=digest(control))
    lock(root/'start.json',header)
    start=sha(root/'start.json')
    scratch=root/'host'
    scratch.mkdir(exist_ok=True)
    completed={}
    with loopback(command(PRODUCT,'exe'),scratch):
        assert request('GET','/',200)==PAGE
        for width in (390,1440):
            stage=root/str(width)
            group={}
            for j,topic in enumerate(generator.GROUPS):
                cases=[[i,rows[i]['model_output'],rows[i]['document_text']] for i in range(j*192,(j+1)*192)]
                assert all(rows[ix]['group']==topic for ix,_,_ in cases)
                path=stage/'responses'/(topic+'.z')
                path.parent.mkdir(exist_ok=True,parents=True)
                if path.exists():block=unpack(path)
                else:
                    block=batch(cases,control,width,stage/('tmp-'+topic))
                    with path.open('xb') as f:f.write(zlib.compress(jbytes(block),7))
                group[topic]=sha(path)
                assert block['width']==width and block['posts']==192
                print('Chromium',width,topic,block['posts'],'HTTP OK',sum(r['code']==200 for r in block['feedback']),
                      'equal',sum(r.get('same',False) for r in block['feedback']),
                      'UI',sum(all(r.get(k,False) for k in ('marks','rows','facts','whole')) for r in block['feedback']),
                      'outside',block['outside'],now(),flush=True)
            lock(stage/'complete.json',dict(utc=now(),start=start,width=width,groups=group,expected=1536))
            completed[str(width)]=sha(stage/'complete.json')
    lock(root/'complete.json',dict(utc=now(),start=start,reports=completed,real_inputs=0))
    print('Browser complete',sha(root/'complete.json'),now(),flush=True)
if __name__=='__main__':
    assert __debug__
    if sys.argv[1:]==['register']:print('Browser receipt',browser_head(True)[-1])
    else:browser(*sys.argv[1:])
