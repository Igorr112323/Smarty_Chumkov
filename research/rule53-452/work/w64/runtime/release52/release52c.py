"""Local input control and explicitly separate phases for the R52 SpanVer 0.4.1 Windows release.

Use 'control' to inspect only existing technical evidence. No command evaluates a document.
"""
from pathlib import Path
import argparse,datetime,sys,os,json,re,traceback,copy
ROOT=Path(__file__).resolve().parent
HOME=ROOT.parent
sys.path[:0]=[str(ROOT),str(HOME)]
from budget128 import task_limits
from bundle64 import read,write,receipt,sha,shafile,emit,PACKED,VERSION,CAP,check
from bind52b import PLAN,FORM,prepare,verify,identity,numerical,anchors,FLAGS
import container52b as audit,native52 as pe,win52 as native
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def local(path):
    absolute=Path(path).absolute()
    target=absolute.resolve()
    if absolute!=target or ROOT not in target.parents or any(':' in p for p in target.relative_to(ROOT).parts):
        raise ValueError('Choose a local path under '+str(ROOT))
    return target
def save(path,value):
    write(path,receipt(value))
    return identity(path)
def reject(data,expected,method,reference):
    try:verify(data,expected,method,reference)
    except ValueError:return True
    raise AssertionError('Unapproved input accepted')
def verify_inputs(method,blob,digest):
    return verify(blob,digest,method)
def technical(out,job):
    """The audit reads existing packages and rechecks PEP 552. No ZIP, EXE or prediction is built."""
    case={}
    for method in FORM:
        value=prepare(method)
        destination=out/'inputs'/(method+'.json')
        info=save(destination,value)
        body=read(destination)
        fresh=verify_inputs(method,body,info['sha256'])
        assert fresh==value
        other=next(m for m in FORM if m!=method)
        rejected=dict(method=reject(body,info['sha256'],other,value),hash=reject(body,'0'*64,method,value))
        for key in ('weight','program','edits','legacy_edits','template29','template41','template43','plugin','resource','recipe','generation','zip','entry63','mode','placement','builder','flags','graph'):
            altered=copy.deepcopy(value)
            if key=='weight':altered['configuration']['active']='0'*64
            elif key=='program':altered['sources']['programs'][0]['sha256']='0'*64
            elif key in ('resource','zip','template29','template41','template43'):altered['engineering'][key]='0'*64
            elif key=='generation':altered[key]='R45'
            elif key=='builder':altered['environment']['tools'][0]['sha256']='0'*64
            elif key=='flags':altered['environment']['native_flags'].remove('spanver.plugin64')
            elif key=='graph':altered['engineering']['graph']='0'*64
            elif key=='recipe':altered['configuration']['recipe']=[-1]
            else:altered['configuration'][key]='0'*64
            data=receipt(altered)
            rejected[key]=reject(data,sha(data),method,value)
        assert len(rejected)==20 and all(rejected.values())
        folder,tests,meta=anchors(method)
        archive,files=audit.examine(folder,meta['zip'],method)
        assert native.validate(folder,meta['zip'])==meta
        expected=archive['predicted_native']
        assert archive['resource']['format']=='paired33' and archive['resource']['unsigned_words']==53902
        assert expected['paired_edits']['identical_recovery'] and expected['paired_edits']['source']==pe.F41
        assert expected['paired_edits']['predecessor']==pe.F29 and expected['legacy_sha']==pe.F29
        assert value['generation']=='R52'
        assert value['environment']['native_flags']==FLAGS
        assert FLAGS[10:12]==['--hidden-import','spanver.plugin64']
        assert expected['edits_owner']=='spanver.product'
        assert set(expected['mandatory'])=={'spanver.product','spanver.plugin64'}
        if method=='XGP-196':
            assert expected['imports']==[] and expected['entries']['spanver.product']['detector']
            assert not expected['entries']['spanver.plugin64']['detector']
        else:
            assert expected['entries']['spanver.plugin64']['detector']
        assert expected['source_only'] and not expected['executable_built'] and expected['edits_sha']==pe.F41
        assert expected['assets'][audit.MODEL]==meta['model_packed']
        assert expected['assets'][audit.ASSET]==meta['asset']['payload']
        assert expected['model_json']==meta['model_json']
        assert files['README.txt'].count(('TECH-'+method).encode())==1
        assert files['README.txt'].count('Демонстрационная сборка для инженерной проверки. Не оценивает качество.'.encode())==1
        assert files['README.txt'].count('Техническая сборка с F41.'.encode())==1
        # These two substitutions cover only documentation and public constants.
        # Validate shapes here without creating a release artifact.
        assert audit.guide(files['README.txt'],method).startswith(('SpanVer '+VERSION+' · '+method).encode())
        assert audit.named(files[audit.CODE],meta,meta)==files[audit.CODE]
        note=audit.windows(folder,meta['zip'],out,method)
        assert len(files)==note['files_ok']
        check_file=save(out/(method+'-existing.json'),dict(technical=archive,shell=note,rejected=rejected))
        case[method]=dict(input=info,existing_zip=archive['zip'],audit=check_file,unchanged=True,
            model_json=value['configuration']['model_json'],rejected=rejected,source_count={k:len(v) for k,v in value['sources'].items()})
        print('Verified existing technical archive',method,archive['count'],'input SHA-256',info['sha256'],flush=True)
    static=pe.rehearsal()
    assert sha(receipt(static))=='ff050669366e9caffe1fb4714691318c68bef97dc62dc30efcda8c6fd9848837'
    result=save(out/'T3-inventory.json',static)
    summary=dict(schema='release-control.2',generation='R52',utc=now(),plan=PLAN,methods=case,technical_exe=result,builder=native.require(),
        inventory_counts=static['counts'],release_built=False,executed=False,measured=False,accepted=False,job=job())
    return save(out/'summary.json',summary)
