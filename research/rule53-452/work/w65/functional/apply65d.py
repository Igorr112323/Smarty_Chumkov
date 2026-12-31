"""Apply an independently frozen, approved D65 package once. No package or generator import at startup."""
from __future__ import annotations

import argparse
from contextlib import redirect_stderr, redirect_stdout
from datetime import datetime, timezone
from io import StringIO
import os
from pathlib import Path, PurePosixPath
import platform
import stat
import struct
import subprocess
import sys
from types import ModuleType
import zlib

HERE = Path(__file__).resolve().parent
if __name__=='__main__':
    sys.path.insert(0,str(HERE))
import kernel65d as k

ROOT = Path('F:/Smarty_Chumkov_work')
W = ROOT/'work/w65'
WORKER = W/'shipchild65.py'
GENERATOR = W/'diagnostics/generate65.py'
REG = 'edf23f8898e371e6dbb0c90c1510af32fa4cf3b2bb873de338d6190a781da2ef'
WORKER_SHA = 'ea5d61cabcbdbde2fff80ba8c3805084a5595528a4a9b6f4cc57e1f22eb12cfe'
CONTROL_FILES = {'kernel65.py','apply65.py','check_functional65.py'}
RESERVED = ('start.json','result.json','internal-groups.json','failed.json')
_PURE = False
_LAUNCH = None


def now():
    return datetime.now(timezone.utc)


def clock():
    return now().isoformat()


def no_product():
    k.need(not any(m=='spanver' or m.startswith('spanver.') for m in sys.modules),'controller.product_import')


def safe(path, folder=False, executable=False):
    base = Path('F:/') if executable else ROOT
    k.need(path.is_absolute() and path.is_relative_to(base) and
           all(x not in ('.','..') and not x.endswith(('.',' ')) and ':' not in x
               for x in path.relative_to(base).parts),'path.root')
    cursor = base
    checks = [base]
    for part in path.relative_to(base).parts:
        cursor = cursor/part
        checks.append(cursor)
    for item in checks:
        s = item.lstat()
        k.need(not s.st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT,'path.reparse')
        if item!=path or folder:
            k.need(stat.S_ISDIR(s.st_mode),'path.directory')
        else:
            k.need(stat.S_ISREG(s.st_mode) and (executable or s.st_nlink==1),'path.file')
    k.need(path.resolve(strict=True)==path,'path.resolve')
    return path


def read(path, expected=None, cap=16_000_000, executable=False):
    safe(path,executable=executable)
    before = path.stat()
    k.need(0<=before.st_size<=cap,'file.size')
    data = path.read_bytes()
    after = path.stat()
    k.need(before.st_size==len(data)==after.st_size and before.st_mtime_ns==after.st_mtime_ns,'file.changed')
    if expected is not None:
        k.need(k.is_sha(expected) and k.sha(data)==expected,'file.hash')
    return data


def exclusive(name, data):
    k.need(name in RESERVED,'output.name')
    safe(HERE,folder=True)
    path = HERE/name
    fd = os.open(path,os.O_CREAT|os.O_EXCL|os.O_WRONLY|getattr(os,'O_BINARY',0),0o600)
    with os.fdopen(fd,'wb') as stream:
        k.need(stream.write(data)==len(data),'output.length')
        stream.flush()
        os.fsync(stream.fileno())
    k.need(read(path)==data,'output.check')
    return k.sha(data)


def offline(event,args):
    if event.startswith('socket.') or event in ('os.exec','os.spawn','os.system','os.startfile',
                        'os.remove','os.rmdir','os.rename','os.mkdir','os.link','os.symlink'):
        raise k.Block('offline')
    if event=='subprocess.Popen':
        k.need(_LAUNCH is not None and not _PURE and Path(args[0])==_LAUNCH,'process.guard')
    if event=='open' and _PURE:
        path,_,flags = args
        k.need(not flags & (os.O_TRUNC|os.O_CREAT|os.O_WRONLY|os.O_RDWR|os.O_APPEND),'generator.write')
        if isinstance(path,(bytes,str)):
            candidate = Path(os.fsdecode(path))
            # Only standard-library imports while the already-verified generator executes.
            k.need(candidate.is_absolute() and candidate.is_relative_to(Path(sys.base_prefix)) and
                   candidate.suffix.lower() in ('.py','.pyc','.pyd','.zip'),'generator.io')


