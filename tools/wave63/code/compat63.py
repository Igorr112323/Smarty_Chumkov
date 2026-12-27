"""Engineering erratum. Replace one guard at a proven ValueError for nondecimal numeric characters."""
from common63 import *
from static63 import genpyc,signed
from compiler63 import write_once,extract,rawhash
from continuity63 import source
from concurrent.futures import ThreadPoolExecutor,as_completed
import zipfile,io,subprocess
import delivery63 as prev
import cross63,seal63,late63,relink63
from functools import lru_cache
FIX='fd8759cdfe8827caabac77e1be1324ee068390ba782640ecdd1ba90a0205c781'
PLAN_FOLDER=RUN/'unicode'
SHIP=PLAN_FOLDER/'releases'
CROSS=PLAN_FOLDER/'cross'
DEMO=CODE/'uniprobe63.py'
DRIVER=CODE/'compat63.py'
TECHNICAL=PLAN_FOLDER/'technical'
ENTRY='spanver/entry63.py'
BEFORE=b'        if not (whole + frac).isdigit():'
AFTER=b'        if not (whole + frac).isdecimal():'
KEYS=('O','Q','R','S','T','U','V','W','X','Y','Z','AA','AD','AE','AF','AG','AH','AI','AC')
def area(it):return SHIP/it['stage']
def index(s):return SHIP/s/'index.json'
def archive(it):return area(it)/(it['name']+'.zip') if 'erratum' in it else prev.archive(it)
def unpacked(it):return area(it)/it['name'] if 'erratum' in it else prev.unpacked(it)
def catalog(s):
    if s not in KEYS:return prev.catalog(s)
    a=read(index(s))
    assert a['plan']==FIX and a['code']==sha(DRIVER)
    assert a['original']==sha(prev.index(s)) and a['stage']==s and a['identical']
    return a['items']
def unpack_zip(path):
    with zipfile.ZipFile(path) as z:
        assert z.testzip() is None
        return {n:z.read(n) for n in z.namelist()}
def bind(fn,cmd,role,expand):
    args=[cmd,'-I','-B','-S','-X','utf8',str(DEMO),role]
    if expand:args.append('all')
    job=subprocess.run(args,cwd=fn,env=prev.env_clean(),capture_output=True,timeout=60)
    if job.returncode:raise RuntimeError(job.stderr.decode('utf8','replace')[-550:])
    x=json.loads(job.stdout)
    assert x['status']==('accepted' if role=='after' else 'ValueError')
    return x
def prove():
    assert plan('unicode')==FIX
    endpoint=PLAN_FOLDER/'initial.json'
    if endpoint.exists():
        old=read(endpoint)
        assert old['code']==sha(DRIVER) and old['worker']==sha(DEMO)
        return old
    ex=prev.catalog('Y')[0]
    trials=[bind(prev.unpacked(ex),exe,'before',True) for exe in (os.environ['PY10'],sys.executable)]
    return lock(endpoint,dict(utc=now(),plan=FIX,worker=sha(DEMO),code=sha(DRIVER),versions=trials,
                             sample=ex['name'],source=ex['sha256']))
@lru_cache(None)
def amend(src,pyc):
    assert src.count(BEFORE)==1 and AFTER not in src
    assert src.count(b'amount = str(int(whole + frac) * scale)')==1
    obj={ENTRY:src.replace(BEFORE,AFTER)}
    compile(obj[ENTRY],ENTRY,'exec')
    if pyc:obj.update(genpyc(obj))
    return obj
