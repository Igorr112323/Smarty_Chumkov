"""MX65 future caller. One explicit product archive, one in-process verification session."""
import argparse
from contextlib import redirect_stderr, redirect_stdout
import hashlib
import io
import json
import os
from pathlib import Path, PureWindowsPath
import platform
import re
import stat
import sys
import tempfile
import zipfile

HERE = Path(__file__).resolve().parent
if __name__=='__main__':
    sys.path.insert(0,str(HERE))
import mix65 as m
from reference65 import REGISTRATION, sha, verify_local

CAP = 128*1024**2


def safe_path(value):
    path = Path(value)
    if not path.is_absolute():
        path = HERE/path
    m.require(path.drive.upper()=='F:' and '..' not in path.parts and
              path.suffix.lower()=='.zip' and not path.is_symlink() and
              path.resolve(strict=True)==path and path.is_file(),'local_zip_required')
    return path


def safe_member(info):
    name = info.filename
    m.require(info.orig_filename==name and name.isascii() and not info.flag_bits & 1 and
              re.fullmatch(r'[a-zA-Z0-9_./-]+',name) and not stat.S_ISLNK(info.external_attr>>16),
              'zip_member')
    parts = name.removesuffix('/').split('/')
    m.require(all(p and p not in ('.','..') and p==p.rstrip('.') and
                  not PureWindowsPath(p).is_reserved() for p in parts),'zip_path')
    m.require(not any(p.lower() in ('train','val','test','splits','dataset','datasets','held','m7')
                      or p.lower().endswith(('.csv','.jsonl','.parquet','.tsv')) for p in parts),
              'product_only')
    return parts


def contents(package, expected):
    """Check the signed-off archive digest before parsing any archive entry."""
    m.require(type(expected) is str and re.fullmatch('[0-9a-fA-F]{64}',expected) and
              len(package)<CAP and sha(package)==expected.lower(),'package_hash')
    with zipfile.ZipFile(io.BytesIO(package)) as z:
        members=z.infolist()
        m.require(1<=len(members)<2000 and sum(x.file_size for x in members)<CAP,'zip_limits')
        names = [(i,safe_member(i)) for i in members]
        roots = [p[:-2] for i,p in names if p[-2:]==['spanver','product.py'] and not i.is_dir()]
        m.require(len(roots)==1,'product_root')
        root=roots[0]
        paths={}
        for member, p in names:
            if member.is_dir() and p==root[:len(p)]:
                continue
            m.require(p[:len(root)]==root,'mixed_archive')
            path='/'.join(p[len(root):])
            m.require(path.startswith('spanver/') or (path=='spanver' and member.is_dir())
                      or path in {'README.txt','SHA256SUMS.txt','README.md','LICENSE','LICENSE.txt'},
                      'unexpected_zip_file')
            if not member.is_dir():
                m.require(path not in paths,'duplicate_path')
                paths[path]=member
        m.require(len(set(k.casefold() for k in paths))==len(paths),'duplicate_lower')
        m.require({'spanver/__init__.py','spanver/product.py','spanver/share_calibration.json',
                   'spanver/share_calibration.py'}<=set(paths),'missing_package_component')
        payload={k:z.read(v) for k,v in paths.items()}
    if 'SHA256SUMS.txt' in payload:
        expected_hashes={}
        for row in payload['SHA256SUMS.txt'].decode('ascii').splitlines():
            h,k=row.split('  ',1)
            m.require(k not in expected_hashes,'manifest_duplicate')
            expected_hashes[k]=h.lower()
        m.require(expected_hashes=={k:sha(v) for k,v in payload.items() if k!='SHA256SUMS.txt'},
                  'manifest_mismatch')
    return payload


def guard(event, args):
    if event.startswith('socket.') or event in ('os.system','os.spawn','os.exec','subprocess.Popen'):
        raise m.CheckFailure('offline_session')


