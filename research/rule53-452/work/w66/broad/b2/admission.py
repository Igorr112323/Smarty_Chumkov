"""B66.1 common admission. Importing this file does not read or import the candidate."""
import ast, hashlib, io, json, os, re, stat, struct, sys, zipfile
from pathlib import Path

F = Path("F:/Smarty_Chumkov_work")
W = F / "work/w66"
B = W / "broad"
HERE = Path(__file__).resolve().parent
INDEX = "SHA256SUMS.txt"
ZIP = "spanver-0.2.3+rule53.zip"
BASE = "ce8f49fbac53deb014b01cfa1e20877f6cd415cc890d494ea9267d47d0458a5b"
base_members = "3e4fde5b9e48cf9b6541c4c398ff9f665e6d70c92beedfe40747905b450acfa3"
PLAN = "050c1ee8dcb03a2333b86e9ae6df9a45ff2dd001305431615b65d95ca89f10c1"
REG = "f762dbeb2bfd53d2a889408fd428847122e206e4307c553363233149b0023c8d"
VERSIONS = ("3.10.11","3.12.14","3.11.9","3.13.17","3.14.11","3.15.3")
ORDERS = ("module","relative")
SCRIPT_NAMES = {"interpreters.json","pairs65.py","admission.py","worker.py","matrix.py","run.py"}
IMMUTABLE = {"spanver/"+n for n in ("web.py","api.py","cli.py","__main__.py","__init__.py","splits.py","module.py",
                                "share_calibration.json","evaluate.py","protocol_candidates.py")}
REQUIRED = {INDEX, "spanver/feat65.py", "spanver/product.py", "spanver/rule53.py", "spanver/evidence34.py"}
FORBID = re.compile(r"(?i)(?:^|[/_.-])(?:val|held|heldout|private|protected|datasets?|test301|semantic|artifacts|extra|M7|M8|gold|train|corpus|splits)(?:\d|[/_.-]|$)")
LOCAL_ENV = ("TEMP","TMP","TMPDIR","APPDATA","LOCALAPPDATA","PIP_CACHE_DIR","XDG_CACHE_HOME")

def need(test, reason):
    if not test:
        raise ValueError(reason)

def sha(data):
    return hashlib.sha256(data).hexdigest()

def js(item):
    return json.dumps(item, ensure_ascii=False, allow_nan=False, sort_keys=True, separators=(",",":")).encode()

def digest(s):
    return type(s) is str and re.fullmatch("[a-f0-9]{64}", s) is not None

def strict(data):
    def uniq(pairs):
        need(len(pairs)==len(dict(pairs)), "duplicate JSON key")
        return dict(pairs)
    def reject(constant):
        raise ValueError("non-finite JSON")
    value = json.loads(data, object_pairs_hook=uniq, parse_constant=reject)
    js(value)
    return value

def clean(p, directory=False):
    need(p.is_absolute() and p.is_relative_to(F), "workspace origin")
    items = p.relative_to(F).parts
    node = F
    for i in range(len(items)+1):
        if i:
            x=items[i-1]
            need(re.fullmatch(r"[a-zA-Z0-9_+.-]+",x) and x not in (".","..") and not x.endswith("."), "component")
            node=node/x
        st=node.lstat()
        need(not (st.st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT), "reparse point")
        if i<len(items) or directory:
            need(stat.S_ISDIR(st.st_mode), "expected directory")
        else:
            need(stat.S_ISREG(st.st_mode) and st.st_nlink==1, "single regular file")
    need(node.resolve(strict=True)==p, "canonical path")
    return p

def read(p, pin=None, cap=2_000_000):
    clean(p)
    need(p.stat().st_size<=cap, "file too large")
    data=p.read_bytes()
    need(len(data)<=cap and (pin is None or (digest(pin) and sha(data)==pin)), "SHA "+p.name)
    return data

def mkdir(p):
    need(p.is_relative_to(B) and re.fullmatch("[A-Za-z0-9_-]+",p.name), "output path")
    clean(p.parent, True)
    p.mkdir(exist_ok=False)
    return clean(p,True)

def save(p,data):
    need(p.is_relative_to(B) and re.fullmatch("[A-Za-z0-9_.-]+",p.name) and p.name not in (".",".."), "output file")
    clean(p.parent,True)
    with p.open("xb") as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())
    h=sha(data)
    read(p,h,16_000_000)
    return h

def emit(p,data):
    return save(p, js(data)+b"\n")

def version_dll(version):
    return "python"+"".join(version.split(".")[:2])+".dll"

def engine(v,row):
    p=Path(row["path"])
    need(p.is_absolute() and p.resolve(strict=True)==p and p.name=="python.exe" and row["filever"]==v, "interpreter "+v)
    if v!="3.12.14":
        clean(p)
    for f,k in ((p,"exe"),(p.with_name(version_dll(v)),"dll")):
        need(f.resolve(strict=True)==f and sha(f.read_bytes())==row[k], "runtime SHA "+v+" "+k)
    return str(p)

