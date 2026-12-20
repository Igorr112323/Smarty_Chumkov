"""Controlled, development-only evaluation of Russian evidence retrieval.

No NLI, no official score and no direct annotation of evidence sentences.
Only validation of context coverage, at identical character caps.
"""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import random
import re
import time

from spanver.context38 import retrieve
from spanver.fact38 import Source, Bag, checksum, segments, split_passages
from spanver.levels38 import GRAMMAR
from spanver.support38 import evidence
from tools.replay34 import development
from tools.corpus38 import get

REPORT=Path("docs/reports/release38/context-study.json")
NUMBER=re.compile(r"(?<![\w.,])\d{1,5}(?!\w|[.,]\d)")
PERSON=re.compile(r"(?<=\s)[А-ЯЁ][а-яё]{3,}(?!\w)")
ANAPHORA=re.compile(r"^(?:он|они|она|оно|их|его|е[её]|ими|с ним|у него|для них|"
                    r"в н[её]м|в ней|это(?:т|го|й|му|м)?|такие|здесь|поэтому)\b",re.I)
SPELLINGS="ноль один два три четыре пять шесть семь восемь девять десять одиннадцать двенадцать тринадцать четырнадцать пятнадцать шестнадцать семнадцать восемнадцать девятнадцать".split()
TYPES=("number_change","entity_change","number_spelled","linked","source_family")
BUDGETS=(420,630)
STRATEGIES=("top","bridge","linked")


def seed(text):
    return int.from_bytes(hashlib.sha256(("context-38-1\0"+text).encode()).digest()[:8],"little")


def passages_from(rows):
    raw={}
    for r in rows:
        doc=r["document_text"]
        if doc not in raw:
            raw[doc]=Source(doc)
    return raw


def testcases(rows,docs):
    """Choose a known target sentence and hard distractors, one case of each kind per document."""
    pool=defaultdict(list)
    provenance={}
    for r in rows:
        text=r["document_text"]
        if text not in provenance:
            provenance[text]=r["domain"]
            for j,p in enumerate(docs[text].passages):
                if 35<=len(p.text)<=280 and len(p.bag)>=3:
                    pool[r["domain"]].append((text,p))
    index=defaultdict(list)
    for domain,others in pool.items():
        for j,(_doc,p)in enumerate(others):
            for token in sorted(p.short):
                if len(token)>3:
                    index[domain,token].append(j)

    def rivals(doc,q,limit=17):
        group=provenance[doc]
        choices=pool[group]
        hits=Counter()
        for token in sorted(q.short):
            if len(token)>3:
                hits.update(index[group,token])
        order=[i for i,_ in hits.most_common(limit*4)]
        rng=random.Random(seed(q.text))
        if len(order)<limit*3:
            order+=rng.sample(range(len(choices)),min(len(choices),limit*3))
        seen=set()
        for i in order:
            identity,p=choices[i]
            if identity==doc or p.text in seen or p.text in docs[doc].full:
                continue
            seen.add(p.text)
            yield p
            if len(seen)>=limit:
                break

    def combine(required,query,others):
        # Keep each original block intact, move its position among independent distractors.
        blocks=["\n".join(required)]
        blocks.extend(p.text for p in others if p.text not in required)
        random.Random(seed(query)).shuffle(blocks)
        # A single delimiter everywhere avoids leaking the target block
        # through typography or separators that are absent between rivals.
        return Source("\n".join(blocks))

    for doc,src in docs.items():
        parts=src.passages
        breaks={0}
        count=0
        for paragraph in re.split(r"\n\s*\n",src.full):
            count+=sum(len(s)>=3 for s in split_passages(paragraph))
            breaks.add(count)
        order=sorted(range(len(parts)),key=lambda j:seed(parts[j].text))
        done=set()
        for j in order:
            p=parts[j]
            if len(done)==4:
                break
            if not 45<=len(p.text)<=255 or len(p.bag)<4:
                continue
            if "linked" not in done and j not in breaks and ANAPHORA.search(p.text):
                prev=parts[j-1].text
                if len(prev)>=30 and len(prev)+len(p.text)<410 and prev!=p.text:
                    others=list(rivals(doc,p))
                    if len(others)>=5:
                        required=[prev,p.text]
                        yield "linked",combine(required,p.text,others),p.text,required
                        done.add("linked")
            for typ,pattern in [("number_change",NUMBER),("entity_change",PERSON),("number_spelled",NUMBER)]:
                if typ in done:continue
                match=next((z for z in pattern.finditer(p.text)
                            if typ!="number_spelled" or 1<=int(z[0])<20),None)
                if not match:continue
                others=list(rivals(doc,p))
                if len(others)<5:continue
                if typ=="number_spelled":
                    replacement=SPELLINGS[int(match[0])]
                else:
                    # The distractor supplies the changed value. Retrieval should
                    # preserve the proposition even when that value is false.
                    options=[m[0]for q in others for m in pattern.finditer(q.text)
                             if m[0].casefold()not in p.text.casefold()]
                    if not options:continue
                    replacement=min(options,key=lambda w:abs(len(match[0])-len(w)))
                # Keep a local phrase, not the copied full sentence, whenever
                # the altered value has enough neighbouring content words.
                left=p.text.rfind(" ",0,max(match.start()-34,0))+1
                right=p.text.find(" ",match.end()+34)
                if right<0:right=len(p.text)
                query=p.text[left:match.start()]+replacement+p.text[match.end():right]
                if len(Bag(query,src.parser).bag)<3:continue
                yield typ,combine([p.text],query,others),query,[p.text]
                done.add(typ)

    # Weak proxy: a clean answer should retain a passage from its own
    # source, even after same-domain competitor passages are inserted.
    seen=set()
    for r in rows:
        doc=r["document_text"]
        if r["spans"] or doc in seen:continue
        src=docs[doc]
        answer=r["model_output"]
        options=[answer[a:b]for a,b in segments(answer)
                 if b-a>=24 and not answer[a:b].endswith("?") and not GRAMMAR["abstain"].search(answer[a:b])]
        if not options:continue
        query=max(options,key=len)
        q=Bag(query,src.parser)
        if len(q.bag)<3:continue
        others=list(rivals(doc,q,12))
        if len(others)<5:continue
        targets=[p.text for p in src.passages if len(p.text)>=24]
        if not targets:continue
        seen.add(doc)
        yield "source_family",combine(targets,query,others),query,targets


