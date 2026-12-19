"""Materialise release sources without modifying any historical file."""
import argparse
import hashlib
import importlib.util
import shutil
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
RELEASE=ROOT/'delivery117812'

def stage(target,build=True,with_tests=True):
    target=Path(target).resolve()
    if target.exists() and any(target.iterdir()):
        raise ValueError('choose a new or empty release directory')
    target.mkdir(parents=True,exist_ok=True)
    for package in (['spanver','tools','tests'] if build else ['spanver']):
        if package=='tests' and not with_tests:
            continue
        for src in sorted((ROOT/package).rglob('*')):
            if not src.is_file() or src.is_symlink() or '__pycache__' in src.parts:
                continue
            if package=='tools' and src.suffix not in ('.py','.json'):
                continue
            rel=src.relative_to(ROOT)
            override=RELEASE/rel
            current=override if override.is_file() and src.name!='__init__.py' else src
            dest=target/rel
            dest.parent.mkdir(parents=True,exist_ok=True)
            if rel.as_posix() == 'spanver/__init__.py':
                # This historical standalone release used the one-line initializer at
                # c5f04bb, not the live package version or the in-tree namespace shim.
                dest.write_bytes(b'__version__ = "0.2.0"\n')
            else:
                shutil.copyfile(current,dest)
    if not build:
        return
    if with_tests:
        shutil.copytree(RELEASE,target/'delivery117812',ignore=shutil.ignore_patterns('__pycache__'))
        for name in ('pytest.ini','docs/protocol.md','data/freeze_evidence.json'):
            (target/name).parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(ROOT/name,target/name)
    shutil.copyfile(RELEASE/'package.sha256',target/'package.sha256')
    spec=importlib.util.spec_from_file_location('release_builder',target/'tools/build_package.py')
    builder=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(builder)
    package=builder.build(target/'artifacts')
    actual=hashlib.sha256(package.read_bytes()).hexdigest()
    expected=(RELEASE/'package.sha256').read_text('utf8').split()[0]
    if actual!=expected or package.read_bytes()!=(RELEASE/'artifacts'/package.name).read_bytes():
        raise ValueError('release ZIP differs from recorded SHA or archived binary')
    return actual

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--out',type=Path,default=ROOT/'out/release117812')
    print(stage(parser.parse_args().out))

if __name__=='__main__':
    main()