def environment():
    k.need(os.name=='nt' and __debug__ and platform.python_implementation()=='CPython' and
           platform.python_version()==k.VERSIONS[1] and struct.calcsize('P')==8 and sys.flags.no_site and
           sys.flags.isolated and sys.flags.dont_write_bytecode and sys.flags.utf8_mode,'controller.environment')
    k.need(HERE==W/'functional' and safe(HERE,True)==Path.cwd() and
           Path(k.__file__).resolve()==HERE/'kernel65d.py','controller.directory')
    for name in ('TMP','TEMP','TMPDIR','XDG_CACHE_HOME','PYTHONPYCACHEPREFIX','APPDATA','LOCALAPPDATA'):
        k.need(Path(os.environ[name])==HERE,'controller.temporary')
    k.need(not os.environ.get('PYTHONPATH'),'controller.search')
    no_product()


def control(frozen):
    record = k.strict(read(HERE/'controller.json',frozen['controller_sha256'],64_000))
    k.need(record['schema']=='D65-controller-v1' and record['registration_sha256']==REG and
           set(record['files'])==CONTROL_FILES and k.stamp(record['utc'])<=k.stamp(frozen['utc']),'controller.pin')
    for name in sorted(CONTROL_FILES):
        read(HERE/name,record['files'][name])
    reg = k.strict(read(HERE/'registration.json',REG,64_000))
    read(HERE/'plan.md',reg['plan'])
    metadata = None
    # The pre-implementation registration is pinned above and contains only the twelve authorized inputs.
    k.need(len(reg['pins'])==12 and reg['pins']['work/w65/shipchild65.py']==WORKER_SHA,'registration.inputs')
    for name,pin in reg['pins'].items():
        raw = read(ROOT/name,pin)
        if name=='work/w65/diagnostics/complete.json':
            metadata = k.strict(raw)
    k.need(metadata is not None and metadata['equal'] is True and metadata['expected_rows']==128 and
           metadata['expected_gold']==72 and metadata['product_executed'] is False and
           metadata['rows_saved'] is False and k.is_sha(metadata['generator_sha256']) and
           k.is_sha(metadata['rows_sha256']),'generator.registration')
    return metadata


def confirm_tree(app,files):
    safe(app,folder=True)
    parents = {str(parent) for name in files for parent in PurePosixPath(name).parents}
    todo = [app]
    found = set()
    while todo:
        directory = todo.pop()
        for leaf in directory.iterdir():
            attrs = leaf.lstat()
            k.need(not attrs.st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT,'tree.reparse')
            name = leaf.relative_to(app).as_posix()
            if stat.S_ISDIR(attrs.st_mode):
                k.need(name in parents,'tree.unexpected_folder')
                todo.append(leaf)
            else:
                k.need(name in files and name not in found,'tree.unlisted')
                k.need(read(leaf,cap=len(files[name]))==files[name],'tree.bytes')
                found.add(name)
    k.need(found==set(files),'tree.incomplete')


def authenticate(manifest_hash):
    environment()
    frozen = k.manifest(read(HERE/'frozen.json',manifest_hash,64_000),manifest_hash,now())
    metadata = control(frozen)
    executables = dict(zip(k.VERSIONS,(Path(os.environ['PY10']),Path(sys.executable)),strict=True))
    for version,exe in executables.items():
        k.need(exe.suffix.lower()=='.exe','interpreter.name')
        read(exe,frozen['python_sha256'][version],cap=64_000_000,executable=True)
    box = safe(W/frozen['box'],folder=True)
    paths = box/'expanded'
    rt = read(box/'receipt.json',frozen['receipt_sha256'],128_000)
    lookup = read(box/'members.json',k.strict(rt)['members'],256_000)
    archive = read(box/k.ARCHIVE,frozen['zip_sha256'],k.LIMIT)
    receipt,index,files = k.inspect_bundle(frozen,rt,lookup,archive)
    confirm_tree(paths,files)
    return frozen,metadata,executables,paths,receipt,index


def generate(metadata, started, manifest_hash):
    """Read the generator only after the authenticated, exclusive start record exists."""
    global _PURE
    proof = k.strict(read(HERE/'start.json',started))
    k.need(proof['one_shot'] is True and proof['manifest_sha256']==manifest_hash,'generator.start')
    code = read(GENERATOR,metadata['generator_sha256'])
    module = ModuleType('_d65_verified')
    module.__file__ = str(GENERATOR)
    module.__package__ = ''
    output,errors = StringIO(),StringIO()
    k.need(module.__name__ not in sys.modules,'generator.import')
    sys.modules[module.__name__] = module
    try:
        _PURE = True
        with redirect_stdout(output),redirect_stderr(errors):
            exec(compile(code,str(GENERATOR),'exec',dont_inherit=True),module.__dict__)
            rows = list(module.pairs())
    finally:
        _PURE = False
        sys.modules.pop(module.__name__,None)
    k.need(not output.getvalue() and not errors.getvalue(),'generator.console')
    no_product()
    return rows,k.projected(rows,metadata['rows_sha256'])


