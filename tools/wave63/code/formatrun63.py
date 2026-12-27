"""All 1,536 invented contrasts through the shipped CLI and localhost API. No dataset."""
from service63 import *
import pairgen63 as generator
import re
K=Path(os.environ['KIT63']).resolve()
SITE=RUN/'publication/interfaces'
DATA=K/'evidence/contrasts'
PREV='e285d2a5a3964ec3b8cf6f77a77c17d788d6436ef6ffaf49f229eb2b0066e699'
SYN='e05bbafed642e2b47d7fb62ca62dc99d42e679d13d5fef33e277f19afe041780'
APP='6feed4cf7f5adcb7fa6acf872a08b3318408467948f488ca8f292e59e7da71aa'
WIN='dc7f0a736b6c7f786b30cf749432ed58e096bc716c897ac38f500adf06ce50e3'
PRODUCT=K/'runtime/spanver-0.4.0.exe'
PORTABLE=K/'runtime/spanver-0.4.0.zip'
MODES=('exe','zip310','zip312')
SOURCES=['service63.py','ops63.py','funcbase63.py','job63.py','pairgen63.py','common63.py']
def forbid(event,args):
    if event in ('socket.connect','socket.bind','socket.sendto'):
        assert args[-1]==('127.0.0.1',8765)
    if event=='socket.getaddrinfo':assert args[0]=='127.0.0.1' and args[1]==8765
sys.addaudithook(forbid)
def head(create=False):
    assert __debug__ and RUN.drive.upper()=='F:' and Path(os.environ['TEMP']).drive.upper()=='F:'
    assert sha(PRODUCT)==WIN and sha(PORTABLE)==APP
    assert sha(DATA/'registration.json')==PREV and sha(DATA/'artificial.z')==SYN
    assert sha(PUBLISH)=='1514f2fffc1a35aff4539de09d9d066c5ab7edbe1d5d6efd2109cfd1feb4e7f1'
    assert read(PUBLISH)['zip']==APP and read(PUBLISH)['exe']==WIN
    env=read(RUN/'audit/environmentF.json')
    assert env['python310_exe']==sha(Path(os.environ['PY10'])) and env['python312_exe']==sha(Path(sys.executable))
    tree=RUN/read(RELEASE)['directory']
    assert verify_directory(PORTABLE,tree,APP)
    assert stamp(tree)==stamp(K/'source/compact')
    rows=generator.cases()
    info=generator.audit(rows)
    assert info==read(DATA/'registration.json')['sample']
    assert all(('\r' in x['model_output'])==(x['form']=='unicode') and '\r' not in x['document_text'] for x in rows)
    prior=unpack(DATA/'artificial.z')
    approx=prior['E2']
    assert len(approx)==1536 and jbytes(approx)==jbytes(prior['Q'])
    reg=SITE/'registration.json'
    assert reg.exists()!=create
    study=dict(utc=now(),plan=sha(SITE/'plan.md'),code=sha(Path(__file__)),script=Path(__file__).name,
        files={s:sha(CODE/s) for s in SOURCES},binary=WIN,portable=APP,sample=info['hash'],data=SYN,previous=PREV,
        reference=digest(approx),name='Q-18651',page=hashlib.sha256(PAGE.encode()).hexdigest(),
        py310=env['python310_exe'],py312=env['python312_exe'],restricted_calls=0,timing=False,ranking=False)
    lock(reg,study)
    return rows,approx,tree,sha(reg)
def destination(tag):
    assert re.fullmatch('formats63-[a-z0-9]{1,14}',tag)
    return RUN.parent/tag
def normalize(value):return value.replace('\r\n','\n').replace('\r','\n')
def txtfile(base,name,data):
    p=base/(name+'-'+hashlib.sha256(data).hexdigest()+'.txt')
    if not p.is_file():
        with p.open('xb') as fi:fi.write(data)
    assert p.read_bytes()==data
    return p
def run_cli(cmd,base,a,d,files):
    an=txtfile(files,'Ответ',a.encode('utf-8-sig'))
    doc=txtfile(files,'Источник',d.encode('utf-8'))
    full=[*cmd,'verify','--answer-file',str(an),'--document-file',str(doc),'--json']
    with owned(full,base,clean_extra(base)) as (proc,memory):
        op,er=proc.communicate(timeout=160)
        if proc.returncode!=0:return {'exit':proc.returncode,'stderr':hashlib.sha256(er).hexdigest()}
    try:return json.loads(op.decode('utf8'))
    except (ValueError,UnicodeError):return dict(exit=0,invalid_output=True)
