"""B65.1 mock only. Builds *invented* source text in a new broad/mock-... directory. No ZIP IO."""
import os, sys, re, copy
from pathlib import Path
if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode and sys.flags.no_site and sys.flags.utf8_mode and os.name=="nt"):
    raise SystemExit("Use isolated CPython 3.12.14")
sys.path.insert(0,str(Path(__file__).resolve().parent))
from admission import B, W, BASE, INDEX, REQUIRED, digest, emit, mkdir, save, js, sha, setup, strict, read, base_members
from admission import metadata, changed, location, variant, manifest, need, inventory
from matrix import detail, matrix, finish, differences

# The mock uses no model, corpus, real source text or archive. Its two routes and
# arithmetic serve solely to test import order, provenance, serialization and counts.
SOURCES={
    "__init__":'__version__="0.2.3"',
    "module":'def verify(a,d):raise RuntimeError("wrong API used")',
    "answer_risk":'def attach():pass',
    "rule53":'NAME="MOCK-ONLY-B65"',
    "evidence34":'''_FAST_PARAMS={"mock":[1,2]}
def route(a,d):return "alignment" if a==d else "forest"
def select(a,d):return [] if a==d else [dict(start=0,end=0,risk=0.4,confidence=0.5,type="mock")]''',
    "feat65":'''import re
def iter_tokens(a,d):
    for q in re.finditer(r"\\S+",a):yield q.start(),q.end()-1,[0.125,0.,1.,0.25,0.5]''',
    "product":'''from .evidence34 import select,route
from .answer_risk import attach
from pathlib import Path
def verify(answer,document,*,backend="compact",question=None):
    for label,v in (("Ответ",answer),("Документ",document),("Вопрос",question)):
        if label=="Вопрос" and v is None:continue
        if type(v) is not str or not v.strip():raise ValueError(label+" должен содержать текст.")
        if chr(0) in v:raise ValueError("Вход содержит нулевой байт. Проверьте кодировку UTF-8.")
        try:v.encode()
        except UnicodeError:raise ValueError("Требуется корректный текст UTF-8.")
    if backend!="compact":raise ValueError("Неизвестный режим.")
    from .rule53 import NAME
    assert Path(__file__).with_name("mock.json").read_bytes()==b"{}"
    spans=select(answer,document)
    risk=0.4 if spans else 0.0
    method=route(answer,document)
    meta=dict(answer_len=len(answer),doc_len=len(document),n_spans=len(spans),ai_share_raw=0.5,
        method=method,path=method,rule_variant=NAME,reliability=1-risk,backend=backend,
        token_feature_means=[0.125,0.,1.,0.25,0.5],tokens=len(answer.split()),
        token_feature_schema="compact-align65-whitespace-v1",elapsed_ms=0,
        offsets="unicode-zero-based-inclusive",ai_share_definition="noncopy_sentence_fraction",ai_authorship_verified=False)
    return dict(meta=meta,spans=spans,answer_risk=risk,ai_share=0.5)'''
}

def sample(area):
    root=mkdir(area/"expanded")
    folder=mkdir(root/"spanver")
    index={}
    for name,source in SOURCES.items():
        index["spanver/"+name+".py"]=save(folder/(name+".py"),(source+"\n").encode())
    index["spanver/mock.json"]=save(folder/"mock.json",b"{}")
    index[INDEX]=save(root/INDEX,manifest(index))
    inventory(root,index)
    return dict(purpose="mock",source="mock-only",root=str(root),files=index,manifest=index[INDEX],
                variant=variant(SOURCES["rule53"]),fast=sha(js({"mock":[1,2]})))

def checks():
    cases=[]
    def rejected(tag,func,*args):
        try:func(*args)
        except (ValueError,KeyError):
            cases.append(tag)
        else:
            raise AssertionError(tag+" was accepted")
    # Exact C65.3 base inventory only, no base program or ZIP.
    base=strict(read(W/"clients/c653/members65.json",base_members))
    delta={k:sha(("mock-"+k).encode()) for k in REQUIRED}
    index={**base,**delta}
    zsha=sha(b"placeholder identity only")
    recipe=dict(baseline=BASE,fast=sha(b"mock"),route="mock")
    receipt=dict(recipe=recipe,mode="mock",config=sha(js(recipe)),files=len(index),delta=len(delta),zip=zsha,zip_ok=True,
                 bytes=101,margin=599899,web=index["spanver/web.py"],active_config=index["spanver/rule53.py"],
                 code=index["spanver/product.py"],manifest=index[INDEX])
    proposal=dict(schema="client-delta.2",baseline=BASE,zip=zsha,files=delta)
    need(metadata(receipt,index,proposal,base,zsha),"synthetic admission")
    for k in ("zip","margin","config","mode","web","active_config","code","files","delta","manifest"):
        rejected("receipt-"+k,metadata,{**receipt,k:None},index,proposal,base,zsha)
    rejected("members-extra",metadata,receipt,{**index,"extra":zsha},proposal,base,zsha)
    rejected("approval-baseline",metadata,receipt,index,{**proposal,"baseline":zsha},base,zsha)
    for i,n in enumerate(("spanver/web.py","spanver/module.py","spanver/share_calibration.json","spanver/corpus.json",
                          "spanver/x.dll","spanver/../lib.py","spanver/aux.json","spanver/private/a.py","spanver/a.pyc")):
        need(not changed(n),"dangerous delta")
        cases.append("name-"+str(i))
    for i,n in enumerate(("C:/temp","package/other/ix/copy-1","package/integrated/ix/copy-2","../outside","package/integrated/ix/copy-1/.")):
        rejected("path-"+str(i),location,n)
    need(location("package/integrated/ix/copy-1")==W/"package/integrated/ix/copy-1","valid path")
    rejected("variant-repeated",variant,'NAME="a"\nNAME="b"')
    rejected("variant-dynamic",variant,'NAME=str(12)')
    rejected("duplicate-json",strict,b'{"x":4,"x":1}')
    rejected("non-finite",strict,b'{"x":NaN}')
    diff=differences({"v":[1.,True,4]},{"v":[1.+1.e-12,1,4]})
    need(diff["fields"]==2 and diff["numeric_fields"]==1 and 0<diff["max_absolute"]<1e-10,"strict float and type")
    return {"mock":True,"negative_count":len(cases),"rejected":cases,"numeric_control":diff}

def main():
    need(len(sys.argv)==2 and re.fullmatch("[a-z0-9-]{1,25}",sys.argv[1]),"one new mock tag")
    pins=setup()
    area=mkdir(B/("mock-"+sys.argv[1]))
    try:
        emit(area/"controls.json",checks())
        item=sample(area)
        report=matrix(area,pins,item)
        need(report["purpose"]=="mock" and report["public_compact_pass"] is None and not report["release_checked"],"mock marker")
        return finish(area,report)
    except BaseException as e:
        emit(area/"incident.json",detail(e))
        raise

if __name__=="__main__":
    raise SystemExit(main())
