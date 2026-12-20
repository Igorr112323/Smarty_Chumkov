"""Train-only secondary resources for the transfer study.

Russian translation CMCenjoyer/ragbench-ru (CC BY 4.0), based on Galileo
RAGBench (CC BY 4.0). We keep six training shards only. The binary labels are
weak supervision. Russian span labels are projected, not human annotations.
"""
from collections import Counter,defaultdict
import gzip,hashlib,json,os
from pathlib import Path
import re
import unicodedata

from tools.data_quality import document_keys
from tools.replay34 import development
from spanver.fact38 import checksum,segments,plain

ROOT=Path("out/transfer38")
D=Path("docs/reports/release38")
DATASET="https://huggingface.co/datasets/CMCenjoyer/ragbench-ru"
UPSTREAM="https://huggingface.co/datasets/galileo-ai/ragbench"
REVISION="4eeefd34887702f6c07e7ef0348ce2eddc90dd6b"
SHARDS={
'covidqa':'819a8e821f992e89a52ab785b3a427fd130edb10a1160223659bf85b37568a92',
'cuad':'23d124d505250d3607ddd3d1f93f0a64dce4450ebbd568a4064e87b3ac0dbc9f',
'delucionqa':'746065b788ce19bb3b6370a634e8e56df7080a8777b1a599de0ac8c3d987670e',
'expertqa':'787492949e73c8873620ac6b841ed8a0194130bf2a345e62fdd2367ca2e88fe7',
'hagrid':'ec83c7183b1ff483bbd83b6eafbf14674199d76385ddad71367e08dc9f3720bb',
'hotpotqa':'c7db7e57a7ca456ee165079148950b15c318bef8cab7fb2b04b0ecb9f43592da'}

def digest(v):
    return hashlib.sha256(v.encode("utf-8")).hexdigest()


def norm(v):
    return " ".join(unicodedata.normalize("NFC",v).casefold().split())


def signature(v):
    t=re.sub(r'\W+','',norm(v)).replace("ё","е")
    return "text:"+digest(t)


def project(answer,annotated,bad):
    parts=list(segments(answer))
    keys=[x[0]for x in annotated]
    if not bad:
        return []
    if not keys or not set(bad)<=set(keys) or len(set(keys))!=len(keys):
        return None
    if len(parts)!=len(keys):
        return None
    if min(j-i for i,j in parts)<6:
        return None
    # Skip potential many-to-one sentence translation or split headings.
    for (_,orig),(i,j) in zip(annotated,parts):
        if not orig or not .27<=(j-i)/len(orig)<=3.2:
            return None
    return [dict(start=i,end=j-1,type="unsupported_addition")for (i,j),k in zip(parts,keys) if k in bad]


def protections():
    """Use the repository's opaque block list only for exclusion."""
    r,v,f=development()
    fp=Path('data/protected_fingerprints.json')
    manifest=json.loads(Path('data/frozen_manifest.json').read_bytes())
    assert checksum(fp)==manifest['protected_fingerprints_sha256']
    keys=set()
    for g in json.loads(fp.read_bytes())["roles"].values():
        keys.update(g["document_keys"])
    for x in r+v:
        keys.update(document_keys(x))
        keys.add(signature(x["document_text"]))
        keys.add(signature(x["model_output"]))
    return keys


def write_obj(path,value):
    path.parent.mkdir(exist_ok=True,parents=True)
    path.write_bytes((json.dumps(value,ensure_ascii=False,allow_nan=False,indent=1,sort_keys=True)+'\n').encode())


def pack(name,rows):
    out=ROOT/(name+'.jsonl.gz')
    with out.open("wb") as raw,gzip.GzipFile(filename="",mode="wb",compresslevel=2,fileobj=raw,mtime=0) as z:
        for row in rows:
            z.write((json.dumps(row,ensure_ascii=False,separators=(',',':'),allow_nan=False,sort_keys=True)+'\n').encode())
    return dict(n=len(rows),sha256=checksum(out),bytes=out.stat().st_size,
        positives=sum(bool(x['spans'])for x in rows),spans=sum(len(x['spans'])for x in rows),
        by_domain={k:dict(n=len(g),positives=sum(bool(x['spans'])for x in g),
            spans=sum(len(x['spans'])for x in g),multiple=sum(len(x['spans'])>1 for x in g))
            for k in sorted(set(x['domain']for x in rows))for g in [[x for x in rows if x["domain"]==k]]})


