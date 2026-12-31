"""N65.2. Authenticate, or assemble twice on an explicit build. Never launch a product."""
from pathlib import Path
import hashlib,stat,sys
TOP=Path(__file__).resolve().parent
if not (__debug__ and sys.flags.isolated and sys.flags.no_site and sys.flags.dont_write_bytecode and sys.flags.utf8_mode
    and TOP==Path('F:/Smarty_Chumkov_work/work/w65/native') and sys.version_info[:3]==(3,10,11)
    and not (TOP/'__pycache__').exists()):
    raise RuntimeError('Only the registered CP310 -I -B -S -X utf8 on F')
PINS={
  "wire/registration.json": "960280878200fb0013eb4fd5d8b7be806fba7a7e1c154bfb1b2d208e22e4d266",
  "wire/plan.md": "eb5c1f8808a4b59725a32a65eab12127775c57bb0fda0e26602071ed2ed2ebdb",
  "payload65b.py": "f677794966def92a7c6e7ba26be0a3beb574eafc20625df577af3c9b2cf11a34",
  "base-members.json": "3e4fde5b9e48cf9b6541c4c398ff9f665e6d70c92beedfe40747905b450acfa3",
  "payload65.py": "98f6957e6220ad3219630294697adebe5646eef5881d8f772addaeeb5a1c55f8",
  "plan.md": "bb3b254d6f20269763eed67797024c7874c91080e0048c8c72d269080b7ea628",
  "registration.json": "79da5a1168bcb39b789b30462376197828f82e4beef1e983752011d7e9e9f882",
  "source65.py": "7b3d897a4a34f7493a30ba6a13e37d8ddb989b41dc16b0b2cbbedace3fa99c9c"
}
def controls():
    for name,expected in PINS.items():
        fn=TOP/name
        st=fn.lstat()
        if (fn.resolve()!=fn or st.st_file_attributes&stat.FILE_ATTRIBUTE_REPARSE_POINT or
            st.st_nlink!=1 or hashlib.sha256(fn.read_bytes()).hexdigest()!=expected):
            raise RuntimeError('Changed source '+name)
    return {**PINS,'double65b.py':hashlib.sha256((TOP/'double65b.py').read_bytes()).hexdigest()}
controls()
sys.path.insert(0,str(TOP))
from payload65b import *
import argparse,traceback
def builder():
    content(SITE/'PyInstaller/building/api.py','1f445adea889cf7e14b7654175465705e8e4973a6a4629c55344eedacc80b950')
    trusted=content(BUILD,pinned(BUILD))
    need(H(trusted)==read(HERE/'registration.json')['prior'],'original builder')
    spec=importlib.util.spec_from_file_location('_checked_nativebuild63',BUILD)
    impl=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(impl)
    need(Path(impl.__file__)==BUILD and impl.ENTRY_SHA==pinned(ENTRY) and impl.EPOCH==EPOCH and
         Path(impl.one.__code__.co_filename)==BUILD and content(BUILD,pinned(BUILD))==trusted,'builder anchor')
    return impl
def authorize(stage,impl):
    clean(stage.parent,HERE,True)
    need(stage.name in ('build-1','build-2') and stage.parent.parent==HERE and not stage.exists(),'new stage required')
    env=impl.clean(stage)
    env['PATH']=str(CP.parent)+os.pathsep+os.path.join(os.environ['SystemRoot'],'System32')
    need(env['SOURCE_DATE_EPOCH']==str(EPOCH) and env['PYTHONHASHSEED']=='0' and
         all(Path(env[k]).is_relative_to(stage) for k in ['TEMP','TMP','TMPDIR','APPDATA','LOCALAPPDATA',
              'XDG_CACHE_HOME','USERPROFILE','HOME','PYINSTALLER_CONFIG_DIR']),'builder temporary files')
    return commands(stage,env)
