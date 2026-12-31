"""Reproducible packaging and change endorsement. Staging never opens a protected corpus."""
import package65 as S
from package65 import *
from nativebuild63 import expand
SCRIPT=Path(__file__).resolve()
PPIN='d2b14d6afa05158f4e448d1e03607e1952f227a8e3455c570484c892fa0594b7'
TECHREG='f1dce2f0d87bfcef76dc0b01c2ec142e56342c7ef1f66bfa2ffe28d2856c5410'
def validate(files,orig):
    assert not any(n.endswith(('.jsonl','splits.json','.dll','.exe','.pyd','.pyc')) or 'test301' in n for n in files)
    assert set(orig)<=set(files)
    for f in ('web.py','api.py','cli.py','__main__.py','share_calibration.json','module.py','evaluate.py','protocol_candidates.py'):
        assert files['spanver/'+f]==orig['spanver/'+f]
    for n,b in files.items():
        assert n.isascii() and '\\' not in n and ':' not in n and '..' not in n and not n.startswith('/')
        if n.endswith('.py'):
            ast.parse(b,filename=n,feature_version=(3,10))
        if n.endswith('.json'):json.loads(b)
        if n not in orig:assert n.startswith('spanver/') and n.endswith(('.py','.json','.zlib'))
    return True
def finish(box,files,orig,meta,extra=None,keep=True):
    if extra is not None:files,meta=extra(files,meta)
    files['SHA256SUMS.txt']=carrier.manifest(files)
    validate(files,orig)
    body=carrier.archive(files)
    with zipfile.ZipFile(io.BytesIO(body)) as z:
        assert sorted(files)==z.namelist() and not z.testzip()
        assert all(z.read(n)==b for n,b in files.items())
    checks={n:H(b) for n,b in files.items()}
    delta={n:H(b) for n,b in files.items() if orig.get(n)!=b}
    deltas=dict(schema='client-delta.2',baseline=BASHA,zip=H(body),files=delta)
    info=dict(recipe=meta,zip=H(body),bytes=len(body),zip_ok=len(body)<=600000,margin=600000-len(body),
              files=len(files),manifest=checks['SHA256SUMS.txt'],delta=len(delta),mode=meta['route'],python=sys.version.split()[0],
              config=digest(meta),zlib=zlib.ZLIB_RUNTIME_VERSION,builder=sha(THIS),web=checks['spanver/web.py'],
              active_config=checks['spanver/rule53.py'],code=checks['spanver/product.py'])
    if keep:
        assert H(body)==save_bytes(box/'spanver-0.2.3+rule53.zip',body)
        actual=expand(box/'spanver-0.2.3+rule53.zip',box/'expanded')
        assert actual==checks
        info.update(approved=once(box/'approval.json',deltas),members=once(box/'members.json',checks))
        once(box/'receipt.json',info)
    return body,checks,info,files
def two_copies(folder,family,index,mode,extra=None):
    orig=clean()
    copies=[]
    for j in (1,2):
        box=folder/('copy-'+str(j));box.mkdir()
        files,meta=prepare_system(family,index,'full',{},box,orig,mode)
        body,checks,info,_=finish(box,files,orig,meta,extra)
        copies.append((body,checks,info))
    assert copies[0]==copies[1]
    for n in ('approval.json','members.json','receipt.json','spanver-0.2.3+rule53.zip'):
        assert (folder/'copy-1'/n).read_bytes()==(folder/'copy-2'/n).read_bytes()
    info=copies[0][-1]
    print('Rebuilt',family,index,mode,info['zip'],info['bytes'],'pass',info['zip_ok'],'members',info['files'],flush=True)
    return info
def tech(tag):
    assert re.fullmatch('i[0-9a-z]{1,10}',tag) and sha(THIS)==PPIN
    d=PACK/'technical'
    assert sha(d/'registration.json')==TECHREG and sha(d/'plan.md')==read(d/'registration.json')['plan']
    fixed=deps()
    src,choice=confirm_selection('width')
    assert choice['fixed']==347 and sha(src/'choice.json')==read(d/'registration.json')['choice']
    out=d/tag;out.mkdir()
    start=once(out/'start.json',dict(utc=now(),inputs=fixed,script=sha(SCRIPT),family='width',fixed=347,
             mode='index',plan=TECHREG,selection=sha(src/'choice.json'),official=False,technical_only=True))
    try:
        info=two_copies(out,'width',347,'index')
        assert deps()==fixed
    except BaseException as err:
        import traceback
        once(out/'failure.json',dict(utc=now(),start=start,error=type(err).__name__,frames=[(Path(x.filename).name,x.name,x.lineno)
                                   for x in traceback.extract_tb(err.__traceback__)]))
        raise
    print('Engineering package',once(out/'complete.json',dict(utc=now(),begin=start,receipt=info,copies=2,same=True)),flush=True)
if __name__=='__main__':tech(*sys.argv[1:])