def stats(c):
    n=c['n']
    if not n:
        return dict(n=0)
    return dict(n=n,hits=c['hits'],misses=n-c['hits'],rate=c['hits']/n,
                uncut_hits=c['uncut_hits'],first=c['first'],first_rate=c['first']/n,
                total_chars=c['total_chars'],over_cap_before_trim=c['over_cap'],
                cpu_ns=c['cpu_ns'],mean_ms=c['cpu_ns']/n/1.e6)


def run(rows):
    docs=passages_from(rows)
    counts=defaultdict(Counter)
    lengths=defaultdict(Counter)
    transitions=defaultdict(Counter)
    for kind,src,q,targets in testcases(rows,docs):
        lengths[kind]['cases']+=1
        lengths[kind]['over_2000']+=int(len(src.full)>2000)
        lengths[kind]['chars']+=len(src.full)
        for cap in BUDGETS:
            outcomes={}
            for strategy in STRATEGIES:
                t=time.process_time_ns()
                if strategy=="linked":
                    context=retrieve(src,q,cap)
                    assert len(context)<=cap
                else:
                    context=evidence(src,q,round(cap/2.1),"bridge"if strategy=="bridge"else "short")
                elapsed=time.process_time_ns()-t
                result=counts[cap,kind,strategy]
                metric=any if kind=="source_family"else all
                clipped=context[:cap]
                ok=metric(s in clipped for s in targets)
                outcomes[strategy]=ok
                result.update(n=1,hits=int(ok),uncut_hits=int(metric(s in context for s in targets)),
                        over_cap=int(len(context)>cap),total_chars=len(clipped),cpu_ns=elapsed,
                        first=int(any(clipped.startswith(s)for s in targets)))
            event=('both' if outcomes['bridge'] else 'new_only')if outcomes['linked']else (
                  'bridge_only' if outcomes['bridge']else 'neither')
            transitions[cap,kind][event]+=1
    output={}
    for cap in BUDGETS:
        by_kind={}
        for typ in TYPES:
            by_kind[typ]={strategy:stats(counts[cap,typ,strategy])for strategy in STRATEGIES}
            by_kind[typ]['paired']=dict(transitions[cap,typ])
        output[str(cap)]=by_kind
    return dict(docs=len(docs),pairs=len(rows),source_lengths=lengths,budgets=output)


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--train-only',action='store_true')
    args=parser.parse_args()
    train,val,_=development()
    sets=[('train',train)]
    if not args.train_only:
        sets.extend([('val',val),('authored',get('authored'))])
    log=dict(purpose="Context coverage proxy on development only. Not a contractual F1 or FPR.",
         inputs="Only pinned train, val and original authored scenarios. No cross-split distractors.",
         caps=list(BUDGETS),strategy=dict(top="prior top passage",bridge="support38 bridge",linked="context38 retrieve"),
         sampling="One case per document and construction when possible. Rival passages selected by shared 5-character prefixes within a source domain. The twelve authored documents share one pool as they each have their own domain. Rival positions are shuffled by a deterministic hash of query text.",
         controls=dict(
            number_change="Change one written number to a rival's number while preserving up to about 34 characters of neighbouring context to either side.",
            entity_change="Replace one capitalized token after whitespace by a rival capitalized token. A heuristic, not an entity annotation.",
            number_spelled="Rewrite one integer 1..19 in words. Grammar can be unnatural.",
            linked="Retrieve an extracted sentence beginning with an anaphoric cue and its predecessor. Neighbourhood is only a proxy for coreference.",
            source_family="A source of a clean non-refusal answer should be present among competitors. The exact evidence may differ from the retrieved sentence."),
         metrics="hits counts cases with all complete original target passages in the first cap characters of the context, or at least one passage of the target document for source_family. rate=hits/n. first=cases starting with one target passage. uncut_hits also credits passages beyond the budget. New_only and bridge_only count paired gains and losses.",
         limitations="High lexical overlap for controlled changes. Answer level grounding and downstream NLI must be evaluated separately. Examples sharing a document or a competitor are dependent. CPU clock includes index construction for the first call and reuse on the second.",
         version={p:checksum(p)for p in ('spanver/context38.py','spanver/fact38.py','spanver/support38.py','tools/context_trial38.py')},sets={})
    for label,rows in sets:
        out=run([dict(row,domain='authored')for row in rows] if label=='authored'else rows)
        log['sets'][label]=out
        for cap,types in out['budgets'].items():
            for kind,item in types.items():
                if not item['linked']['n']:continue
                print(label,cap,kind,item['linked']['n'],[item[x]['hits'] for x in STRATEGIES],
                      'paired',item['paired'],flush=True)
    if not args.train_only:
        REPORT.write_bytes((json.dumps(log,ensure_ascii=False,allow_nan=False,sort_keys=True,indent=1)+'\n').encode('utf-8'))
        print(REPORT,checksum(REPORT))


if __name__=='__main__':main()