def stage_registration(out,method,pin_bytes,digest,operation):
    assert sha(pin_bytes)==digest
    write(out/'input.json',pin_bytes)
    save(out/'registered.json',dict(method=method,operation=operation,input_sha256=digest,plan=PLAN,
        script=identity(Path(__file__).resolve()),utc=now(),build_version=VERSION))
def build_zip(out,method,pin,blob,digest,job):
    stage_registration(out,method,blob,digest,'zip')
    attempts=[]
    for ix in (1,2):
        verify_inputs(method,blob,digest)
        raw,meta=audit.zip_attempt(method,pin)
        assert meta['zip']==sha(raw) and not meta['demo'] and meta['name']==method
        assert meta['model_json']==pin['configuration']['model_json']
        attempts.append((raw,meta))
        deliver=out/('build-'+str(ix))
        save(out/('attempt-'+str(ix)+'.json'),dict(sha256=sha(raw),bytes=len(raw),meta=sha(receipt(meta))))
        if ix==2:
            same=attempts[0][0]==raw and receipt(attempts[0][1])==receipt(meta)
            if not same:
                for j,(data,details) in enumerate(attempts,1):
                    folder=out/('different-'+str(j))
                    write(folder/PACKED,data)
                    save(folder/'receipt.json',dict(details,identical_rebuild=False))
                raise ValueError('ZIP bytes or deterministic metadata differed')
    expected=sha(attempts[0][0])
    proofs=[]
    for ix,(raw,meta) in enumerate(attempts,1):
        tag='build-'+str(ix)
        folder=out/tag
        marked=dict(meta,identical_rebuild=True)
        emit(folder,raw,marked)
        assert native.validate(folder,expected)==json.loads(receipt(marked))
        record,_=audit.examine(folder,expected,method,pin)
        shell=audit.windows(folder,expected,out,tag)
        inv=save(folder/'inventory.json',record)
        proofs.append(dict(zip=record['zip'],receipt=record['receipt'],manifest=record['manifest'],inventory=inv,
             shell=shell,streams=identity(out/(tag+'-streams.json'))))
    verify_inputs(method,blob,digest)
    assert proofs[0]['receipt']['sha256']==proofs[1]['receipt']['sha256']
    assert len(raw)<=CAP and all(x['zip']['sha256']==expected for x in proofs)
    final=dict(schema='release-zip.2',generation='R52',utc=now(),method=method,input_sha256=digest,version=VERSION,
        zip=expected,bytes=len(raw),limit=CAP,zip_pass=True,identical_rebuild=True,identical_metadata=True,
        copies=proofs,manifest=meta['manifest'],product=meta['product'],model_json=meta['model_json'],
        model_packed=meta['model_packed'],asset=meta['asset']['payload'],theta=meta['theta'],web=meta['web'],
        accepted=False,executed=False,measured=False,job=job())
    print('ZIP SHA-256',expected,'bytes',len(raw),flush=True)
    return save(out/'summary.json',final)
