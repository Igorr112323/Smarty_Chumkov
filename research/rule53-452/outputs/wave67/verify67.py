"""Verify reported aggregates offline with the Python standard library. No inference or dataset access."""
from collections import Counter, defaultdict
from fractions import Fraction as Q
from decimal import Decimal as D
from pathlib import Path, PurePosixPath
from math import ceil, floor
import csv, hashlib, re, sys
if not (__debug__ and sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode):
    raise SystemExit("Use python -I -S -B -X utf8 verify67.py [manifest-SHA256]")
here=Path(__file__).resolve().parent
root=here.parents[1]
def count(p):
    u=hashlib.sha256()
    with p.open("rb") as f:
        for s in iter(lambda:f.read(1048576),b""):u.update(s)
    return u.hexdigest()
def rows(p):
    with p.open("r",encoding="utf-8-sig",newline="")as f:
        return list(csv.DictReader(f))
def check_files(pin):
    p=here/"EVIDENCE.csv"
    assert re.fullmatch(r"[a-f0-9]{64}",pin) and count(p)==pin
    seen=set()
    for x in rows(p):
        part=PurePosixPath(x["path"])
        assert not part.is_absolute() and ".."not in part.parts and chr(92)not in str(part)
        assert tuple(part.parts[:2])in (("work","w67"),("outputs","wave67"),("outputs","wave66"))
        assert part.suffix.lower() in {".py",".csv",".html",".json",".md",".js",".cjs",".ps1",".txt",".css"}
        assert not {"held","val","validation","extra","test301","m7","m8","splits.json"}.intersection(t.lower()for t in part.parts)
        f=root/part
        assert root in f.parents and f.resolve(strict=True)==f and f.is_file()
        assert f not in seen and f.stat().st_size==int(x["bytes"])and count(f)==x["sha256"], x["path"]
        seen.add(f)
    assert {here/"ALL.csv",here/"index.html",here/"RESULTS.md",Path(__file__).resolve()}<=seen
    print("Verified manifest entries",len(seen))
def div(n,d):return Q(n,d) if d else Q(0)
def matrix(r):
    v=tuple(int(r[k])if r[k]else None for k in ("TP","FP","FN","TN"))
    assert (v[3]is None)==(r["unit"]in ("coverage","one","iou"))
    assert all(n>=0 for n in v if n is not None)
    t,f,m,a=v
    assert Q(r["precision"])==div(t,t+f) and Q(r["recall"])==div(t,t+m)
    return v
