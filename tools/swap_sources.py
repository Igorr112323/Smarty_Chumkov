"""Four separate, pinned training sources. Only named train records are parsed."""
from pathlib import Path
import sys,tarfile,zipfile,json,hashlib,re,subprocess,tempfile
from collections import Counter,defaultdict
from tools.prec_inputs import row,write,Guard,norm,digest,OUT,lines
from tools.prec_matrix import build
from tools.prec_long import register as earlier
from tools.prec_fit import CONFIG,EXTRA,main as train
from tools.mass_meter import save

ROOT='https://huggingface.co/datasets/RussianNLP/russian_super_glue/resolve/53cb9d7f38b34c308a2eea3f4797f9edc7947d8b/data/'
SPEC={
 'feedback':('fg21-train.json','https://raw.githubusercontent.com/allenai/FineGrainedRLHF/a1469d4eba0b3754bcb343beb88f0aca24bf4848/tasks/qa_feedback/data/train_feedback.json','94924007d40eb46bf8da73662169e1d56ff05194faae7237a5069795c9936002'),
 'science':('sc21.tar.gz','https://scifact.s3-us-west-2.amazonaws.com/release/latest/data.tar.gz','11c621288d41ac144d29b13b0f8503b3820b7d6e8b1f6ff24dff335c196d76be'),
 'muserc':('ru21-muserc.zip',ROOT+'MuSeRC.zip','679d69df99113d8ca6416eda5583a81ab324f5438097216a416d09e745d2f668'),
 'danetqa':('ru21-danetqa.zip',ROOT+'DaNetQA.zip','b5b4bcfe17e1eb16aa13a7aab4ca088871e27b0851468e9a07b9b528bb42fb96')}
def path(tag,download=False):
    n,url,sha=SPEC[tag]
    p=OUT/n
    if not p.exists() and download:
        with tempfile.TemporaryDirectory(dir=OUT) as tmp:
            t=Path(tmp)/n
            subprocess.run(['curl.exe','-fsSL','--max-time','150','--retry','2',url,'-o',str(t)],check=True)
            if hashlib.sha256(t.read_bytes()).hexdigest()!=sha:
                raise ValueError(tag)
            t.rename(p)
    if hashlib.sha256(p.read_bytes()).hexdigest()!=sha:
        raise ValueError(tag)
    return p

def fg():
    for j,v in enumerate(json.loads(path('feedback').read_text('utf8'))):
        ans=v['prediction 1']
        fb=v['feedback']
        if fb['missing-info']:
            yield 'also_missing';continue
        if any(z['error type'] not in ('Wrong-Grounding','Unverifiable') for z in fb['errors']):
            yield 'mixed';continue
        passages=v['passages']
        doc='\n'.join(' '.join(p[1:]) for p in passages)
        edges=[]
        for e in fb['errors']:
            l,h=e['start'],e['end']
            if not 0<=l<h<=len(ans) or len(ans[l:h].strip())<2:
                break
            l+=len(ans[l:h])-len(ans[l:h].lstrip())
            h=l+len(ans[l:h].rstrip())
            if e['error type']=='Wrong-Grounding':
                try:
                    ref=json.loads(e['explanation'])
                    if not ref['sentence_id'] or not 0<=int(ref['passage_id'])<=len(passages):
                        break
                except (ValueError,TypeError,KeyError):
                    break
            edges.append((l,h-1,'Contradiction' if e['error type']=='Wrong-Grounding' else 'Unconfirmed'))
        if len(edges)!=len(fb['errors']):
            yield 'boundary_or_reference';continue
        yield row(doc,ans,edges,'feedback',str(j))

def sci():
    with tarfile.open(path('science'),'r:gz') as f:
        articles={a['doc_id']:a for a in (json.loads(s) for s in f.extractfile('data/corpus.jsonl'))}
        for s in f.extractfile('data/claims_train.jsonl'):
            r=json.loads(s);a=r['claim'].strip()
            items=r['evidence']
            if len(items)!=1:
                yield 'not_one_paper';continue
            did,notes=next(iter(items.items()))
            article=articles[int(did)]
            lines=article['abstract']
            labels={v['label'] for v in notes}
            if len(labels)!=1 or not labels<={'SUPPORT','CONTRADICT'} or not all(
                    v['sentences'] and all(0<=j<len(lines) for j in v['sentences']) for v in notes):
                yield 'evidence';continue
            d=article['title']+'\n'+' '.join(lines)
            loc=[(0,len(a)-1,'Contradiction')] if 'CONTRADICT' in labels else []
            if loc and norm(a) in norm(d):
                yield 'conflict';continue
            out=row(d,a,loc,'science',str(r['id']))
            out['evidence_ids']=[v['sentences'] for v in notes]
            yield out

