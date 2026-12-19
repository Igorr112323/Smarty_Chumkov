"""Reconstruct labels from the visible answer, the requested facts and their sources."""
import argparse,difflib,hashlib,json,re
from collections import Counter
from pathlib import Path
from tools.mass_source import BASE,norm,digest,shingles
from tools.mass_annotate import BUDGET,MIN,stems,compose,valid,claims,stable
from tools.data_quality import document_keys
from spanver.v7_inputs import opaque_isolation
from tools.check_ranks import read

def second(d,q,answer,facts):
    requested=[(u,a) for _,u,a in facts if u in q]
    if not requested or len(requested)!=len(set(a for _,a in requested)):
        return None
    lines=answer.split('\n')
    evidence=stems(d)
    def mark(l,h,typ,src):
        return dict(start=l,end=h,text=answer[l:h+1],type=typ,type_src=src)
    def all_of(typ):
        return [mark(0,len(answer)-1,'omission',typ)]
    targets=[a for _,a in requested]
    if len(lines)==1:
        if q in answer and re.search(r'\b(не даёт|нет данных|нельзя ответить|нет сведений)\b',answer):
            if not stems(q)&evidence and not stems(targets[0])&evidence:
                return []
            if not stems(q)&evidence:
                return None
            return all_of('Oversight')
        if answer in {a for _,u,a in facts if u not in q} and answer not in targets:
            if len(stems(q)&stems(answer))<=.5*len(stems(q)):
                return all_of('Missing')
            return None
    if len(lines)<len(targets):
        if len(lines)+1==len(targets) and set(lines)<set(targets):
            missing=next(a for a in targets if a not in lines)
            if stems(missing)-stems(answer)-stems(q):
                return all_of('Partial')
        return None
    spans=[]
    offset=0
    for line in lines:
        left=offset
        right=left+len(line)-1
        offset=right+2
        if line in targets:
            targets.remove(line)
            words=stems(line)
            if len(words-evidence)>=3 and 2*len(words&evidence)<len(words):
                spans.append(mark(left,right,'unsupported_addition','Unconfirmed'))
            continue
        tokens=lambda s:list(re.finditer(r'\w+|[^\w\s]',s))
        words=lambda s:[t[0].lower() for t in tokens(s)]
        match=lambda s:difflib.SequenceMatcher(None,words(s),words(line),autojunk=False)
        closest=max(targets,key=lambda t:match(t).ratio(),default='')
        if not closest or match(closest).ratio()<.60:
            if (set(re.findall(r'\d+',line))-set(re.findall(r'\d+',d))) and len(stems(line)-evidence)>=3:
                spans.append(mark(left,right,'unsupported_addition','Unconfirmed'))
                continue
            return None
        targets.remove(closest)
        diff=[op for op in match(closest).get_opcodes() if op[0]!='equal']
        if len(diff)!=1:
            return None
        what,a,b,i,j=diff[0]
        if j!=i+1:
            return None
        token=tokens(line)[i]
        new=token.group()
        pos=token.start()
        if what=='replace' and (new.isdigit() or (new.istitle() or new.isupper()) and new.lower() not in ('можно','нельзя','запрещено','запрещается','необязательно')):
            if new.lower() in words(d):
                return None
            spans.append(mark(left+pos,left+token.end()-1,'number' if new.isdigit() else 'entity','Contradiction'))
        else:
            head=words(closest)[a]
            modal=head in 'может могут можно должен должна должны нельзя разрешено допускается необходимо обязан обязаны'.split()
            if not modal and new.lower()!='не':
                return None
            units=[(l,h) for l,h,t in claims(line) if l<=pos<=h]
            if len(units)!=1:
                return None
            l,h=units[0]
            spans.append(mark(left+l,left+h,'scope' if modal else 'contradiction','Contradiction'))
    return None if targets else spans

