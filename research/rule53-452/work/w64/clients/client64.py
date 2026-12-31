"""Run one sealed client exercise on F. See HANDOFF.md for exact invocations."""
import sys,os,argparse,datetime,traceback
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from static64 import *
import specimens64,session64,verify64
def benchmark_metadata():
    # No timing or scores here. Identity of the synthetic rehearsal only.
    zp=WORK/'runtime/xi-artifacts/XI-130/T3/standard/spanver-0.4.1.zip'
    xp=WORK/'runtime/technical-13-exe/build/dist/spanver.exe'
    assert sha(zp)=='b2bdffe2d86df694b4709ccd9cb58e8c82fe3aa5935c5fefe95038c6de8dbb88'
    assert sha(xp)=='d0c65b11855b9f8a9a05a107cfe2385817757d9f6a95cb7da9fd42e8102fb2d1'
    info=specimens_zip(zp)
    assert info['model']=='TECH-XI-130' and info['version']=='0.4.1'
    return dict(protocol_version=PROTOCOL,mode='rehearsal',model=info['model'],zip=sha(zp),exe=sha(xp),
                client_manifest=sha(HERE/'manifest.json'),utc=now())
def run():
    sys.addaudithook(session64.outbound)
    if sys.argv[1:]==['--seal-tools']:
        if not (HERE/'manifest.json').exists():
            manifest=generated_manifest()
            emit(HERE/'manifest.json',manifest)
        else:
            assert read(HERE/'manifest.json')==generated_manifest()
        print('clients manifest',sha(HERE/'manifest.json'),flush=True)
        if not (HERE/'rehearsal-lock.json').exists():emit(HERE/'rehearsal-lock.json',benchmark_metadata())
        print('rehearsal lock',sha(HERE/'rehearsal-lock.json'),flush=True)
        return
    parse=argparse.ArgumentParser(description='One local client check on synthetic inputs, with pre-registered hashes.')
    for name in ['zip','exe','lock']:parse.add_argument('--'+name,type=Path,required=True)
    parse.add_argument('--lock-sha',required=True,type=str)
    parse.add_argument('--rehearsal',help='Only for the engineering artifact. For example 01.')
    parse.add_argument('--preflight',action='store_true',help='Only check integrity, no product or browser startup.')
    args=parse.parse_args()
    exercise=args.rehearsal is not None
    if exercise:assert re.fullmatch(r'\d{2}',args.rehearsal)
    dest=HERE/('rehearsal'+args.rehearsal if exercise else 'confirmation')
    print('Verifying local tools and exhibits',now(),flush=True)
    identity=inspect(args.zip,args.exe,args.lock,args.lock_sha.lower(),exercise)
    print('Matched',identity['model'],identity['count'],identity['zip_bytes'],identity['exe_bytes'],now(),flush=True)
    if args.preflight:return
    assert not dest.exists(),'An earlier launch exists. Cannot overwrite it.'
    assert shutil.disk_usage(HERE).free>=1_500_000_000
    ensure_dir(dest)
    head=dict(utc=now(),protocol_version=PROTOCOL,synthetic_only=True,rehearsal=exercise,identity=identity,
         input_digest=read(HERE/'manifest.json')['inputs'],controller=sha(Path(__file__)),
         release_checked=True,roles=['synthetic-only'],official_measurements=False)
    locked=emit(dest/'start.json',head)
    try:
        assert put(dest/'client.zip',args.zip.read_bytes())==identity['zip']
        assert put(dest/'client.exe',args.exe.read_bytes())==identity['exe']
        extracted=specimens_zip(dest/'client.zip',dest/'package')
        assert all(identity[k]==v for k,v in extracted.items())
        inputs=ensure_dir(dest/'inputs')
        def store(key,buf):return put(inputs/key,buf)
        dataset=specimens64.descriptors(store)
        assert digest(dataset)==head['input_digest']
        emit(inputs/'spec.json',dataset)
        ensure_dir(dest/'progress')
        print('Beginning client checks',locked,now(),flush=True)
        first=session64.run(dest,identity)
        assert sha(args.lock)==identity['lock'] and sha(args.zip)==identity['zip'] and sha(args.exe)==identity['exe']
        assert sha(HERE/'manifest.json')==identity['manifest'] and sha(dest/'start.json')==locked
        assert {p:sha(HERE/p) for p in NAMES}==read(HERE/'manifest.json')['scripts']
        assert sha(dest/'client.zip')==identity['zip'] and sha(dest/'client.exe')==identity['exe']
        assert inventory(dest/'package')==identity['files']
        emit(dest/'execution.json',first)
        print('Recount',now(),flush=True)
        final=verify64.seal(dest)
        print('Client checks finished',final,sha(dest/'complete.json'),flush=True)
        if not final['all_comparable']:raise SystemExit(2)
    except Exception as failure:
        exc=session64.fail(failure)
        emit(dest/'incident.json',dict(utc=now(),start=locked,**exc))
        raise
if __name__=='__main__':run()