def get(which):
    if which not in ("auxiliary","challenge","mixture","authored","parallel","paraphrase","diverse","contrast","rewrite","manual","manualval","workshop","russian","russianval","notes","notesval"):
        raise ValueError(which)
    path=ROOT/(which+'.jsonl.gz')
    metadata=D/("sources.json" if which in ("auxiliary","challenge","parallel") else "synthetic.json")
    if which in ("diverse","contrast"):metadata=D/"paired.json"
    if which=='rewrite':metadata=D/"contrastive.json"
    if which in ('manual','manualval'):metadata=D/'manual.json'
    if which=='workshop':metadata=D/'workshop.json'
    if which in ('russian','russianval'):metadata=D/'russian.json'
    if which in ('notes','notesval'):metadata=D/'writing.json'
    assert checksum(path)==json.loads(metadata.read_bytes())["outputs"][which]["sha256"]
    with gzip.open(path,"rt",encoding="utf8")as f:
        return [json.loads(line) for line in f]


def main():
    import duckdb
    store=Path(os.environ["SPANVER_BENCH_HOME"])
    ROOT.mkdir(exist_ok=True,parents=True)
    cx=duckdb.connect(config={'threads':'1','memory_limit':'768MB','allow_unsigned_extensions':'false',
                       'autoinstall_known_extensions':'false','autoload_known_extensions':'false'})
    block=protections()
    saved=set()
    rejected=Counter()
    pool=[]
    totals=Counter()
    for dom,sha in SHARDS.items():
        filename=store/(dom+".parquet")
        if checksum(filename)!=sha:
            raise ValueError("training shard checksum")
        query="""select response_ru,documents_sentences_ru,response_sentences,unsupported_response_sentence_keys
                from read_parquet(?)"""
        it=cx.execute(query,[str(filename)])
        while True:
            sample=it.fetchmany(128)
            if not sample:
                break
            for a,docs,orig,bad in sample:
                totals[dom]+=1
                if not a or not docs or not orig or bad is None:
                    rejected['missing']+=1
                    continue
                ans=a.strip()
                parts=[' '.join(t for _,t in doc if t).strip() for doc in docs if doc]
                parts=[p for p in parts if p]
                text='\n\n'.join(parts)
                if not 20<=len(ans)<=2400 or not 100<=len(text)<=30000 or '\0' in ans+text:
                    rejected['length']+=1
                    continue
                if len(re.findall(r'[а-яА-ЯёЁ]',ans))<.35*len(ans):
                    rejected['language']+=1
                    continue
                keys=set().union(*(document_keys(dict(document_text=p)) for p in parts+[text]))
                keys.update(signature(p)for p in parts+[text,ans])
                if not keys.isdisjoint(block):
                    rejected['overlap']+=1
                    continue
                ident=digest(norm(ans))
                if ident in saved:
                    rejected['duplicate']+=1
                    continue
                spans=project(ans,orig,bad)
                if spans is None:
                    rejected['projection']+=1
                    continue
                saved.add(ident)
                row=dict(domain=dom,document_text=text,model_output=ans,spans=spans)
                pool.append((digest("R38:"+norm(text)),row,keys))
        print(dom,totals[dom],len(pool),flush=True)
    # Fixed label-blind secondary stress split, purge every shared passage.
    pool.sort(key=lambda v:v[0])
    challenge=[r for h,r,k in pool if int(h[:8],16)%11==0]
    banned=set().union(*(k for h,r,k in pool if int(h[:8],16)%11==0))
    train=[r for h,r,k in pool if k.isdisjoint(banned)]
    rejected['cross_split_purge']=len(pool)-len(challenge)-len(train)
    # Balanced, economical subset for NLI. It is not a third validation set.
    grouped=defaultdict(list)
    for r in train:
        tag=(r['domain'],bool(r['spans']))
        if len(grouped[tag])<52 and len(r['model_output'])<=1150 and len(r['document_text'])<=17000:
            grouped[tag].append(r)
    parallel=[r for tag in sorted(grouped)for r in grouped[tag]]
    meta=dict(source=DATASET,original=UPSTREAM,revision=REVISION,license='CC-BY-4.0',raw=totals,
        train_file_template='{domain}/train-00000-of-00001.parquet',sha256=SHARDS,excluded=rejected,
        labels='English weak sentence labels projected by ordinal position under alignment checks',
        alignment='positives require 1:1 segmentation, length ratio 0.27..3.2, min 6 characters',
        grouping='SHA256 document partition modulo 11. Remove training rows sharing any component with challenge.',
        auxiliary_includes_parallel=True,outputs={})
    for role,subset in [('auxiliary',train),('challenge',challenge),('parallel',parallel)]:
        meta['outputs'][role]=pack(role,subset)
        print(role,len(subset),meta['outputs'][role]['positives'],meta['outputs'][role]['spans'],flush=True)
    assert sum(totals.values())==sum(rejected.values())+len(train)+len(challenge)
    write_obj(D/'sources.json',meta)


if __name__=='__main__':
    main()