def build(preview=False):
    raw=[json.loads(s) for s in (BASE/'mass-source.jsonl').read_text('utf8').splitlines()]
    checks=[json.loads(s) for s in (BASE/'mass-reviewed.jsonl').read_text('utf8').splitlines() if s.endswith(']')]
    if not preview:
        assert len(checks)==len({s[0] for s in checks})==2800
    fingerprints=json.loads(Path('data/protected_fingerprints.json').read_text('utf8'))
    banned=set().union(*(z['document_keys'] for z in fingerprints['roles'].values()))
    forbidden=set()
    ngrams=set()
    for row in read('train')+read('val'):
        banned.update(document_keys(row))
        forbidden.add(norm(row['model_output']))
        ngrams.update(shingles(row['document_text']))
    usable={}
    rejected=Counter()
    for k,key,v in checks:
        doc,facts=raw[k]
        assert digest(doc)==key
        scores=dict(v)
        qa=[f for f in facts if scores.get(f[0],1)<=.40]
        if qa:
            usable[k]=(doc,qa)
    dataset=[]
    trace=[]
    seen=set()
    reasons=[]
    dist=Counter()
    for kind,count in BUDGET.items():
        for k,(doc,qa) in usable.items():
            if dist[kind]==count:
                break
            if k in seen:
                continue
            donor=None
            if kind=='valid_refusal':
                # Negative control. Ask about a different topic, never reuse the donor.
                for j,(_,other) in reversed(usable.items()):
                    if j==k or j in seen:
                        continue
                    eligible=[p for p in other if not ((stems(p[1])|stems(p[2]))&stems(doc))
                              and len(stems(p[1]))>=4 and re.search(r'\b[А-ЯЁ][а-яё]{3,}',p[1][1:])]
                    if eligible:
                        qa=eligible[:1]
                        donor=j
                        break
                if donor is None:
                    continue
            r=compose(doc,qa,kind)
            if not r:
                continue
            seen.add(k)
            if donor is not None:
                seen.add(donor)
                r["question_source_sha256"]=digest(usable[donor][0])
            d=r['document_text']
            a=r['model_output']
            labels=second(d,r['query_text'],a,qa)
            problem=None
            if labels!=r['spans']:
                problem='disagreement'
            elif not valid(r):
                problem='coordinates'
            elif document_keys(r)&banned or norm(a) in forbidden or len(ngrams&shingles(d))>=2:
                problem='duplicate'
            if problem:
                rejected[problem]+=1
                reasons.append([k,kind,problem])
                continue
            # Preserve character offsets. Vary only the whitespace joining the units.
            if stable('spacing'+doc)%4:
                r['model_output']=a.replace('\n',' ')
                for s in r['spans']:
                    s['text']=s['text'].replace('\n',' ')
            assert valid(r)
            banned.update(document_keys(r))
            ngrams.update(shingles(d))
            forbidden.add(norm(a))
            dist[kind]+=1
            dataset.append(r)
            trace.append([k,kind,[j for j,u,v in qa],donor])
    opaque_isolation(dataset,fingerprints)
    spans=[s for r in dataset for s in r['spans']]
    blob=''.join(json.dumps(r,ensure_ascii=False,separators=(',',':'))+'\n' for r in dataset).encode()
    report=dict(documents_reviewed=len(checks),evidence_checks=sum(len(z[2]) for z in checks),
        rejected_support=sum(p>.4 for k,h,v in checks for j,p in v),with_evidence=len(usable),
        pairs=len(dataset),classes=dict(dist),quarantine=dict(rejected),
        spans=len(spans),types=dict(Counter(s['type_src'] for s in spans)),
        short_le15=sum(len(s['text'])<=15 for s in spans),long_ge100=sum(len(s['text'])>=100 for s in spans),
        sha256=hashlib.sha256(blob).hexdigest())
    print(report,flush=True)
    stem='mass-preview' if preview else 'mass'
    (BASE/f'{stem}-train.jsonl').write_bytes(blob)
    (BASE/f'{stem}-index.json').write_text(json.dumps(dict(selected=trace,excluded=reasons),separators=(',',':'))+'\n','utf8')
    (BASE/f'{stem}-qc.json').write_text(json.dumps(report,indent=1)+'\n','utf8')
    if not preview:
        assert len(dataset)>=MIN and set(dist)==set(BUDGET)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--preview',action='store_true')
    build(p.parse_args().preview)