def preflight(expanded,zip_sha,receipt_sha):
    auth,files,blob=load_input(expanded,zip_sha,receipt_sha)
    graph=program_map(files,content(ENTRY,pinned(ENTRY)))
    ensure_no_app()
    return (dict(schema='N65.2.input',source=auth,collector='1f445adea889cf7e14b7654175465705e8e4973a6a4629c55344eedacc80b950',graph=graph,origin=PINNED,controls=controls(),
                 toolchain=VERSIONS,arguments=FLAGS,epoch=EPOCH,zip_limit=ZIP_MAX,exe_limit=EXE_MAX),files,blob)
def compact(record):
    s,g=record['source'],record['graph']
    return dict(admission=stamp(record),zip=s['zip'],zip_bytes=s['zip_bytes'],receipt=s['zip_receipt'],
        manifest=s['manifest'],method=s['method'],fold=s['fold'],mode=s['mode'],files=s['files'],source_modules=len(g['sources']),
        needed=len(g['required']),resources=len(g['resources']),graph=stamp(g),executed=False)
def check_dimensions(proof,source):
    need(proof['zip']==source['zip'] and proof['manifest']==source['manifest'],'ZIP and manifest anchors')
    need(proof['versions']==BUILD_VERSIONS and proof['flags']==FLAGS and proof['source_date_epoch']==EPOCH,'toolchain flags')
    need(proof['entry']==pinned(ENTRY) and proof['python_exe']==pinned(CP) and proof['builder']==pinned(BUILD),'trusted executable inputs')
    need(digest(proof['sha256']) and digest(proof['log']) and type(proof['bytes']) is int and 0<proof['bytes']<=EXE_MAX,'EXE size and digests')
    need(set(proof)==set('sha256 bytes zip manifest entry source_date_epoch versions flags python_exe builder log utc'.split()),'builder receipt fields')
    need(datetime.datetime.fromisoformat(proof['utc']).utcoffset()==datetime.timedelta(0),'UTC receipt')
def attest_one(stage,data,files,reader,approved):
    proof=read(stage/'receipt.json')
    check_dimensions(proof,data['source'])
    need(proof==approved,'builder receipt mismatch')
    local(stage/'pyinstaller.log',proof['log'],64_000_000)
    local(stage/'exe_entry.py',pinned(ENTRY))
    same_tree(stage/'src',files)
    exe=stage/'dist/spanver.exe'
    raw=local(exe,proof['sha256'],EXE_MAX)
    need(len(raw)==proof['bytes'],'EXE dimensions')
    inventory_note=inventory(exe,proof['sha256'],files,data['graph'],reader)
    need(inventory_note['source_manifest']==proof['manifest'] and inventory_note['bytes']==proof['bytes'],'inventory source')
    return raw,inventory_note
def same_pair(left,right,first,second,inv1,inv2):
    need(left==right and H(left)==first['sha256']==second['sha256'],'non-identical builds')
    need(second['bytes']==len(left)==first['bytes']<=EXE_MAX,'EXE byte limit')
    need(inv1==inv2,'inventory mismatch')
    need(all(first[k]==second[k] for k in first if k not in ('log','utc')),'receipt mismatch')
def report(tag,record,input_sha,attempt,builds,summaries,proof,inspection):
    source=record['source']
    data=dict(schema='N65.2.complete',tag=tag,input=input_sha,attempt=attempt,admission=stamp(record),builds=builds,
         inventories=summaries,manifest=source['manifest'],zip_receipt=source['zip_receipt'],
         zip=source['zip'],zip_bytes=source['zip_bytes'],zip_pass=True,zip_limit=ZIP_MAX,
         exe=proof['sha256'],exe_sha256=proof['sha256'],exe_bytes=proof['bytes'],exe_pass=True,exe_limit=EXE_MAX,
         name=source['method'],fold=source['fold'],mode=source['mode'],version=source['version'],file=EXE,
         second=proof['sha256'],second_bytes=proof['bytes'],identical_rebuild=True,
         entry=pinned(ENTRY),builder=pinned(BUILD),python=pinned(CP),versions=proof['versions'],flags=proof['flags'],
         counts=inspection['counts'],inspected_both=True,code_identity=True,resource_identity=True,
         headroom=EXE_MAX-proof['bytes'],distribution_bytes=source['zip_bytes']+proof['bytes'],
         bytes_including_expanded=source['zip_bytes']+proof['bytes']+source['bytes_expanded'],
         executed=False,verified_execution=False,contract_metrics=False)
    return data
