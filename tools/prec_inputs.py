"""Study 20. Convert trusted intervals, fail closed on ambiguous alignments."""
import hashlib,json,re,gzip,random
from collections import Counter,defaultdict
from pathlib import Path
from tools.mass_source import norm,tokens,digest,shingles,BASE as OUT
from tools.data_quality import document_keys
from tools.check_ranks import read
from tools.mass_annotate import valid
from spanver.v7_inputs import opaque_isolation

def lines(path):
    op=gzip.open if path.suffix=='.gz' else open
    with op(path,'rt',encoding='utf8') as f:
        for s in f:
            yield json.loads(s)

def span(a,l,h,kind):
    return dict(start=l,end=h,text=a[l:h+1],type=('contradiction' if kind=='Contradiction' else
            'omission' if kind in ('Partial','Missing','Oversight') else 'unsupported_addition'),type_src=kind)

def row(d,a,loc,group,key):
    spans=[span(a,l,h,t) for l,h,t in sorted(loc)]
    return dict(pair_id='ext20-'+digest(group+'|'+str(key))[:24],source_key=key,
        source_dataset=group,split='train',document_text=d,model_output=a,spans=spans,clean=not spans)

class Guard:
    def __init__(self):
        f=json.loads(Path('data/protected_fingerprints.json').read_text('utf8'))
        self.f=f
        self.banned=set().union(*(r['document_keys'] for r in f['roles'].values()))
        self.words=set()
        self.answers=set()
        self.questions=set()
        for r in read('train')+read('val')+list(lines(OUT/'mass-train.jsonl')):
            self.banned.update(document_keys(r))
            self.words.update(shingles(r['document_text']))
            self.answers.add(norm(r['model_output']))
            self.questions.add(norm(r.get('query_text','')))
    def blocked(self,d):
        return bool(document_keys(dict(document_text=d))&self.banned) or len(self.words&shingles(d))>=2
    def accept(self,r):
        a=r['model_output']
        d=r['document_text']
        if not valid(r) or not a.strip() or not d.strip() or not norm(a):
            return 'coord_or_blank'
        if norm(a) in self.answers:
            return 'answer_seen'
        return None

