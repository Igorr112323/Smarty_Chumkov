"""One authorized rehearsal build. Fixed, previously validated XI-130 T3 bytes only."""
from pathlib import Path
import sys,json,datetime,importlib.util,hashlib
HOME=Path(__file__).resolve().parent
sys.path.insert(0,str(HOME))
from budget128 import task_limits
ZIP='b2bdffe2d86df694b4709ccd9cb58e8c82fe3aa5935c5fefe95038c6de8dbb88'
REC='1334aec78b9bc29a9dcd0bb0e0f710cfa2c1ca61e371d0e66cfb7e94d1b20ad7'
EXE='522139befa7c502c24f74f29d123bacdafd792d38a73ae6a4cb38260d8af080b'
PY='3cce33d75d6fdae4e004d0bdf149320b3147482a9caf370079dcb9c191a1b260'
PLAN='85b09defbff51a8639e5700b1546ed38891200c60fe77f4836dda0bddf164d9c'
AREA=HOME/'xi-artifacts/XI-130/T3/standard'
OUT=HOME/'technical-13-exe'
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def main():
    if not __debug__:raise RuntimeError('Require assertions')
    assert sys.flags.isolated and sys.flags.dont_write_bytecode and not OUT.exists()
    cap=task_limits()
    assert hashlib.sha256((HOME/'compactexe64.py').read_bytes()).hexdigest()==EXE
    import compactexe64 as c
    pkg=c.pkg
    assert pkg.shafile(HOME/'plan-exe.md')==PLAN
    assert pkg.shafile(AREA/'receipt.json')==REC
    assert pkg.shafile(pkg.CP310)==PY and Path(sys.executable).resolve()==pkg.CP310.resolve()
    r=c.validate(AREA,ZIP)
    assert r['demo'] and r['name']=='TECH-XI-130' and r['zip_bytes']==549365 and r['zip_pass']
    assert r['link']['mode']=='T3'
    assert json.loads(pkg.read(HOME/'technical-11-xi/complete.json'))['errors']==[]
    spec=importlib.util.spec_from_file_location('nativebuild63',c.BUILDER)
    native=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(native)
    assert native.ENTRY_SHA==c.ENTRY_HASH
    pkg.write(OUT/'registration.json',pkg.receipt(dict(utc=now(),zip=ZIP,receipt=REC,python=PY,
        plan=PLAN,validator=EXE,builder=c.BUILDER_HASH,entry=c.ENTRY_HASH,job=cap(),
        wrapper=pkg.shafile(Path(__file__)),demonstration_only=True,run=False)))
    print('Registered',ZIP,cap(),flush=True)
    exe,row=native.one(pkg.CP310,AREA/pkg.PACKED,ZIP,c.ENTRY,OUT/'build')
    assert pkg.shafile(exe)==row['sha256'] and row['zip']==ZIP and row['manifest']==r['manifest']
    assert pkg.shafile(AREA/'receipt.json')==REC
    assert row['entry']==c.ENTRY_HASH and row['builder']==c.BUILDER_HASH and row['python_exe']==PY
    result=dict(utc=now(),demonstration_only=True,executed=False,compared_rebuild=False,
       verified_source=True,name=r['name'],version=r['version'],zip=ZIP,zip_bytes=r['zip_bytes'],exe=row['sha256'],
       exe_path=exe.relative_to(OUT).as_posix(),exe_bytes=row['bytes'],limit=c.CAP,exe_pass=row['bytes']<=c.CAP,
       versions=row['versions'],receipt=pkg.shafile(OUT/'build/receipt.json'),job=cap())
    pkg.write(OUT/'result.json',pkg.receipt(result))
    print(json.dumps(result,sort_keys=True),flush=True)
    return 0 if result['exe_pass'] else 3
if __name__=='__main__':raise SystemExit(main())
