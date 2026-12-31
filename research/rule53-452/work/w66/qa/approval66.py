"""Authenticate the actual files used for local tests. No application import here."""
from pathlib import Path
import sys,os,json,hashlib,datetime,zipfile,io,re,stat,ast
ROOT=Path(__file__).resolve().parent
R=ROOT.parent
W65=R.parent/'w65'
F=R.parents[1]
PL='abec7ec7528037f8ac7d50bbe8a1fda4880dfb6ead71c3ba4030aa641c3616d2'
MAT='2ee6a48217857873b76fe4f9245e84205ce2106ce16f9ebeac801fb1a90c2a0b'
GEN='ae2f7ff978e4cc026ec0caefde6dd6d3af5c51cc47cabe54bbcd5d850a837dd8'
PAGE='e4ce85ec415c0358daf50c94c56449d8e066462b529a95a4651bc86eac574148'
NATIVE='3ac4d7344b63693ce5a930a70e3fd0ca81585425d81f91d175fe794d0df63e35'
RULE='spanver/rule53.py'
STUDY='7d5d60c40c37591d2622bb38a52e18f07cb2114899e2dff277a2bf03aceed2dc'
GATE='bcf6ba5f631b3600027d97a4b3a3115ed44416f656f5336630cf6f354893636c'
ARCH='spanver-0.2.3+rule53.zip'
CP312=Path('C:/UsersLocal/LOCAL_PROFILE/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe')
CP310=F/'resources/build310/tools/python.exe'
MARKS={CP310:'3cce33d75d6fdae4e004d0bdf149320b3147482a9caf370079dcb9c191a1b260',
       CP312:'c42d93504af87179011bdf7cbd81a1fd1e834ce8df36e49e34f12148e32c368d'}
assert ROOT==Path('F:/Smarty_Chumkov_work/work/w66/qa')and __debug__ and sys.dont_write_bytecode
def h(data):return hashlib.sha256(data).hexdigest()
def enc(x):return json.dumps(x,sort_keys=True,ensure_ascii=False,separators=(',',':'),allow_nan=False).encode()
def utc():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def clean(p,isdir=False):
    p=Path(p)
    assert p.is_absolute()and p.resolve(strict=True)==p and (F in p.parents or p in MARKS)
    for part in (p,*p.parents):
        status=part.lstat()
        assert not status.st_file_attributes&stat.FILE_ATTRIBUTE_REPARSE_POINT
        if part==p and not isdir:assert stat.S_ISREG(status.st_mode)and status.st_nlink==1
        else:assert stat.S_ISDIR(status.st_mode)
    return p
def get(p,sig=None):
    data=clean(p).read_bytes()
    if sig is not None:assert sig==h(data),Path(p).name
    return data
def obj(p,sig=None):return json.loads(get(p,sig))
def unique(target,data):
    assert ROOT in target.parents and target.resolve()==target and not target.exists()
    target.parent.mkdir(parents=True,exist_ok=True)
    with target.open('xb')as f:f.write(data);f.flush();os.fsync(f.fileno())
    get(target,h(data))
    return h(data)
def issue(target,rec):return unique(target,enc(rec)+b'\n')
def input_checks():
    get(ROOT/'plan.md',PL);get(R/'make66.py',GEN);get(R/'search66.py',STUDY)
    get(R/'native/double66.py',NATIVE);get(R/'relation/registered.json',GATE)
    for p,d in MARKS.items():assert h(p.read_bytes())==d
    assert Path(os.environ['TEMP']).drive=='F:'
def literal(src,k):
    found=[ast.literal_eval(n.value)for n in ast.parse(src).body if isinstance(n,ast.Assign)and any(getattr(t,'id',None)==k for t in n.targets)]
    assert len(found)==1
    return found[0]
def scrutinize(blob,members):
    assert len(blob)<=600000 and len(members)==len(set(k.casefold()for k in members))==126
    with zipfile.ZipFile(io.BytesIO(blob))as z:
        assert not z.comment and z.namelist()==sorted(members)and len(z.infolist())==126
        assert sum(q.file_size for q in z.infolist())<16000000
        for x in z.infolist():
            assert x.filename.isascii()and x.filename==x.orig_filename and not x.is_dir()
            assert x.compress_type==zipfile.ZIP_DEFLATED and x.date_time==(1980,1,1,0,0,0)
            assert not stat.S_ISLNK(x.external_attr>>16)and x.flag_bits&1==0
            k=x.filename
            assert k in ('README.txt','SHA256SUMS.txt')or re.fullmatch(r'spanver/(?:_rules53/)?[a-zA-Z0-9_]+[.](?:py|json|zlib)',k)
            assert not any(s in k.lower()for s in ('splits.json','/held','/m7','/m8','/gold','semantic_acceptance','/validation'))
        assert z.testzip()is None
        files={n:z.read(n)for n in members}
    assert all(h(v)==members[n]for n,v in files.items())
    assert files['SHA256SUMS.txt']==''.join(members[k]+'  '+k+'\n'for k in sorted(members)if k!='SHA256SUMS.txt').encode()
    return files
