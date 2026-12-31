"""Only for an owner-frozen W65 integrated package. No retry and no command accepting a mock."""
import argparse, os, sys
from pathlib import Path
if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode and sys.flags.no_site and sys.flags.utf8_mode and os.name=="nt"):
    raise SystemExit("Use the registered CPython 3.12.14 -I -B -S -X utf8 session")
sys.path.insert(0,str(Path(__file__).resolve().parent))
from admission import B, VERSIONS, ORDERS, setup, emit, mkdir, need, digest, location, admit, re
from matrix import detail, matrix, finish

def main():
    parser=argparse.ArgumentParser(allow_abbrev=False)
    parser.add_argument("--source",required=True)
    parser.add_argument("--zip-sha",required=True)
    parser.add_argument("--receipt-sha",required=True)
    parser.add_argument("--tag",required=True)
    a=parser.parse_args()
    need(re.fullmatch("[a-z0-9][a-z0-9-]{0,36}",a.tag),"output tag")
    location(a.source)
    need(digest(a.zip_sha) and digest(a.receipt_sha),"lowercase SHA256 required")
    area=mkdir(B/("run-"+a.tag))
    try:
        pins=setup()
        emit(area/"request.json",dict(source=a.source,zip=a.zip_sha,receipt=a.receipt_sha,tag=a.tag,seal=pins["seal"]))
        item=admit(a.source,a.zip_sha,a.receipt_sha)
        report=matrix(area,pins,item)
        need(item==admit(a.source,a.zip_sha,a.receipt_sha),"candidate changed during test")
        return finish(area,report)
    except BaseException as err:
        emit(area/"incident.json",detail(err))
        raise

if __name__=="__main__":
    raise SystemExit(main())