def patch(it):
    assert it['stage'] in KEYS
    p=prev.archive(it)
    assert sha(p)==it['sha256']
    original=unpack_zip(p)
    update=amend(original[ENTRY],it['precompiled'])
    assert set(update)<=set(original)
    obj=dict(original)
    obj.update(update)
    z=signed(obj)
    delta=[k for k in original if original[k]!=obj[k]]
    assert set(delta)==set(update)|{'SHA256SUMS.txt'}
    record=dict(it,bytes=len(z),sha256=rawhash(z),zip_ok=len(z)<=600000,internal_bytes=sum(map(len,obj.values())),
             manifest=rawhash(obj['SHA256SUMS.txt']),shared_inference=rawhash(obj[ENTRY]),
             executable_code=digest({k:rawhash(v) for k,v in obj.items() if k.endswith(('.py','.pyc'))}),
             erratum=dict(plan=FIX,original=it['sha256'],old_size=it['bytes'],modified={k:rawhash(obj[k]) for k in delta}))
    prev.verify_bytes(record,z)
    assert record['zip_ok'] and it['zip_ok']
    return record,z
def deliver(s):
    src=prev.catalog(s)
    if s not in KEYS:
        assert all(BEFORE not in unpack_zip(prev.archive(it))[ENTRY] for it in src)
        return src
    if index(s).exists():return catalog(s)
    items=[]
    for i in src:
        old=seal63.sealed_item(i,s)
        assert old['tokens5']
        it,z=patch(i)
        write_once(archive(it),z)
        extract(z,unpacked(it))
        items.append(it)
    amend.cache_clear()
    for i,check in zip(src,items,strict=True):
        it,z=patch(i)
        assert z==archive(it).read_bytes() and it==check
    lock(index(s),dict(utc=now(),stage=s,plan=FIX,code=sha(DRIVER),original=sha(prev.index(s)),
                      identical=True,items=items))
    print('repack',s,len(src),'same model and settings',now(),flush=True)
    return items
def tech(it):
    folder=unpacked(it)
    marker=TECHNICAL/it['stage']/(it['name']+'.json')
    if marker.is_file():return read(marker)
    expected=read(prev.smoke(it))
    assert expected['sha256']==it['erratum']['original']
    before=prove()
    measures=[]
    extra=[]
    for cmd,prior in zip((os.environ['PY10'],sys.executable),before['versions'],strict=True):
        x=bind(folder,cmd,'after',it['name']==before['sample'])
        e=json.loads(subprocess.check_output([cmd,'-I','-B','-S','-X','utf8',str(prev.INSPECTOR),it['name']],cwd=folder,env=prev.env_clean(),timeout=180))
        if it['name']==before['sample']:
            assert all(x[k]==prior[k] for k in ('version','group','characters','decimal','non_decimal'))
        extra.append(x)
        measures.append(e)
    assert measures==expected['measurements']
    return lock(marker,dict(utc=now(),name=it['name'],plan=FIX,archive=it['sha256'],old=sha(prev.smoke(it)),
             code=sha(DRIVER),extra=extra,inspector=sha(prev.INSPECTOR),worker=sha(DEMO),all_same=True,measurements=measures))
def confirm(s):
    p=PLAN_FOLDER/'proofs'/(s+'.json')
    evidence={}
    count=rows=0
    original=prev.verification(s)
    for v in cross63.VERSIONS:
        f=CROSS/s/(v+'.json')
        item=read(f)
        ref=read(original/f.name)
        assert item['code']==ref['code']==sha(CODE/'cross63.py')
        assert item['worker']==ref['worker']==sha(CODE/'projector63.py')
        assert item['packages']==sha(index(s)) and ref['packages']==sha(prev.index(s))
        assert item['verified']==ref['verified'] and not item['verified']['coordinate_errors']
        assert item['open_results']==ref['open_results']==sha(RUN/s/'results.json')
        for a,b in zip(item['export_runs'],ref['export_runs'],strict=True):
            for key in ('calls','tokens','model_hashes','full','spans','precompiled','wrapper','version'):
                assert a[key]==b[key],(s,v,key)
            count+=a['calls']
        rows+=item['verified']['rows']
        evidence[v]=dict(after=sha(f),before=sha(original/f.name))
    meta=read(CROSS/s/'status.json')
    assert not meta['mismatches'] and rows==meta['compared']
    inventory={}
    for entry in catalog(s):
        z=TECHNICAL/s/(entry['name']+'.json')
        detail=read(z)
        assert detail['all_same'] and detail['archive']==sha(archive(entry))==entry['sha256']
        assert detail['worker']==sha(DEMO) and detail['code']==sha(DRIVER)
        inventory[entry['name']]=sha(z)
    return lock(p,dict(utc=now(),versions=evidence,calls=count,compared=rows,stage=s,program=sha(DRIVER),
           status=sha(CROSS/s/'status.json'),all_old_hashes_equal=True,index=sha(index(s)),technical=inventory))