def assembly(package,sig):
    assert re.fullmatch('p[0-9]+',package)
    base=R/'shipment/full'/package
    pair=obj(base/'proof.json',sig)
    assert pair['code']==GEN and pair['identical']and pair['package']==package
    rec=pair['info'];source=rec['recipe']
    assert rec['code']==GEN and rec['source']==MAT and rec['web']==PAGE and rec['version']=='0.2.3'
    assert rec['files']==126 and rec['zip_ok']and rec['limit']==600000 and source['mode']=='fixed'
    assert rec['fold']==source['fold']=='full' and source['full']and not source['test']
    assert source['decision']==pair['decision']and source['learned']==pair['full']
    dec=obj(R/'learn/decision.json',pair['decision'])
    qual=obj(R/'learn/complete.json',source['confirmation'])
    full=obj(R/'learn/full.json',pair['full'])
    layer=obj(R/'relation/freeze.json')
    assert dec['no_T_used']and dec['setup']['driver']==STUDY
    assert layer['registered']==GATE and layer['decision']==pair['decision']==full['decision']==qual['freeze']
    assert qual['evaluated_T']and not (qual['val']or qual['M7']or qual['M8']or qual['test'])
    assert source['index']==dec['fixed']['portable']==layer['global_choice']
    assert source['weights']==full['weights']and rec['model']==source['portable']==full['portable']
    assert full['choice']==rec['option']==dec['parameters']['portable']and rec['method']=='rule53-statement-'+str(source['index'])
    assert get(R/'learn/weights/full0.json',source['weights'])
    packed=get(R/'learn/portable.json',source['portable'])
    stable=obj(R/'shipment/check1.json',MAT)['records']['full']['proof']['runtime']
    for j in ('1','2'):
        folder=base/j
        assert obj(folder/'receipt.json',pair['receipt'])==rec
        approval=obj(folder/'approval.json',rec['approved'])
        assert set(approval['delta'])=={RULE,'spanver/local66.py','spanver/relation66.py','spanver/claim66.py',
             'spanver/learn66.json','README.txt','SHA256SUMS.txt'}
        assert approval['label']=='full'and not approval['deleted']and approval['source']==MAT and approval['archive']==rec['zip']
        members=obj(folder/'members.json',rec['members'])
        assert {**stable,**approval['delta']}==members and members['spanver/web.py']==PAGE
        data=get(folder/ARCH,rec['zip'])
        assert len(data)==rec['bytes']<=600000
        files=scrutinize(data,members)
        assert files['spanver/learn66.json']==packed and literal(files[RULE],'NAME')==rec['method']
        assert literal(files[RULE],'MODEL66')==rec['model']and list(literal(files[RULE],'OPTION66'))==rec['option']
        assert rec['manifest']==members['SHA256SUMS.txt']and rec['config']==members[RULE]
        home=clean(folder/'expanded',True)
        assert set(x.relative_to(home).as_posix()for x in home.rglob('*')if x.is_file())==set(members)
        assert all(get(home/n)==v for n,v in files.items())
    return base/'1',rec,members,pair,data
def executable(job,sig,rec,pair):
    assert re.fullmatch('[a-z0-9-]{2,32}',job)
    path=R/'native'/('run-'+job)
    out=obj(path/'complete.json',sig)
    assert out['tag']==job and out['schema']=='N66.1.complete' and out['name']==rec['method']
    assert out['zip']==rec['zip']and out['zip_receipt']==pair['receipt']and out['manifest']==rec['manifest']
    assert out['identical_rebuild']and out['inspected_both']and out['code_identity']and out['resource_identity']
    assert out['exe']==out['second']==out['exe_sha256']
    assert out['zip_pass']and out['exe_pass']and out['file']=='spanver-0.2.3.exe'
    assert not(path/'failed.json').exists()
    assert obj(path/'attempt.json',out['attempt'])['controller']==NATIVE
    assert obj(path/'input.json',out['input'])['source']['zip']==rec['zip']
    payload=get(path/out['file'],out['exe'])
    assert payload.startswith(b'MZ')and len(payload)==out['exe_bytes']<=9000000
    assert len(out['builds'])==len(out['inventories'])==2
    for i in range(1,3):
        build=path/('build-'+str(i))
        assert get(build/'dist/spanver.exe')==payload
        assert obj(build/'receipt.json',out['builds'][i-1]['receipt'])['sha256']==out['exe']
        assert obj(path/('inventory-'+str(i)+'.json'),out['inventories'][i-1])['exe']==out['exe']
    return path/out['file'],out
def seal(tag,package,proof,job,complete):
    input_checks()
    assert re.fullmatch('a[0-9]+',tag)
    folder,rec,members,pair,blob=assembly(package,proof)
    path,out=executable(job,complete,rec,pair)
    proposal=dict(utc=utc(),program=h(get(Path(__file__))),plan=PL,package=package,proof=proof,job=job,complete=complete,
        zip=rec['zip'],exe=out['exe'],receipt=pair['receipt'],method=rec['method'],model=rec['model'],source=rec['config'],
        members=rec['members'],study=rec['recipe']['confirmation'],selection=pair['decision'],qualified=False)
    print('Technical package lock',issue(ROOT/tag/'input.json',proposal))
def approved(tag,sig):
    assert re.fullmatch('a[0-9]+',tag)
    input_checks()
    q=obj(ROOT/tag/'input.json',sig)
    assert q['program']==h(get(Path(__file__)))and q['plan']==PL
    folder,rec,members,pair,blob=assembly(q['package'],q['proof'])
    path,out=executable(q['job'],q['complete'],rec,pair)
    assert q['zip']==rec['zip']and q['exe']==out['exe']and q['method']==rec['method']
    assert q['receipt']==pair['receipt']and q['model']==rec['model']
    return q,folder,rec,members,path,out
if __name__=='__main__':seal(*sys.argv[1:])
