"""B65.1 worker. Started in one admitted expanded directory. No file outputs."""
import hashlib, importlib, importlib.util, json, math, os, re, stat, struct, sys
from pathlib import Path
from collections import Counter

BASE = Path("F:/Smarty_Chumkov_work/work/w65")
BROAD = BASE/"broad"
INDEX = "SHA256SUMS.txt"
SCHEMA = "compact-align65-whitespace-v1"
stage = "identity"

def need(ok,msg):
    if not ok:
        raise ValueError(msg)

def sha(b):
    return hashlib.sha256(b).hexdigest()

def js(x):
    return json.dumps(x,ensure_ascii=False,allow_nan=False,sort_keys=True,separators=(",",":")).encode()

def scalar(x):
    return type(x) in (int,float) and math.isfinite(x)

def verify_inventory(root,idx):
    parents={q.as_posix() for n in idx for q in Path(n).parents}
    todo=[root]
    files=set()
    while todo:
        folder=todo.pop()
        for p in folder.iterdir():
            name=p.relative_to(root).as_posix()
            st=p.lstat()
            need(not st.st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT and p.resolve(strict=True)==p,"reparse")
            if stat.S_ISDIR(st.st_mode):
                need(name in parents,"extra directory")
                todo.append(p)
            else:
                need(name in idx and name not in files and stat.S_ISREG(st.st_mode) and st.st_nlink==1,"extra file or link")
                files.add(name)
    need(files==set(idx),"inventory names")
    need((root/INDEX).read_bytes()=="".join(idx[n]+"  "+n+"\n" for n in sorted(idx) if n!=INDEX).encode("ascii"),"manifest")
    for n,h in idx.items():
        need(sha((root/n).read_bytes())==h,"member SHA")

def negative(verify):
    a,d="Песочные часы стоят на полке.","У окна стоят песочные часы."
    text=" должен содержать текст."
    tests=(
        ("answer","",d,{},"Ответ"+text),
        ("document",a,"\n",{},"Документ"+text),
        ("question",a,d,{"question":" "},"Вопрос"+text),
        ("nul",a,d+"\x00",{},"Вход содержит нулевой байт. Проверьте кодировку UTF-8."),
        ("utf",a+"\ud800",d,{},"Требуется корректный текст UTF-8."),
        ("type",None,d,{},"Ответ"+text),
        ("backend",a,d,{"backend":"not-a-mode"},"Неизвестный режим."),
        ("question-type",a,d,{"question":21},"Вопрос"+text)
    )
    out=[]
    for tag,left,right,extra,expected in tests:
        opts={"backend":"compact",**extra}
        try:
            verify(left,right,**opts)
        except Exception as e:
            ok=type(e) is ValueError and str(e)==expected
            out.append([tag,type(e).__name__,str(e)[:240],ok])
        else:
            out.append([tag,"no error","",False])
    return out

def inspect_result(raw,a,d,ev,features,variant):
    need(type(raw) is dict and set(raw)=={"spans","answer_risk","ai_share","meta"},"layout")
    m=raw["meta"]
    need(scalar(m["elapsed_ms"]) and m["elapsed_ms"]>=0,"elapsed field")
    need(m["method"]==m["path"]==ev.route(a,d) and m["method"] in ("alignment","forest","ranker"),"route")
    need(m["backend"]=="compact" and m["rule_variant"]==variant,"compact identity")
    need(m["offsets"]=="unicode-zero-based-inclusive" and type(m["answer_len"]) is type(m["doc_len"]) is int
         and (m["answer_len"],m["doc_len"])==(len(a),len(d)),"text lengths")
    need(m["ai_share_definition"]=="noncopy_sentence_fraction" and m["ai_authorship_verified"] is False,"estimator")
    need(type(raw["spans"]) is list and type(m["n_spans"]) is int and m["n_spans"]==len(raw["spans"]),"span count")
    prev=-1
    for s in raw["spans"]:
        start,end=s["start"],s["end"]
        need(type(start) is type(end) is int and prev<start<=end<len(a),"offsets")
        need(type(s["type"]) is str and s["type"] and all(scalar(s[k]) and 0<=s[k]<=1 for k in ("risk","confidence")),"span")
        prev=end
    need(all(scalar(x) and 0<=x<=1 for x in (raw["answer_risk"],raw["ai_share"],m["ai_share_raw"],m["reliability"])),"scores")
    need(raw["answer_risk"]==round(max((s["risk"] for s in raw["spans"]),default=0.0),4)
         and m["reliability"]==round(1-raw["answer_risk"],6),"answer risk")
    means=m["token_feature_means"]
    need(m["token_feature_schema"]==SCHEMA and len(means)==5 and all(scalar(x) for x in means),"five means")
    toks=list(features.iter_tokens(a,d))
    need(type(m["tokens"]) is int and len(toks)==m["tokens"]==len(a.split())>0,"token count")
    for (l,h,v),match in zip(toks,re.finditer(r"\S+",a),strict=True):
        need(type(l) is type(h) is int and (l,h)==(match.start(),match.end()-1) and len(v)==5 and all(scalar(x) for x in v),"token tape")
    ref=[math.fsum(t[2][i] for t in toks)/len(toks) for i in range(5)]
    diff=max(abs(x-y) for x,y in zip(ref,means,strict=True))
    need(diff<=1e-10,"token mean")
    stable={**raw,"meta":{k:v for k,v in m.items() if k!="elapsed_ms"}}
    # Freeze mutable results before the next call. The token stream is diagnostic.
    return json.loads(js(stable)),json.loads(js(toks)),diff