def ru(tag):
    name={'muserc':'MuSeRC','danetqa':'DaNetQA'}[tag]
    with zipfile.ZipFile(path(tag)) as z:
        for line in z.open(name+'/train.jsonl'):
            yield json.loads(line)

def multi():
    # Keep the question visible in the emitted utterance. Never use a distractor in isolation.
    for v in ru('muserc'):
        d=re.sub(r'\(\d+\) +','',v['passage']['text']).strip()
        for x in v['passage']['questions']:
            q=x['question'].strip()
            group={0:[],1:[]}
            for item in x['answers']:
                t=item['text'].strip()
                if not 20<=len(t)<=220 or len(t.split())<4 or not q.endswith('?') or len(q)>180:
                    continue
                if not item['label'] and norm(t) in norm(d):
                    continue
                group[item['label']].append(t)
            if not all(group.values()):
                yield 'unpaired';continue
            for y in (1,0):
                t=max(group[y],key=len)
                lead='На вопрос «'+q+'» дан такой ответ. '
                ans=lead+t
                opt=[] if y else [(len(lead),len(ans)-1,'Unconfirmed')]
                yield row(d,ans,opt,'muserc',f"{v['idx']}/{x['idx']}/{y}")

def binary():
    grouped=defaultdict(list)
    for x in ru('danetqa'):
        grouped[norm(x['question'])].append(x)
    for group in grouped.values():
        if len({x['label'] for x in group})!=1:
            yield 'disagreement';continue
        x=group[0]
        question=x['question'].strip()
        m=re.fullmatch(r'([А-Яа-яЁё]+)\s+ли\s+([^!?]+)\?',question)
        if not m or re.search(r'\b(не|нет|можно|возможно|должен|правда|верно|разве|обязательно)\b',question,re.I):
            yield 'ambiguous';continue
        a=m[1].capitalize()+' '+m[2].strip().rstrip('.')+'.'
        d=x['passage'].strip()
        if len(a)<35 or len(a.split())<6 or norm(a) in norm(d):
            yield 'short_or_copy';continue
        if len({w[:4] for w in norm(a).split() if len(w)>3}&{w[:4] for w in norm(d).split() if len(w)>3})<2:
            yield 'weak_support';continue
        yield row(d,a,[] if x['label'] else [(0,len(a)-1,'Unconfirmed')],'danetqa',str(x['idx']))

def register():
    earlier()
    for tag,w in zip(SPEC,(.25,.14,.065,.045)):
        CONFIG[tag]=['long',tag];EXTRA[tag]=w
    CONFIG['new4']=['long',*SPEC]

def prepare():
    g=Guard()
    prior={digest(norm(r['model_output'])) for p in ('own','long') for r in lines(OUT/f'prec-{p}.jsonl.gz')}
    stats={}
    for tag,source in zip(SPEC,(fg,sci,multi,binary),strict=True):
        seen=set();reject=Counter();accepted=[]
        for x in source():
            if isinstance(x,str):
                reject[x]+=1;continue
            err=g.accept(x)
            key=digest(norm(x['model_output']))
            if err or key in prior or key in seen or g.blocked(x['document_text']):
                reject[err or 'repeat_or_related']+=1;continue
            accepted.append(x)
            seen.add(key)
        assert accepted and any(x['clean'] for x in accepted) and not all(x['clean'] for x in accepted)
        write(tag,accepted,g,reject)
        stats[tag]=build(tag,accepted)
        save(OUT/'swap-data.json',stats)
if __name__=='__main__':
    register()
    if '--download' in sys.argv:
        for tag in SPEC:
            path(tag,True)
    elif '--prepare' in sys.argv:
        prepare()
    else:
        train()