def area(tag):
    need(re.fullmatch('[a-z0-9-]{2,32}',tag) and not BAD.search(tag),'tag')
    return HERE/('run-'+tag)
def failure(folder,step,error):
    trace=traceback.extract_tb(error.__traceback__)
    return emit(folder/'failed.json',dict(utc=now(),phase=step,partial=True,executed=False,exception=type(error).__name__,
         reason=str(error)[:1200],trace=[dict(file=Path(f.filename).name,line=f.lineno,name=f.name) for f in trace],
         automatic_retry=False))
def build(opts):
    folder=mkdir(area(opts.tag))
    phase='admission'
    try:
        attempt=emit(folder/'attempt.json',dict(tag=opts.tag,utc=now(),zip=opts.zip_sha,receipt=opts.receipt_sha,
                registration=PINS['registration.json'],controller=controls()['double65b.py'],executed=False))
        reader=environment()
        impl=builder()
        data,files,blob=preflight(opts.expanded,opts.zip_sha,opts.receipt_sha)
        if opts.admission is not None:
            need(digest(opts.admission) and stamp(data)==opts.admission,'unmatched inspection SHA')
        input_sha=emit(folder/'input.json',data)
        snapshot=mkdir(folder/'inputs')/ARCHIVE
        need(put(snapshot,blob)==opts.zip_sha,'source snapshot')
        print(js(compact(data)).decode(),flush=True)
        proofs=[]
        builds=[]
        scans=[]
        hashes=[]
        bodies=[]
        for k in (1,2):
            phase='build-'+str(k)
            stage=folder/phase
            need(not PERMITTED and local(snapshot,opts.zip_sha,ZIP_MAX)==blob,'source identity')
            need(environment() is reader and data['controls']==controls(),'changed environment')
            PERMITTED.extend(authorize(stage,impl))
            try:
                exe,receipt=impl.one(CP,snapshot,opts.zip_sha,ENTRY,stage)
                need(not PERMITTED and exe==stage/'dist/spanver.exe','unexpected build result')
            finally:
                PERMITTED.clear()
            phase='inspect-'+str(k)
            proof_hash=H(local(stage/'receipt.json'))
            checkpoint=emit(folder/('proof-'+str(k)+'.json'),dict(receipt=receipt,receipt_sha=proof_hash,step=k))
            raw,scan=attest_one(stage,data,files,reader,receipt)
            builds.append(dict(receipt=proof_hash,checkpoint=checkpoint))
            hashes.append(emit(folder/('inventory-'+str(k)+'.json'),scan))
            proofs.append(receipt)
            bodies.append(raw)
            scans.append(scan)
            print('Static archive',k,receipt['sha256'],len(raw),js(scan['counts']).decode(),flush=True)
        phase='reproducibility'
        same_pair(*bodies,*proofs,*scans)
        need(preflight(opts.expanded,opts.zip_sha,opts.receipt_sha)==(data,files,blob),'source changed')
        need(local(snapshot,opts.zip_sha,ZIP_MAX)==blob and environment() is reader,'changed toolchain')
        for i in (1,2):
            stage=folder/('build-'+str(i))
            need(local(stage/'dist/spanver.exe',proofs[0]['sha256'],EXE_MAX)==bodies[0],'final EXE changed')
            local(stage/'receipt.json',builds[i-1]['receipt'])
            local(folder/('inventory-'+str(i)+'.json'),hashes[i-1])
        phase='complete'
        result=report(opts.tag,data,input_sha,attempt,builds,hashes,proofs[0],scans[0])
        need(put(folder/EXE,bodies[0])==result['exe'],'copy changed')
        ensure_no_app()
        sha=emit(folder/'complete.json',result)
    except BaseException as error:
        digest_failed=failure(folder,phase,error)
        print('Incomplete',phase,'failed.json',digest_failed,flush=True)
        raise
    print('Complete',folder/EXE,result['exe'],result['exe_bytes'],'complete.json',sha,flush=True)