def main():
    global stage
    need(os.name=="nt" and sys.implementation.name=="cpython" and __debug__ and sys.flags.isolated and
         sys.flags.no_site and sys.dont_write_bytecode and sys.flags.utf8_mode and struct.calcsize("P")==8,"isolated x64")
    spec=json.loads(sys.stdin.buffer.read())
    identity=spec["identity"]
    row=spec["runtime"]
    version=sys.version.split()[0]
    need(version==spec["version"]==row["filever"] and sys.version_info.releaselevel=="final","exact version")
    exe=Path(sys.executable)
    prefix=exe.parent
    dll=prefix/("python"+"".join(version.split(".")[:2])+".dll")
    need(exe==Path(row["path"]) and exe.resolve()==exe and sha(exe.read_bytes())==row["exe"] and
         sha(dll.read_bytes())==row["dll"],"runtime identity")
    need(sha(Path(__file__).read_bytes())==spec["worker"],"worker identity")
    need(all(Path(os.environ[k])==BROAD/"scratch" for k in ("TEMP","TMP","TMPDIR","APPDATA","LOCALAPPDATA","PIP_CACHE_DIR","XDG_CACHE_HOME"))
         and not os.environ.get("PYTHONPATH"),"temporary paths")
    root=Path.cwd()
    need(root.name=="expanded" and root.resolve(strict=True)==root==Path(identity["root"]),"expanded directory")
    if identity["purpose"]=="candidate":
        source=identity["source"]
        need(re.fullmatch("package/integrated/i[a-z0-9]{1,24}/copy-1",source) and root==BASE/source/"expanded","candidate source")
    else:
        need(identity["purpose"]=="mock" and root.parent.parent==BROAD and root.parent.name.startswith("mock-"),"mock location")
    need(not any(k=="spanver" or k.startswith("spanver.") for k in sys.modules),"unexpected pre-import")
    idx=identity["files"]
    need(idx[INDEX]==identity["manifest"] and all(re.fullmatch(r"(?:README[.]txt|SHA256SUMS[.]txt|spanver/(?:(?:lt|_rules53)/)?[A-Za-z0-9_.-]+[.](?:py|json|zlib))",n)
         and ".." not in n and Path(n).name.lower() not in ("splits.json","semantic_acceptance.json") for n in idx),"positive inventory")
    stage="inventory"
    verify_inventory(root,idx)
    need(Path(sys.base_prefix).resolve()==prefix and all(p and Path(p).resolve().is_relative_to(prefix) for p in sys.path),"stdlib paths")
    opened=set()
    cache_misses={Path(importlib.util.cache_from_source(str(root/n))) for n in idx if n.endswith(".py")}
    def allowed_std(p):
        return p.is_relative_to(prefix) and not {"site-packages","dist-packages"}&set(z.lower() for z in p.parts)
    def guard(event,args):
        if event.startswith(("socket.","subprocess.","winreg.")) or event in ("os.system","os.spawn","os.startfile","os.exec",
            "os.mkdir","os.remove","os.rename","os.rmdir","os.chmod","os.truncate","os.link","os.symlink","os.chdir","ctypes.dlopen"):
            raise PermissionError("offline read-only worker")
        if event!="open":
            return
        name,mode,flags=args
        if flags & (os.O_TRUNC|os.O_CREAT|os.O_WRONLY|os.O_RDWR|os.O_APPEND):
            raise PermissionError("no writes")
        if not isinstance(name,(str,bytes)):
            return
        p=Path(os.fsdecode(name))
        if not p.is_absolute():
            p=root/p
        if p in cache_misses and not p.exists():
            return
        p=p.resolve()
        if p.is_relative_to(root):
            rel=p.relative_to(root).as_posix()
            need(rel in idx,"read outside inventory "+p.name)
            opened.add(rel)
        else:
            need(allowed_std(p),"read outside stdlib "+p.name)
    sys.addaudithook(guard)
    sys.path.insert(0,str(root))
    expected_path=tuple(sys.path)
    pairs=spec["pairs"]
    need(len(pairs)==24 and len({q[0] for q in pairs})==24 and sha(js(pairs))==spec["pairs_sha"],"fixture identity")
    def loads():
        return sorted(n for n in sys.modules if n=="spanver" or n.startswith("spanver."))
    order=spec["order"]
    stage="imports"
    if order=="module":
        from spanver.module import verify as historical
        first=loads()
        need("spanver.product" not in first and "spanver.module" in first,"initial module import")
        from spanver.product import verify
    else:
        need(order=="relative","order")
        importlib.import_module(".feat65","spanver")
        importlib.import_module(".answer_risk","spanver")
        first=loads()
        verify=importlib.import_module(".product","spanver").verify
        historical=importlib.import_module(".module","spanver").verify
    out={}
    tapes={}
    errors=[]
    methods=Counter()
    max_error=0.
    for j,(tag,a,d) in enumerate(pairs):
        stage="compact "+tag
        answer=verify(a,d,backend="compact")
        if j==0:
            from spanver import product, module, rule53, evidence34 as ev, feat65, __version__
            need(verify is product.verify and historical is module.verify and verify is not historical and product.select is ev.select,"function identity")
            need(__version__=="0.2.3" and rule53.NAME==identity["variant"] and sha(js(ev._FAST_PARAMS))==identity["fast"],"variant or weights")
        stable,tape,delta=inspect_result(answer,a,d,ev,feat65,identity["variant"])
        methods[stable["meta"]["method"]]+=1
        out[tag]=stable
        tapes[tag]=tape
        max_error=max(max_error,delta)
    stage="negative"
    errors=negative(verify)
    stage="provenance"
    need(tuple(sys.path)==expected_path and sha(js(ev._FAST_PARAMS))==identity["fast"] and rule53.NAME==identity["variant"],"state mutation")
    sources={}
    for n,mod in list(sys.modules.items()):
        if n=="spanver" or n.startswith("spanver."):
            p=Path(mod.__file__).resolve(strict=True)
            key=p.relative_to(root).as_posix()
            actual=n.replace(".","/")
            need(key in (actual+".py",actual+"/__init__.py") and key in idx and key in opened and
                 Path(mod.__spec__.origin).resolve(strict=True)==p and sha(p.read_bytes())==idx[key],"import origin "+n)
            sources[n]=key
        elif n!="__main__" and getattr(mod,"__file__",None):
            need(allowed_std(Path(mod.__file__).resolve()),"external module "+n)
    need(not any(n.endswith(".pyc") for n in opened),"unexpected bytecode")
    resources=sorted(n for n in opened if not n.endswith(".py"))
    verify_inventory(root,idx)
    return dict(purpose=identity["purpose"],version=version,order=order,runtime=row,root=str(root),package=__version__,
        source=identity["source"],manifest=idx[INDEX],variant=rule53.NAME,fast=identity["fast"],pairs=spec["pairs_sha"],
        initial=first,modules=sources,resources=resources,results=out,stable_sha=sha(js(out)),errors=errors,
        token_tapes=tapes,token_sha=sha(js(tapes)),features=5*sum(map(len,tapes.values())),max_mean_error=max_error,methods=methods)

if __name__=="__main__":
    try:
        result=main()
        sys.stdout.buffer.write(js(result))
    except BaseException as exc:
        frames=[]
        tb=exc.__traceback__
        while tb:
            frames.append([Path(tb.tb_frame.f_code.co_filename).name,tb.tb_frame.f_code.co_name,tb.tb_lineno])
            tb=tb.tb_next
        detail=dict(stage=stage,kind=type(exc).__name__,reason=str(exc)[:300],frames=frames)
        sys.stderr.buffer.write(json.dumps(detail,ensure_ascii=True).encode()+b"\n")
        raise SystemExit(1)
