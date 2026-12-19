"""Select independent Russian text for the 19th study. No protected texts or labels."""
import re,csv,json,hashlib
from pathlib import Path
from collections import Counter,defaultdict
from tools.data_quality import document_keys,normalized
from tools.check_ranks import read

SOURCE='https://huggingface.co/datasets/MTS-AI-SearchSkill/MTSBerquad/resolve/820d348dce44090daad20c5d0562f33ec8168dbb/MTSBerquad_LFQA_Dataset_Pretty.csv'
EXPECTED='358a9657a2f9e274b7bd7be779ec3a73ee40524cc710436d9e2a0b3a9adaed36'
BASE=Path('out')
def digest(t):
    return hashlib.sha256(t.encode()).hexdigest()
def tokens(t):
    return re.findall(r'[а-яa-z0-9]+',t.lower().replace('ё','е'))
def norm(t):
    return ' '.join(tokens(t))
def clean(t):
    return re.sub(r'\s+',' ',re.sub(r'\[\d{1,3}\]','',t)).strip()
def shingles(t,n=9):
    w=tokens(t)
    return {' '.join(w[j:j+n]) for j in range(len(w)-n+1)}
def prepare():
    path=BASE/'mtseq.csv'
    assert hashlib.sha256(path.read_bytes()).hexdigest()==EXPECTED
    bydoc=defaultdict(list)
    with path.open(encoding='utf-8-sig',newline='') as stream:
        for i,r in enumerate(csv.DictReader(stream),1):
            bydoc[r['context']].append((i,clean(r['question']),clean(r['answer'])))
    # Use opaque exclusion metadata, never inspect the corresponding examples.
    roles=json.loads(Path('data/protected_fingerprints.json').read_text('utf8'))['roles']
    banned=set().union(*(r['document_keys'] for r in roles.values()))
    blocked,queries,answers=set(),set(),set()
    records=read('train')+read('val')
    for r in records:
        banned.update(document_keys(r))
        blocked.update(shingles(clean(r['document_text'])))
        queries.add(norm(r.get('query_text') or ''))
        answers.add(norm(r['model_output']))
    stats=Counter(raw_documents=len(bydoc),source_rows=sum(map(len,bydoc.values())))
    chosen=[]
    for text,entries in sorted(bydoc.items(),key=lambda pair:digest(pair[0])):
        doc=clean(text)
        if (document_keys(dict(document_text=text))|document_keys(dict(document_text=doc)))&banned:
            stats['blocked_key']+=1
            continue
        parts=shingles(doc)
        if len(parts&blocked)>=2:
            stats['similar_source']+=1
            continue
        if any(norm(q) in queries and len(q)>=20 for i,q,a in entries):
            stats['repeat_question']+=1
            continue
        if not 300<=len(doc)<=2200 or len(re.findall('[а-яА-Я]',doc))<.5*len(doc):
            stats['source_size']+=1
            continue
        pairs=[]
        for i,q,a in entries:
            if norm(a) in answers or norm(q) in queries or not q.endswith('?') or not 20<len(q)<240:
                continue
            if not 35<=len(a)<=450 or not a.endswith(('.','!')) or 'нет информац' in a.lower() or 'http' in a or '?' in a:
                continue
            if re.search(r'[<>{}\[\]]|\.{3}',a) or a.count('(')!=a.count(')') or a.count('«')!=a.count('»'):
                continue
            # Reject unexpected names, dates and severe lexical divergence before semantic review.
            roots=lambda s:{w[:5] for w in tokens(s) if len(w)>3}
            bag=roots(a)
            if len(bag)<3 or len(bag&roots(doc))<.68*len(bag):
                continue
            if set(re.findall(r'\d+',a))-set(re.findall(r'\d+',doc)):
                continue
            if any(norm(a)==norm(u) or norm(q)==norm(v) for _,v,u in pairs):
                continue
            pairs.append((i,q,a))
        if not pairs:
            stats['no_evidence']+=1
            continue
        blocked.update(parts)
        queries.update(norm(q) for _,q,a in pairs)
        answers.update(norm(a) for _,q,a in pairs)
        chosen.append([doc,pairs])
    stats['documents']=len(chosen)
    stats['claims']=sum(len(v) for _,v in chosen)
    stats['at_least_two']=sum(len(v)>1 for _,v in chosen)
    return chosen,dict(stats)
def main():
    chosen,stats=prepare()
    (BASE/'mass-source.jsonl').write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in chosen),'utf8')
    (BASE/'mass-source-stats.json').write_text(json.dumps(stats,indent=1)+'\n','utf8')
    print(stats)
if __name__=='__main__':
    main()