def check(opts):
    need(digest(opts.complete_sha),'external summary SHA')
    folder=clean(area(opts.tag),HERE,True)
    need(not (folder/'failed.json').exists(),'previous failure')
    reader=environment()
    result=strict(local(folder/'complete.json',opts.complete_sha))
    need(result['schema']=='N65.2.complete' and result['tag']==opts.tag,'summary identity')
    ref=strict(local(folder/'input.json',result['input']))
    attempt=strict(local(folder/'attempt.json',result['attempt']))
    need(attempt['tag']==opts.tag and attempt['zip']==result['zip'] and attempt['receipt']==result['zip_receipt'] and
         attempt['controller']==controls()['double65b.py'] and attempt['registration']==PINS['registration.json'],'attempt identity')
    data,files,blob=preflight(W/ref['source']['expanded'],result['zip'],result['zip_receipt'])
    need(ref==data and stamp(data)==result['admission'],'source or controls changed')
    need(local(folder/'inputs'/ARCHIVE,result['zip'],ZIP_MAX)==blob,'snapshot')
    need(len(result['builds'])==len(result['inventories'])==2,'build count')
    payloads=[]
    proofs=[]
    scans=[]
    for i in (1,2):
        stage=folder/('build-'+str(i))
        link=result['builds'][i-1]
        rec=strict(local(stage/'receipt.json',link['receipt']))
        snapshot=strict(local(folder/('proof-'+str(i)+'.json'),link['checkpoint']))
        need(snapshot==dict(receipt=rec,receipt_sha=link['receipt'],step=i) and rec['sha256']==result['exe'],'stored proof')
        body,scan=attest_one(stage,data,files,reader,rec)
        need(strict(local(folder/('inventory-'+str(i)+'.json'),result['inventories'][i-1]))==scan,'stored inventory mismatch')
        payloads.append(body)
        proofs.append(rec)
        scans.append(scan)
    same_pair(*payloads,*proofs,*scans)
    need(local(folder/EXE,result['exe'],EXE_MAX)==payloads[0],'delivered file')
    expected=report(opts.tag,data,result['input'],result['attempt'],result['builds'],result['inventories'],proofs[0],scans[0])
    need(js(expected)==js(result),'summary mismatch')
    ensure_no_app()
    print('Checked',opts.complete_sha,result['exe'],result['exe_bytes'],js(result['counts']).decode())
def main():
    parser=argparse.ArgumentParser(description=__doc__)
    actions=parser.add_subparsers(dest='action',required=True)
    for key in ('inspect','build'):
        p=actions.add_parser(key)
        p.add_argument('--expanded',required=True,type=Path)
        p.add_argument('--zip-sha',required=True)
        p.add_argument('--receipt-sha',required=True)
        if key=='build':
            p.add_argument('--tag',required=True)
            p.add_argument('--admission')
    p=actions.add_parser('check')
    p.add_argument('--tag',required=True)
    p.add_argument('--complete-sha',required=True)
    opts=parser.parse_args()
    sys.addaudithook(guard)
    if opts.action=='inspect':
        environment()
        data,files,blob=preflight(opts.expanded,opts.zip_sha,opts.receipt_sha)
        print(js(compact(data)).decode())
    elif opts.action=='check':check(opts)
    elif opts.action=='build':build(opts)
    ensure_no_app()
if __name__=='__main__':main()
