"""Check evidence without importing the product or the data loader. Isolated standard library."""
from pathlib import Path
import hashlib,sys,os,json,io,csv,collections,zlib,re,datetime,math
from fractions import Fraction as Q
D=Path(__file__).resolve().parent
U=D.parent
F=U.parents[1]
V=F/'work/w63'
O=F/'outputs/wave65'
REG='ca40ea2e2c32d65f56ce904dadaac13c0dbfe6199816863b7fc2729137359528'
assert __debug__ and sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode and sys.flags.utf8_mode
assert U==Path('F:/Smarty_Chumkov_work/work/w65') and Path(os.environ['TEMP']).drive=='F:'
def hash_bytes(b):return hashlib.sha256(b).hexdigest()
def sha(p):
    assert p.is_file() and not p.is_symlink() and F in p.parents and p.resolve()==p
    with p.open('rb')as f:return hashlib.file_digest(f,'sha256').hexdigest()
def check(p,h):
    assert re.fullmatch('[0-9a-f]{64}',h)and sha(p)==h,p.name
    return p
def read(p,h=None):
    if h:check(p,h)
    return json.loads(p.read_bytes())
def encoded(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,allow_nan=False,separators=(',',':')).encode()
def digest(x):return hash_bytes(encoded(x))
def save(p,b):
    assert p.resolve()==p and O in p.parents
    if not p.exists():
        p.parent.mkdir(parents=True,exist_ok=True)
        with p.open('xb')as f:f.write(b);f.flush();os.fsync(f.fileno())
    return sha(check(p,hash_bytes(b)))
def table(rows):
    s=io.StringIO()
    w=csv.DictWriter(s,fieldnames=list(rows[0]),lineterminator='\n')
    w.writeheader()
    for x in rows:
        assert x.keys()==rows[0].keys()
        w.writerow(x)
    return s.getvalue().encode('utf-8-sig')
def validate():
    reg=read(D/'registration.json',REG)
    check(D/'plan.md',reg['plan']);check(U/'plan.md',reg['base'])
    for n,h in reg['inputs'].items():check(U/n,h)
    return reg