def trust_zip(root,method,pin,digest,expected):
    if not re.fullmatch('[0-9a-f]{64}',expected):raise ValueError('External trusted ZIP SHA-256 required')
    summary=json.loads(read(root/'summary.json'))
    assert summary['generation']=='R52' and summary['schema']=='release-zip.2' and summary['method']==method and summary['version']==VERSION
    assert summary['input_sha256']==digest==shafile(root/'input.json')
    assert summary['zip']==expected and summary['zip_pass'] and summary['bytes']<=CAP
    assert summary['identical_rebuild'] and summary['identical_metadata'] and len(summary['copies'])==2
    assert summary['model_json']==pin['configuration']['model_json']
    for ix,copy_info in enumerate(summary['copies'],1):
        tag='build-'+str(ix)
        folder=root/tag
        assert shafile(folder/PACKED)==expected
        meta=native.validate(folder,expected)
        assert not meta['demo'] and meta['name']==method
        record,files=audit.examine(folder,expected,method,pin)
        assert copy_info['zip']==record['zip'] and copy_info['receipt']==record['receipt']
        assert copy_info['inventory']==identity(folder/'inventory.json')
        assert read(folder/'inventory.json')==receipt(record)
        assert summary['manifest']==record['manifest']==copy_info['manifest']
        assert copy_info['streams']==identity(root/(tag+'-streams.json'))
        shell=json.loads(read(root/(tag+'-streams.json')))
        assert shell==copy_info['shell'] and shell['success'] and shell['files_ok']==len(files)
        assert all(read(root/'streams'/tag/k)==v for k,v in files.items())
    assert read(root/'build-1'/PACKED)==read(root/'build-2'/PACKED)
    assert read(root/'build-1/receipt.json')==read(root/'build-2/receipt.json')
    return files
def build_exe(out,method,pin,blob,digest,root,expected,job):
    stage_registration(out,method,blob,digest,'exe')
    files=trust_zip(root,method,pin,digest,expected)
    save(out/'source.json',dict(summary=identity(root/'summary.json'),trusted_zip=expected))
    area=out/'native'
    result=native.build(root/'build-1',expected,area)
    # win52.build writes the SHA in each of its signed-by-digest receipts.
    assert 'manifest' not in result
    assert expected=='f95dfa624be8dab5b98bcaeaf7aab2606c91d5a4e8219be35230187fa1bc647b' and shafile(root/'summary.json')=='f9a6ad2dbbf24268dd56d276acfac7867211f66f59553e912db1de5479f356e1'
    assert digest=='e53b9ca796285de35d77c8033d8862aaa5c9dfdc1376ce8d4b25a3762181c8a8'
    manifest=sha(files['SHA256SUMS.txt'])
    assert manifest==json.loads(read(root/'summary.json'))['manifest']=='5a02a2a830971b2eb907c18d1e837bec56de63b520189b0a647a513a5a90e651'
    assert json.loads(read(area/'result.json'))==result
    for idx in (1,2):
        orig=area/('build-'+str(idx))/'receipt.json'
        assert shafile(orig)==result['builds'][idx-1]
        assert json.loads(read(orig))['manifest']==manifest
    assert result['exe']==result['second']=='05aa7d82ce1240e116d8962e99e1b047fe4227c434ded730d33452c4a00ee349'
    assert all(read(area/'spanver-0.4.1.exe')==read(ROOT/'release-exe-xgp/native'/('build-'+str(j))/'dist/spanver.exe') for j in (1,2))
    result=dict(result,manifest=manifest)
    assert result['zip']==expected and result['manifest']==sha(files['SHA256SUMS.txt'])
    assert result['name']==method and result['version']==VERSION and not result['verified_execution']
    assert result['versions']==['3.10.11','6.11.1','80.10.2','2026.11']
    proofs=[]
    inventories=[]
    for ix in (1,2):
        tag='build-'+str(ix)
        stage=area/tag
        record=stage/'receipt.json'
        source=json.loads(read(record))
        exe=stage/'dist/spanver.exe'
        assert shafile(record)==result['builds'][ix-1]
        assert source['flags']==FLAGS and source['versions']==result['versions'] and source['source_date_epoch']==1798243200
        assert source['python_exe']==result['python']==shafile(pe.CP310)
        assert source['entry']==native.ENTRY_HASH==shafile(stage/'exe_entry.py')
        assert source['builder']==native.BUILDER_HASH and source['log']==shafile(stage/'pyinstaller.log')
        assert source['zip']==expected and source['manifest']==result['manifest']
        assert all(read(stage/'src'/name)==body for name,body in files.items())
        wanted=result['exe' if ix==1 else 'second']
        assert source['sha256']==wanted and source['bytes']==exe.stat().st_size
        stat=pe.inventory(exe,wanted,files,method)
        inventories.append(stat)
        inventory=save(out/(tag+'-inventory.json'),stat)
        proofs.append(dict(exe=identity(exe),inventory=inventory,receipt=identity(record),log=identity(stage/'pyinstaller.log'),
            counts=stat['counts']))
    verify_inputs(method,blob,digest)
    assert result['identical_rebuild'] and inventories[0]==inventories[1]
    assert read(area/'build-1/dist/spanver.exe')==read(area/'build-2/dist/spanver.exe')==read(area/'spanver-0.4.1.exe')
    assert result['exe_pass'] and result['zip_pass'] and max(c['exe']['bytes'] for c in proofs)<=native.CAP
    final=dict(schema='release-exe.2',generation='R52',utc=now(),method=method,input_sha256=digest,version=VERSION,
        zip=expected,manifest=result['manifest'],exe=result['exe'],bytes=result['exe_bytes'],limit=native.CAP,
        copies=proofs,exe_pass=True,identical_rebuild=True,identical_inventory=True,versions=result['versions'],
        executable=identity(area/'spanver-0.4.1.exe'),native_receipt=identity(area/'result.json'),
        executed=False,accepted=False,measured=False,job=job())
    print('EXE SHA-256',result['exe'],'bytes',result['exe_bytes'],flush=True)
    return save(out/'summary.json',final)