def recheck(s,g,splits):
    for entry in catalog(s):tech(entry)
    print('technical',s,now(),flush=True)
    resources=relink63.resource if s=='S' else late63.resource
    cross63.stage_job(s,g,splits,SHIP,CROSS,resources)
    progress=confirm(s)
    print('all model hashes, spans, full responses equal',s,progress['calls'],now(),flush=True)
    return s
def seal(it,s):
    if s not in KEYS:
        assert 'erratum' not in it
        assert BEFORE not in unpack_zip(prev.archive(it))[ENTRY]
        return seal63.sealed_item(it,s)
    assert it['erratum']['plan']==FIX
    assert it['stage']==s
    raw=archive(it).read_bytes()
    prev.verify_bytes(it,raw)
    after=unpack_zip(archive(it))
    folder=unpacked(it)
    assert {p.relative_to(folder).as_posix() for p in folder.rglob('*') if p.is_file()}==set(after)
    assert all((folder/f).read_bytes()==q for f,q in after.items())
    original=unpack_zip(prev.archive(it))
    assert sha(prev.archive(it))==it['erratum']['original']
    assert original[ENTRY].replace(BEFORE,AFTER)==after[ENTRY]
    assert set(after)==set(original)
    assert all(after[n]==original[n] for n in after if n not in it['erratum']['modified'])
    info=read(PLAN_FOLDER/'proofs'/(s+'.json'))
    assert info['index']==sha(index(s)) and info['all_old_hashes_equal']
    assert info['technical'][it['name']]==sha(TECHNICAL/s/(it['name']+'.json'))
    return info
def closure(s,former):
    if s not in KEYS:return former,None
    reg=confirm(s)
    corrected=catalog(s)
    assert len(former)==len(corrected)
    for orig,fresh in zip(former,corrected,strict=True):
        assert fresh['erratum']['original']==orig['sha256']
        assert all(orig[k]==fresh[k] for k in orig if k not in
            ('bytes','sha256','internal_bytes','manifest','shared_inference','executable_code','zip_ok'))
        seal(fresh,s)
    return corrected,dict(pin=sha(PLAN_FOLDER/'proofs'/(s+'.json')),archive=sha(index(s)),
            repeated_calls=reg['calls'],repeated_comparisons=reg['compared'],size=len(corrected))
def build_list(stages):
    p=prove()
    print('ordinary digit error verified',p['versions'],now(),flush=True)
    for s in stages:deliver(s)
def check_list(stages):
    g,_,_,splits,groups,receipt=source()
    errors=[]
    with ThreadPoolExecutor(max_workers=int(os.environ.get('UNICODE_WORKERS','4'))) as pool:
        jobs={pool.submit(recheck,s,g,splits):s for s in stages}
        for task in as_completed(jobs):
            try:task.result()
            except Exception as err:
                errors.append(jobs[task])
                import traceback
                traceback.print_exc(file=sys.stdout)
    if errors:raise RuntimeError('cross: '+','.join(errors))
    print('verified',stages,now(),flush=True)
if __name__=='__main__':
    action=sys.argv[1]
    selected=tuple(sys.argv[2].split(',')) if len(sys.argv)>2 else KEYS[:-1]
    assert all(s in KEYS for s in selected) and action in ('build','cross','both')
    if action in ('build','both'):build_list(selected)
    if action in ('cross','both'):check_list(selected)
