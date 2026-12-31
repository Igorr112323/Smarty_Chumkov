"""Validate a research snapshot offline. Does not execute project code, archives or experiments."""
from pathlib import Path,PurePosixPath
from hashlib import sha256
import csv,sys
here=Path(__file__).resolve().parent
if not (__debug__ and sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode):
    raise SystemExit("Run python -I -S -B -X utf8 verify_snapshot.py")
def digest(path):
    h=sha256()
    with path.open("rb") as f:
        for b in iter(lambda:f.read(1048576),b""):h.update(b)
    return h.hexdigest()
def main():
    index=here/"SHA256.csv"
    print("SHA256.csv",digest(index))
    if len(sys.argv)>1:
        assert len(sys.argv)==2 and digest(index)==sys.argv[1]
    seen=set()
    volume=0
    with index.open(encoding="utf-8-sig",newline="")as f:
        for r in csv.DictReader(f):
            name=r["path"]
            p=PurePosixPath(name)
            assert name==p.as_posix() and not p.is_absolute() and ':' not in name and '\\' not in name and '..' not in p.parts
            assert not set(x.casefold() for x in p.parts)&{".git","data","dataset","fixtures","held","val","validation","test301","extra","m7","m8","corpus"}
            assert name.casefold() not in seen
            q=here/p
            assert q.resolve(strict=True)==q and here in q.parents and q.is_file(),name
            assert q.stat().st_size==int(r["bytes"]) and digest(q)==r["sha256"],name
            seen.add(name.casefold())
            volume+=int(r["bytes"])
    for key in ("verify_snapshot.py","outputs/wave67/verify67.py","outputs/wave67/all.csv","outputs/wave67/results.md","outputs/wave67/index.html","outputs/wave66/freeze.json","outputs/wave66/results.md","outputs/wave66/ordered/e1/counts.csv","work/w66/orderstudy66.py","work/w66/orderfit66b.py"):
        assert key in seen,key
    print("Verified",len(seen),"files,",volume,"bytes. This checks integrity, not acceptance.")
if __name__=="__main__":main()