def verify():
    receipt=here/"public1"
    source={}
    for x in rows(receipt/"counts.csv"):
        k=x["part"],x["method"],x["unit"]
        assert k not in source
        t,f,m,a=source[k]=matrix(x)
        assert Q(x["f1"])==div(2*t,2*t+f+m)
        if a is None:assert not x["fpr"]
        else:assert Q(x["fpr"])==div(f,f+a)
    assert len(source)==18
    for r in rows(receipt/"targets.csv"):
        t,f,m,a=source[r["part"],r["method"],r["unit"].removesuffix("_fpr")]
        is_max=r["sense"]=="max"
        n,d=(f,f+a) if is_max else (2*t,2*t+f+m)
        s=div(n,d);cap=Q(r["threshold"]);delta=cap-s if is_max else s-cap
        assert (n,d)==(int(r["numerator"]),int(r["denominator"]))
        assert Q(r["value"])==s and Q(r["margin"])==delta and int(r["passed"])==(delta>=0)
    limits=dict(zip("D1 1:1 IoU D2 D3 D4 D5 D6 M1 M2 M3 M4 M5 M6".split(),
              [Q(1,2)]*5+[Q(2,5)]*3+[Q(11,20),Q(29,50),Q(13,20),Q(7,20),Q(3,10),Q(1,5)]))
    units=dict(zip(limits,"coverage one iou tokens answers tokens answers audit iou tokens answers tokens answers audit".split()))
    data=rows(here/"ALL.csv")
    assert len(data)==1036
    groups=defaultdict(dict); checks=Counter()
    for r in data:
        key=r["part"],r["method"],r["id"]
        group=groups[key];fold=r["fold"]
        assert fold not in group and r["unit"]==units[r["id"]]
        t,f,m,a=v=matrix(r);group[fold]=v
        upper=r["id"]in ("D4","D5","D6","M4","M5","M6")
        n,d=(f,f+a) if upper else (2*t,2*t+f+m)
        lim=limits[r["id"]];s=div(n,d)
        delta=lim-s if upper else s-lim
        assert (int(r["numerator"]),int(r["denominator"]))==(n,d)
        assert Q(r["exact"])==s and Q(r["margin"])==delta and Q(r["limit"])==lim
        assert int(r["pass_limit"])==(delta>=0)
        missing=max(0,f-floor(lim*d) if upper else ceil(lim*d/2)-t)
        assert missing==int(r["missing"])
        if r["part"]=="val":
            assert r["pairs"]=="150" and fold=="sum"
            method={"452":"rule53-ordered-452","rule53":"rule53"}[r["method"]]
            assert source["val",method,r["unit"]]==v
            if delta>=0:checks[r["method"],r["id"][0]]+=1
    assert len(groups)==196
    for key,g in groups.items():
        if key[0]=="val":continue
        assert set(g)=={"sum","0","1","2","3","4"} and key[0]in("v7","gkf")
        for i,x in enumerate(g["sum"]):
            if x is not None:assert sum(g[str(k)][i] for k in range(5))==x
    assert [checks[k,t] for k in ("452","rule53")for t in "DM"]==[6,2,6,4]
    m7,=rows(receipt/"M7.csv")
    assert int(m7["passed"])==int(m7["clean_ok"])+int(m7["positive_ok"])==14
    assert int(m7["total"])==int(m7["required"])==32 and m7["pass_limit"]=="False"
    stats={x["profile"]:x for x in rows(receipt/"M8.csv") if x["level"]=="all"}
    assert len(stats)==7 and sum(int(x["n"])for k,x in stats.items()if k!="leave_one_source_group_out")==330
    assert Q(stats["validation"]["maximum"])==Q(1,20) and Q(stats["validation"]["mae"])==Q(1,150)
    for k in ("validation","leave_one_mixture_out"):
        assert stats[k]["protocol"]=="1" and Q(stats[k]["maximum"])<=Q(stats[k]["limit"])==Q(3,20)
        assert stats[k]["above"]=="0"
    pairs=[x for x in rows(receipt/"bootstrap.csv")if x["kind"]=="component"and x["method"]=="rule53-ordered-452"]
    assert len(pairs)==8 and all(D(x["delta_lower"])<=0<=D(x["delta_upper"])and x["draws"]=="20000" for x in pairs)
    print("OK: 1036 rows, 2 x 5 folds, per-scheme sums and val. 452 D 6/6, M 2/6. Baseline D 6/6, M 4/6.")
    print("M7 14/32 FAILED. M8 mechanical profiles passed. No held result.")
def timing():
    for name in ("h1","h2"):
        path=here.parent/"wave66"/"engineering"/name
        data=rows(path/"timings.csv")
        assert len(data)==184
        over=Counter()
        for r in data:
            v=D(r["seconds"])
            assert v>0 and v.is_finite()
            expected={1000:D("0.03"),10000:None,50000:D(1),2000000:D(60)}[int(r["max_chars"])]
            if expected is None:
                assert not r["limit"] and not r["passed"]
                continue
            assert D(r["limit"])==expected and (r["passed"]=="True")==(v<=expected)
            if v>expected:over[r["phase"]]+=1
        print(name,"184 samples including reference, above limits",dict(over))
if __name__=="__main__":
    assert len(sys.argv) in (1,2)
    if len(sys.argv)==2:check_files(sys.argv[1])
    verify()
    timing()