def write(tag,rows,guard,stats):
    assert len({x['pair_id'] for x in rows})==len(rows)
    assert len({norm(x['model_output']) for x in rows})==len(rows)
    assert all(valid(x) and x['split']=='train' and guard.accept(x) is None for x in rows)
    opaque_isolation(rows,guard.f)
    n=Counter(s['type_src'] for r in rows for s in r['spans'])
    lengths=sorted(len(z['text']) for r in rows for z in r['spans'])
    h=hashlib.sha256()
    with gzip.open(OUT/('prec-'+tag+'.jsonl.gz'),'wb',compresslevel=3) as out:
        for r in rows:
            b=(json.dumps(r,ensure_ascii=False,separators=(',',':'))+'\n').encode()
            h.update(b)
            out.write(b)
    details=dict(stats=stats,accepted=len(rows),documents=len({r['document_text'] for r in rows}),
           clean=sum(r['clean'] for r in rows),spans=len(lengths),types=n,sha256=h.hexdigest(),
           median_span=lengths[len(lengths)//2] if lengths else None,short=sum(t<=15 for t in lengths),
           long=sum(t>=100 for t in lengths))
    (OUT/f'prec-{tag}-stats.json').write_text(json.dumps(details,indent=1)+'\n','utf8')
    print(tag,len(rows),len(lengths),flush=True)

def rag(guard):
    source={r['source_id']:r for r in lines(OUT/'ext-source.jsonl')}
    stats=Counter()
    docs={}
    out=[]
    seen=set()
    for item in lines(OUT/'ext-resp.jsonl'):
        if item['split']!='train':
            continue
        stats['train']+=1
        sid=item['source_id']
        src=source[sid]
        tag=src['task_type']
        if tag not in ('Summary','QA'):
            stats['structured']+=1
            continue
        if item['quality']!='good':
            stats['quality']+=1
            continue
        p=src['source_info']
        d=p['passages'] if tag=='QA' else p
        a=item['response']
        if not 35<=len(a)<=1400 or not 100<=len(d)<=8000:
            stats['length']+=1
            continue
        if sid not in docs:
            docs[sid]=guard.blocked(d)
        if docs[sid]:
            stats['protected']+=1
            continue
        loc=[]
        error=None
        for s in item['labels']:
            if s.get('implicit_true') or s.get('due_to_null'):
                error='ambiguous'
                break
            l,b=s['start'],s['end']
            if not 0<=l<b<=len(a) or a[l:b]!=s['text']:
                error='offset'
                break
            loc.append((l,b-1,'Contradiction' if 'Conflict' in s['label_type'] else 'Unconfirmed'))
        if error:
            stats[error]+=1
            continue
        r=row(d,a,loc,'rag',tag+'-'+str(item['id']))
        err=guard.accept(r)
        if err or norm(a) in seen:
            stats[err or 'repeat']+=1
            continue
        seen.add(norm(a))
        out.append(r)
        stats['accepted_'+tag]+=1
    write('rag',out,guard,stats)

def numbers(s):
    return re.findall(r'\d+',s)
def sentences(a):
    return [(m.start(),m.end()-1,m.group()) for m in re.finditer(r'\S.*?(?:[.!?]+(?=\s+|$)|(?=$))',a)]

def rbr(guard):
    report={}
    seen=set()
    output=[]
    for tag in ('hotpotqa','hagrid','delucionqa','expertqa','covidqa','cuad','finqa'):
        stats=Counter()
        report[tag]=stats
        for ix,(i,q,a,docs,pieces,unsupported,adh,who) in enumerate(lines(OUT/f'ex20-{tag}.jsonl.gz')):
            stats['train']+=1
            if not a or not docs or not all(docs) or not pieces or not q or adh not in (0,1):
                stats['incomplete']+=1
                continue
            a=a.strip()
            if any(not x or len(x)!=2 or not x[1] for u in docs for x in u):
                stats['missing_parts']+=1
                continue
            blocks=[' '.join(t for name,t in u) for u in docs]
            d='\n\n'.join(blocks)
            if not 35<=len(a)<=1300 or not 170<=len(d)<=8500 or len(re.findall(r'[а-яё]',a,re.I))<.42*len(a):
                stats['size_language']+=1
                continue
            labels={x[0] for x in pieces}
            labels_bad=set(unsupported or [])
            if len(labels)!=len(pieces) or not labels_bad<=labels or bool(labels_bad)!=bool(adh==0):
                stats['label_conflict']+=1
                continue
            if norm(q) in guard.questions or norm(a) in seen or guard.blocked(d) or any(
                    document_keys(dict(document_text=s))&guard.banned for s in blocks):
                stats['overlap']+=1
                continue
            loc=[]
            if numbers(a)!=numbers(' '.join(x[1] for x in pieces)):
                stats['numbers_changed']+=1
                continue
            if labels_bad:
                if labels_bad==labels:
                    loc=[(0,len(a)-1,'Unconfirmed')]
                else:
                    units=sentences(a)
                    if len(units)!=len(pieces) or any(not (.48<len(x)/max(1,len(t))<2.1)
                        or numbers(x)!=numbers(t) or len(x)<12 for (_,_,x),(_,t) in zip(units,pieces)):
                        stats['alignment']+=1
                        continue
                    loc=[(l,h,'Unconfirmed') for (l,h,x),(name,t) in zip(units,pieces) if name in labels_bad]
            r=row(d,a,loc,'rbr',tag+'-'+str(ix))
            err=guard.accept(r)
            if err:
                stats[err]+=1
                continue
            seen.add(norm(a))
            output.append(r)
            stats['positive' if loc else 'negative']+=1
    write('rbr',output,guard,report)

def tydi(guard):
    # A human location in the document is evidence, never a negative response span.
    stats=Counter()
    out=[]
    seen=set()
    for k,d,q,z in lines(OUT/'ex20-tydi.jsonl.gz'):
        stats['train']+=1
        if len(z['text'])!=1 or len(z['answer_start'])!=1:
            stats['ambiguous']+=1
            continue
        l=z['answer_start'][0]
        gold=z['text'][0]
        if l<0 or d[l:l+len(gold)]!=gold or d.casefold().count(gold.casefold())!=1:
            stats['offset_or_repeated']+=1
            continue
        if not 250<=len(d)<=3000 or not 4<=len(gold)<=84 or not 24<=len(q)<=180 or not q.endswith('?') or not gold.strip():
            stats['size']+=1
            continue
        if guard.blocked(d) or norm(q) in guard.questions or norm(d) in seen:
            stats['overlap']+=1
            continue
        tok=next(((b,h,u) for b,h,u in sentences(d) if b<=l<=l+len(gold)-1<=h),None)
        if not tok or len(tok[2])<56 or len(tok[2])>420 or '\n' in tok[2]:
            stats['no_sentence']+=1
            continue
        v=int(digest(str(k))[:8],16)
        if v%5 in (0,1):
            a=tok[2] if v%2 else 'В тексте сказано следующее. '+tok[2]
            loc=[]
        elif v%5==2:
            a='В документе нет информации, позволяющей ответить на вопрос «'+q+'».'
            loc=[(0,len(a)-1,'Oversight')]
        else:
            m=re.fullmatch(r'(?:1[5-9]\d{2}|20[0-2]\d)',gold.strip())
            if not m or str(int(m[0])+1) in d:
                stats['no_safe_replacement']+=1
                continue
            a=tok[2].replace(gold,gold.replace(m[0],str(int(m[0])+1)))
            loc=[(0,len(a)-1,'Contradiction')]
        r=row(d,a,loc,'tydi',k)
        r.update(evidence_start=l,evidence_text=gold,query_text=q)
        err=guard.accept(r)
        if err or norm(a) in seen:
            stats[err or 'duplicate']+=1
            continue
        out.append(r)
        seen.update([norm(d),norm(a)])
    write('tydi',out,guard,stats)
if __name__=='__main__':
    guard=Guard()
    rag(guard)
    tydi(guard)
    rbr(guard)