def setup():
    need(os.name=="nt" and sys.implementation.name=="cpython" and sys.version_info[:3]==(3,12,14) and
         sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode and __debug__ and sys.flags.utf8_mode and
         struct.calcsize("P")==8, "isolated 3.12.14 x64")
    need(HERE.parent==B and re.fullmatch("b[1-9]",HERE.name) and Path.cwd()==HERE, "controller location")
    need(Path(os.environ["WORK66"])==W and not os.environ.get("PYTHONPATH"), "work area")
    need(all(Path(os.environ[k])==B/"scratch" for k in LOCAL_ENV), "temporary area")
    clean(B/"scratch",True)
    need(not (HERE/"__pycache__").exists(), "unexpected cache")
    read(B/"plan.md", PLAN)
    need(strict(read(B/"registration452.json", REG))["plan"]==PLAN,"registered plan")
    stamp=os.environ["BROAD66_SHA"]
    scripts=strict(read(HERE/"controller.json",stamp))
    need(set(scripts)==SCRIPT_NAMES and all(digest(h) for h in scripts.values()),"controller inventory")
    for n,h in scripts.items():
        read(HERE/n,h)
    pins=strict(read(HERE/"interpreters.json",scripts["interpreters.json"]))
    need(tuple(pins)==VERSIONS and Path(sys.executable)==Path(pins["3.12.14"]["path"]),"Python order")
    for v in VERSIONS:
        engine(v,pins[v])
    return {"plan":PLAN,"registration":REG,"seal":stamp,"scripts":scripts,"versions":pins}

def registration(sig):
    import types
    src=W/"qa/approval452.py"
    raw=read(src,"aa49f90a746894101861532f622afc8b5bdf160bd4b70a8edf6a77400dea9343")
    t=types.ModuleType("approval452")
    t.__file__=str(src)
    exec(compile(raw,str(src),"exec"),t.__dict__)
    return t,t.approved("a2",sig)
def manifest(index):
    return "".join(index[n]+"  "+n+"\n" for n in sorted(index) if n!=INDEX).encode("ascii")

def inventory(root,index):
    clean(root,True)
    parents={"."}
    for n in index:
        parents.update(q.as_posix() for q in Path(n).parents)
    todo=[root]
    names=set()
    while todo:
        folder=todo.pop()
        for p in folder.iterdir():
            rel=p.relative_to(root).as_posix()
            if rel in parents:
                todo.append(clean(p,True))
            else:
                need(rel in index and rel not in names, "extra file")
                clean(p)
                names.add(rel)
    need(names==set(index), "missing file")
    for n,h in index.items():
        read(root/n,h,16_000_000)
    need(read(root/INDEX,index[INDEX])==manifest(index),"inner manifest")

def verify_zip(data,index):
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        need(not z.comment and z.namelist()==sorted(index) and sum(q.file_size for q in z.infolist())<=16_000_000, "ZIP inventory")
        for q in z.infolist():
            need(q.filename==q.orig_filename and not q.is_dir() and not q.flag_bits&1 and
                 not stat.S_ISLNK(q.external_attr>>16) and q.compress_type in (zipfile.ZIP_STORED,zipfile.ZIP_DEFLATED), "ZIP member")
            raw=z.read(q)
            need(sha(raw)==index[q.filename] and q.file_size==len(raw),"ZIP bytes")
            if q.filename==INDEX:
                need(raw==manifest(index),"ZIP manifest")

def variant(raw):
    tree=ast.parse(raw,filename="spanver/rule53.py")
    defs=[n for n in ast.walk(tree) if isinstance(n,ast.Name) and n.id=="NAME" and isinstance(n.ctx,(ast.Store,ast.Del))]
    literals=[n.value.value for n in tree.body if isinstance(n,ast.Assign) and len(n.targets)==1 and
              isinstance(n.targets[0],ast.Name) and n.targets[0].id=="NAME" and isinstance(n.value,ast.Constant)]
    need(len(defs)==len(literals)==1,"one constant NAME")
    name=literals[0]
    need(type(name) is str and name and name.isprintable() and name.strip()==name,"NAME")
    return name

def admit(sig):
    q,(mark,box,rec,index,exe,proof)=registration(sig)
    source=box.relative_to(W).as_posix()
    need(re.fullmatch("shipment/full/p[0-9]+/1",source)and rec['recipe']['mode']=='fixed'and not rec['recipe']['test'],'release')
    need(set(index)>=REQUIRED and len(index)==126,'complete inventory')
    prior=strict(read(q.W65/'clients/members65.json',base_members))
    need(sha(read(q.W65/'clients/members65.json'))==base_members,'original interfaces')
    need(all(index[k]==prior[k]for k in IMMUTABLE if k!='spanver/web.py'),'unchanged sources')
    need(index['spanver/web.py']==q.PAGE and index['spanver/rule53.py']==mark['source'],'new approved sources')
    fast=strict(read(W/'shipment/check1.json',q.MAT))['records']['full']['proof']['fast']
    root=box/"expanded"
    zsha=mark['zip'];rsha=mark['receipt']
    raw=read(box/ZIP,zsha,600000)
    need(len(raw)==rec["bytes"], "ZIP length")
    verify_zip(raw,index)
    inventory(root,index)
    name=variant(read(root/"spanver/rule53.py",index["spanver/rule53.py"]))
    need(name==mark["method"],"unapproved executable name")
    return {"purpose":"candidate","source":source,"root":str(root),"files":index,"receipt":rsha,
            "zip":zsha,"bytes":len(raw),"manifest":rec["manifest"],"members":rec["members"],"approved":rec["approved"],
            "mode":rec["mode"],"config":rec["config"],"variant":name,"fast":fast}