def stable_checked(fields,a,d):
    if 'meta' not in fields:return dict(schema=False,output=fields)
    try:
        assert math.isfinite(fields['meta']['elapsed_ms']) and fields['meta']['elapsed_ms']>=0
        schema(fields,a,d,'Q-18651')
    except (TypeError,ValueError,KeyError,AssertionError):return dict(schema=False,output=stable(fields))
    return dict(schema=True,output=stable(fields))
def invoke_series(task,mode,cmd,root,rows,ref,stage,chk,slot):
    source=root/'inputs'
    if task=='cli':source.mkdir(exist_ok=True)
    chosen=[i for i,r in enumerate(rows) if task!='lf' or r['form']=='unicode']
    normal=task=='lf'
    assert len(chosen)==(192 if normal else 1536)
    if task!='cli':
        assert request('GET','/health',200)==dict(status='ok',service='spanver',backend='compact')
        assert request('GET','/',200)==PAGE
    first=lock(stage/'start.json',dict(utc=now(),receipt=chk,mode=mode,task=task,indices=digest(chosen),n=len(chosen)))
    items=stage/'responses';items.mkdir(exist_ok=True)
    actual=[]
    for i in chosen:
        path=items/(str(i).zfill(4)+'.z')
        row=rows[i]
        a=row['model_output'];d=row['document_text']
        if normal:a=normalize(a)
        if path.exists():r=unpack(path)
        else:
            if task=='cli':fields=run_cli(cmd,slot,a,d,source)
            else:
                try:fields=post(a,d)
                except AssertionError as exc:
                    fields={'error':type(exc).__name__,'status':str(exc)[:110]}
            r=stable_checked(fields,a,d)
            with path.open('xb') as f:f.write(zlib.compress(jbytes(r),5))
        actual.append(r)
        if len(actual)%192==0:print(mode,task,len(actual),'of',len(chosen),now(),flush=True)
    values=[r['output'] for r in actual]
    diff=[(j,u) for j,u in zip(chosen,actual,strict=True) if not u['schema'] or jbytes(u['output'])!=jbytes(ref[j])]
    side=stage/'differences.z'
    obj=actual if normal else diff
    if not side.exists():
        with side.open('xb') as f:f.write(zlib.compress(jbytes(obj),6))
    assert jbytes(unpack(side))==jbytes(obj)
    lock(stage/'complete.json',dict(utc=now(),start=sha(stage/'start.json'),n=len(values),kind='full' if normal else 'delta',
          before=digest([ref[j] for j in chosen]),after=digest(values),schema=sum(r['schema'] for r in actual),
          vs_original=len(diff),delta=sha(side),records=digest(actual)))
    print('Result',task,mode,len(values),len(diff),sha(stage/'complete.json'),now(),flush=True)
    return sha(stage/'complete.json')
def run(tag,part,mode):
    assert part in ('cli','http') and mode in ('new','resume')
    rows,prev,tree,reg=head()
    root=destination(tag)/part
    if mode=='new':assert not root.exists()
    else:assert (root/'start.json').exists()
    lock(root/'start.json',dict(utc=now(),registration=reg,tag=tag,part=part,code=sha(Path(__file__))))
    chk=sha(root/'start.json')
    done={}
    for label in MODES:
        assert sha(PRODUCT)==WIN and verify_directory(PORTABLE,tree,APP)
        cmd=command(PRODUCT if label=='exe' else tree,label)
        stage=root/label
        slot=stage/'scratch'
        slot.mkdir(parents=True,exist_ok=True)
        if part=='cli':done[label]=invoke_series(part,label,cmd,root,rows,prev,stage,chk,slot)
        else:
            with loopback(cmd,slot):
                done[label]=invoke_series(part,label,cmd,root,rows,prev,stage,chk,slot)
                if label=='zip310':done['lf']=invoke_series('lf',label,cmd,root,rows,prev,root/'lf',chk,slot)
    lock(root/'complete.json',dict(utc=now(),start=chk,reports=done,originals=4608,
          normalized=192 if part=='http' else 0,real_inputs=0))
    print('Completed',part,sha(root/'complete.json'),now(),flush=True)
if __name__=='__main__':
    assert __debug__
    if sys.argv[1:]==['register']:print('Registered',head(True)[-1])
    else:run(*sys.argv[1:])