def archive_measure(zip_path,zip_sha,prepared):
    """Dedicated isolated CPython process only. No corpus lookup or package install."""
    m.require(__debug__ and sys.flags.isolated and sys.flags.no_site and sys.flags.dont_write_bytecode and
              platform.python_version() in ('3.10.11','3.12.14') and
              platform.python_implementation()=='CPython' and HERE.drive.upper()=='F:' and
              HERE==Path.cwd(),'execution_context')
    verify_local()
    m.require(not any(n=='spanver' or n.startswith('spanver.') for n in sys.modules),'product_preloaded')
    path=safe_path(zip_path)
    m.require(0<path.stat().st_size<CAP,'zip_size')
    payload=contents(path.read_bytes(),zip_sha)
    product_id=dict(archive_sha256=zip_sha.lower(),manifest_checked='SHA256SUMS.txt' in payload,
                    product_sha256=sha(payload['spanver/product.py']),
                    estimator_sha256=sha(payload['spanver/share_calibration.py']),
                    curve_sha256=sha(payload['spanver/share_calibration.json']))
    sys.addaudithook(guard)
    with tempfile.TemporaryDirectory(dir=HERE,prefix='isolated-') as temporary:
        app=Path(temporary).resolve()
        m.require(app.parent==HERE,'extraction_root')
        for name,data in payload.items():
            target=app/name
            m.require(target.resolve()==target and app in target.parents,'extraction_path')
            target.parent.mkdir(exist_ok=True,parents=True)
            with target.open('xb') as f:
                f.write(data)
            m.require(sha(target.read_bytes())==sha(data),'extraction_hash')
        previous=list(sys.path)
        sys.path.insert(0,str(app))
        try:
            with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
                from spanver import product
                m.require(Path(product.__file__).resolve()==app/'spanver/product.py','product_location')
                result=m.measure(product.verify,prepared)
            for name,mod in tuple(sys.modules.items()):
                if name=='spanver' or name.startswith('spanver.'):
                    m.require(app in Path(mod.__file__).resolve().parents,'module_origin')
        finally:
            sys.path[:]=previous
    return dict(product=product_id,python=platform.python_version(),registration_sha256=sha(REGISTRATION.read_bytes()),
                official_m8=False,predictor='spanver.product.verify(compact)',
                external_rule53_applied=False,results=result,
                result_sha256=sha(encode(result)))


def encode(data):
    return (json.dumps(data,ensure_ascii=False,sort_keys=True,allow_nan=False,separators=(',',':'))+'\n').encode()


def caller_lists(zip_path,zip_sha,train_rows,validation_rows,*,document_keys,pair_key,authorized=False):
    """Optional explicit in-memory API. Never obtains rows or authorizes access itself."""
    prepared=m.from_authorized_lists(train_rows,validation_rows,document_keys=document_keys,
                                     pair_key=pair_key,authorized=authorized)
    return archive_measure(zip_path,zip_sha,prepared)


def main():
    parser=argparse.ArgumentParser(description='MX65 fictional mixture diagnostics after product freeze')
    parser.add_argument('--zip',required=True)
    parser.add_argument('--zip-sha',required=True)
    parser.add_argument('--out',help='New JSON filename under mixcheck. Otherwise emit only aggregate JSON.')
    args=parser.parse_args()
    out=None
    if args.out is not None:
        m.require(re.fullmatch(r'[A-Za-z0-9_-]+\.json',args.out) and
                  not PureWindowsPath(args.out).is_reserved(),'output_filename')
        out=HERE/args.out
        m.require(not out.exists() and out.resolve()==out,'output_exists')
    verify_local()
    report=archive_measure(args.zip,args.zip_sha,m.fictional())
    payload=encode(report)
    if out is None:
        sys.stdout.buffer.write(payload)
    else:
        with out.open('xb') as f:
            f.write(payload)
        print(out.name,sha(payload))


if __name__=='__main__':
    try:
        main()
    except Exception as exc:
        print('MX65 blocked:',str(exc) if type(exc) is m.CheckFailure else type(exc).__name__,file=sys.stderr)
        sys.exit(2)
