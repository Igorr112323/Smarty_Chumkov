"""B65.1 common admission. Importing this file does not read or import the candidate."""
import ast, hashlib, io, json, os, re, stat, struct, sys, zipfile
from pathlib import Path

F = Path("F:/Smarty_Chumkov_work")
W = F / "work/w65"
B = W / "broad"
HERE = Path(__file__).resolve().parent
INDEX = "SHA256SUMS.txt"
ZIP = "spanver-0.2.3+rule53.zip"
BASE = "ce8f49fbac53deb014b01cfa1e20877f6cd415cc890d494ea9267d47d0458a5b"
base_members = "3e4fde5b9e48cf9b6541c4c398ff9f665e6d70c92beedfe40747905b450acfa3"
PLAN = "a5473c24f1acf86f520240064a0d4234fdfb0a94f2701b81c60d9c6f2d42236d"
REG = "a7960c57db9922efeac49e1254b4b0d0858eeb72ab621325854564be1c3b94a6"
VERSIONS = ("3.10.11","3.12.14","3.11.9","3.13.17","3.14.11","3.15.3")
ORDERS = ("module","relative")
SCRIPT_NAMES = {"SessionB65.ps1","interpreters.json","pairs65.py","admission.py","worker.py","matrix.py","run.py","mock.py"}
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
    need(Path(os.environ["WORK65"])==W and not os.environ.get("PYTHONPATH"), "work area")
    need(all(Path(os.environ[k])==B/"scratch" for k in LOCAL_ENV), "temporary area")
    clean(B/"scratch",True)
    need(not (HERE/"__pycache__").exists(), "unexpected cache")
    read(B/"plan.md", PLAN)
    need(strict(read(B/"registration.json", REG))["plan"]==PLAN,"registered plan")
    stamp=os.environ["BROAD65_SHA"]
    scripts=strict(read(HERE/"controller.json",stamp))
    need(set(scripts)==SCRIPT_NAMES and all(digest(h) for h in scripts.values()),"controller inventory")
    for n,h in scripts.items():
        read(HERE/n,h)
    pins=strict(read(HERE/"interpreters.json",scripts["interpreters.json"]))
    need(tuple(pins)==VERSIONS and Path(sys.executable)==Path(pins["3.12.14"]["path"]),"Python order")
    for v in VERSIONS:
        engine(v,pins[v])
    return {"plan":PLAN,"registration":REG,"seal":stamp,"scripts":scripts,"versions":pins}

def location(s):
    need(type(s) is str and re.fullmatch("package/integrated/i[a-z0-9]{1,24}/copy-1",s) and
         not re.search("val|held|test301|splits|m7|m8|data|semantic|private|train|gold",s.split("/")[2]), "source syntax")
    return W/s

def changed(n):
    if n in (INDEX,"README.txt"):
        return True
    if n in IMMUTABLE or len(n)>176 or FORBID.search(n) or ".." in n:
        return False
    if not re.fullmatch(r"spanver/(?:_rules53/)?[A-Za-z0-9_][A-Za-z0-9_.-]*[.](?:py|json|zlib)", n):
        return False
    return not re.fullmatch(r"(?i)(?:con|prn|aux|nul|(?:com|lpt)\d)", n.split("/")[-1].split(".")[0])

def metadata(rec, index, delta, ref, zsha):
    need(digest(zsha) and zsha!=BASE and rec["zip"]==zsha and delta["zip"]==zsha,"candidate identity")
    need(type(rec["bytes"]) is int and 0<rec["bytes"]<=600000 and rec["zip_ok"] is True and
         rec["margin"]==600000-rec["bytes"],"ZIP size")
    need(rec["recipe"]["baseline"]==delta["baseline"]==BASE and set(delta)=={"schema","baseline","files","zip"}
         and delta["schema"]=="client-delta.2","delta identity")
    need(rec["config"]==sha(js(rec["recipe"])) and rec["mode"]==rec["recipe"]["route"] and digest(rec["recipe"]["fast"]),"recipe")
    need(len(ref)==96 and all(digest(h) for h in ref.values()),"C65.3 base")
    edits=delta["files"]
    need(type(edits) is dict and REQUIRED<=set(edits) and all(changed(n) and digest(h) and h!=ref.get(n) for n,h in edits.items()),"unapproved member or SHA")
    need(index=={**ref,**edits} and rec["files"]==len(index)==len({x.casefold() for x in index}) and rec["delta"]==len(edits),"approved inventory")
    need(all(index[n]==ref[n] for n in IMMUTABLE),"client invariants")
    for key,n in (("manifest",INDEX),("code","spanver/product.py"),("active_config","spanver/rule53.py"),("web","spanver/web.py")):
        need(rec[key]==index[n],key+" link")
    return True

def documents(box,zsha,rsha):
    need(digest(rsha) and digest(zsha),"SHA format")
    rec=strict(read(box/"receipt.json", rsha))
    need(digest(rec["members"]) and digest(rec["approved"]), "receipt links")
    index=strict(read(box/"members.json",rec["members"]))
    delta=strict(read(box/"approval.json",rec["approved"]))
    ref=strict(read(W/"clients/c653/members65.json",base_members))
    metadata(rec,index,delta,ref,zsha)
    return rec,index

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

def admit(source,zsha,rsha):
    box=clean(location(source), True)
    rec,index=documents(box,zsha,rsha)
    root=box/"expanded"
    raw=read(box/ZIP,zsha,600000)
    need(len(raw)==rec["bytes"], "ZIP length")
    verify_zip(raw,index)
    inventory(root,index)
    name=variant(read(root/"spanver/rule53.py",index["spanver/rule53.py"]))
    return {"purpose":"candidate","source":source,"root":str(root),"files":index,"receipt":rsha,
            "zip":zsha,"bytes":len(raw),"manifest":rec["manifest"],"members":rec["members"],"approved":rec["approved"],
            "mode":rec["mode"],"config":rec["config"],"variant":name,"fast":rec["recipe"]["fast"]}