def child(version, auth, items, packet):
    global _LAUNCH
    frozen,_,executables,expanded,receipt,index = auth
    k.need(len(items)==128 and all(type(row) is list and len(row)==2 and
           all(type(s) is str for s in row) for row in items),'controller.projection')
    exe = executables[version]
    cmd = [str(exe),'-B','-I','-S','-X','utf8',str(WORKER),receipt['manifest'],
           receipt['recipe']['fast'],frozen['method']]
    _LAUNCH = exe
    try:
        finished = subprocess.run(cmd,executable=str(exe),cwd=expanded,input=packet,capture_output=True,
                                  timeout=1800,shell=False,check=False)
    finally:
        _LAUNCH = None
    return k.unpack(finished.returncode,finished.stderr,finished.stdout,version,frozen,receipt,index,items)


def report(auth, manifest_hash, started, abi, totals):
    frozen,metadata,_,_,receipt,_ = auth
    return dict(schema='D65-report-v1',status='diagnostic_complete',contractual_acceptance=None,
                released=False,synthetic=True,mode='compact',method=frozen['method'],fold='full',
                controller=frozen['controller_sha256'],worker=WORKER_SHA,start=started,utc=clock(),
                manifest_sha256=manifest_hash,decision_sha256=frozen['decision_sha256'],
                zip_sha256=frozen['zip_sha256'],receipt_sha256=frozen['receipt_sha256'],
                members_sha256=receipt['members'],archive_index_sha256=receipt['manifest'],
                verify_source_sha256=receipt['code'],rule_source_sha256=receipt['active_config'],
                fast_sha256=receipt['recipe']['fast'],python_sha256=frozen['python_sha256'],
                generator_sha256=metadata['generator_sha256'],stream_sha256=metadata['rows_sha256'],
                calls_per_interpreter=128,unique_presentations=128,contrasts=64,reference_spans=72,
                child_exit_zero=True,child_stderr_empty=True,abi=abi,aggregates=totals)


def run(authorized, manifest_hash):
    k.need(authorized is True and k.is_sha(manifest_hash),'authorization')
    environment()
    sys.addaudithook(offline)
    k.need(not any(os.path.lexists(HERE/name) for name in RESERVED),'already_started')
    auth = authenticate(manifest_hash)
    frozen,metadata,_,_,_,_ = auth
    begin = dict(schema='D65-start-v1',utc=clock(),manifest_sha256=manifest_hash,
                 decision_sha256=frozen['decision_sha256'],controller_sha256=frozen['controller_sha256'],
                 zip_sha256=frozen['zip_sha256'],receipt_sha256=frozen['receipt_sha256'],
                 method=frozen['method'],versions=k.VERSIONS,one_shot=True)
    started = exclusive('start.json',k.encode(begin))
    stage = 'generator'
    try:
        rows,items = generate(metadata,started,manifest_hash)
        packet = zlib.compress(k.dump(items),2)
        outputs = []
        for version in k.VERSIONS:
            stage = 'authenticate-'+version
            k.need(authenticate(manifest_hash)==auth,'inputs.changed')
            read(HERE/'start.json',started)
            stage = 'child-'+version
            outputs.append(child(version,auth,items,packet))
        stage = 'compare'
        k.need(authenticate(manifest_hash)==auth,'inputs.changed')
        read(GENERATOR,metadata['generator_sha256'])
        read(HERE/'start.json',started)
        abi = k.compare(*outputs)
        measured,summary = k.totals(rows,outputs[0])
        k.need((measured,summary)==k.totals(rows,outputs[1]),'abi.aggregates')
        stage = 'finish'
        data = k.encode(report(auth,manifest_hash,started,abi,measured))
        internal = dict(schema='D65-internal-v1',local_only=True,publish=False,report_sha256=k.sha(data),
                        min_contrasts=8,min_cell=3,groups=k.private_table(summary))
        exclusive('internal-groups.json',k.encode(internal))
        return exclusive('result.json',data)
    except BaseException as exc:
        code = str(exc) if type(exc) is k.Block else 'internal'
        exclusive('failed.json',k.encode(dict(utc=clock(),stage=stage,start=started,code=code,repeat=False)))
        raise k.Block('stopped_after_start') from None


def main():
    p = argparse.ArgumentParser(description='One authorized D65 diagnostic after freeze.',allow_abbrev=False)
    p.add_argument('--frozen',action='store_true',required=True)
    p.add_argument('--manifest-sha',required=True,help='Approved SHA-256 of functional/frozen.json')
    args = p.parse_args()
    signature = run(args.frozen,args.manifest_sha.lower())
    print(signature,'result.json',sep='  ')


if __name__=='__main__':
    try:
        main()
    except Exception as exc:
        print('D65 blocked',str(exc) if type(exc) is k.Block else 'internal',file=sys.stderr)
        raise SystemExit(2)