def main():
    if not (__debug__ and sys.flags.isolated and sys.flags.no_site and sys.flags.dont_write_bytecode):
        raise RuntimeError('Use the pinned CPython without -O and with -I -B -S -X utf8')
    if ROOT!=Path('F:/Smarty_Chumkov_work/work/w64/runtime/release52'):raise ValueError('Unexpected workspace')
    parser=argparse.ArgumentParser(description=__doc__)
    phases=parser.add_subparsers(dest='action',required=True)
    for action in ('control','check','zip','exe'):
        entry=phases.add_parser(action)
        if action!='control':
            entry.add_argument('--method',choices=sorted(FORM),required=True)
            entry.add_argument('--input',type=Path,required=True)
            entry.add_argument('--sha256',required=True,help='Trusted release-input.2 digest')
        if action!='check':entry.add_argument('--out',required=True,type=Path)
        if action=='exe':
            entry.add_argument('--zip-dir',type=Path,required=True)
            entry.add_argument('--zip-sha256',required=True,help='Previously approved ZIP digest')
    args=parser.parse_args()
    assert args.action=='exe' and args.method=='XGP-196'
    assert local(args.out)==ROOT/'release-exe-xgpb' and local(args.zip_dir)==ROOT/'release-zip-xgp'
    assert shafile(ROOT/'release52b.py')=='adaeff51f2254e413a2ff3137d232568fa0aa6084513f777cf5787c19831dd0e'
    assert shafile(ROOT/'repair52c.md')=='10f0045612b7cf036a16ad462f57d82ddf77331fd0e27b27344958107fb2e8d0'
    job=task_limits()
    check()
    if args.action!='control':
        source=local(args.input)
        if source.parent.name!='inputs' or source.name!=args.method+'.json':raise ValueError('Not a bound release input')
        data=read(source)
        pin=verify_inputs(args.method,data,args.sha256)
        if args.action=='check':
            print('Input unchanged',args.method,args.sha256,pin['configuration']['model_json'])
            return 0
    out=local(args.out)
    out.mkdir(parents=True,exist_ok=False)
    try:
        if args.action=='control':
            result=technical(out,job)
        elif args.action=='zip':
            result=build_zip(out,args.method,pin,data,args.sha256,job)
        elif args.action=='exe':
            result=build_exe(out,args.method,pin,data,args.sha256,local(args.zip_dir),args.zip_sha256,job)
        else:raise AssertionError('Unexpected phase')
        print('Summary',result)
        return 0
    except Exception:
        save(out/'failure.json',dict(action=args.action,utc=now(),error=traceback.format_exc(),job=job()))
        raise
if __name__=='__main__':raise SystemExit(main())
