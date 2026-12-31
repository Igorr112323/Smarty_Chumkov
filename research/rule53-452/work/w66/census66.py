"""Descriptive census of open training annotations. No model outputs."""
from control66 import *
Counter=collections.Counter
wrd=re.compile(r'\S+')
num=re.compile(r'(?<!\w)\d+(?:[.,]\d+)?')
name=re.compile(r'(?<=\w)\s+([А-ЯЁ][а-яё]{2,})')
sent=re.compile(r'[.!?]+(?=\s|$)|\n+')
punct=' \r\n\t—."«»?!,;:()[]'
def group(length):
    for limit in (1,3,6,12,25,50,100,200):
        if length<=limit:return str(limit)
    return 'longer'
def report(rows):
    counts=Counter()
    for r in rows:
        a,d=r['model_output'],r['document_text']
        types=r['spans'];status='error'if types else'clean'
        counts['pairs']+=1;counts['source.'+r['source_dataset']]+=1;counts['status.'+status]+=1
        counts['spans.'+str(min(3,len(types)))]+=1
        p=status+'.'
        tokens=list(wrd.finditer(a));n=len(tokens);pieces=[s for s in sent.split(a)if s.strip()]
        counts[p+'words']+=n;counts[p+'sentences.'+str(min(5,len(pieces)))]+=1
        counts[p+'length.'+group(n)]+=1
        counts[p+'present']+=a.strip().casefold() in d.casefold()
        counts[p+'novel_number']+=bool(set(num.findall(a))-set(num.findall(d)))
        counts[p+'novel_name']+=bool(set(name.findall(a))-set(name.findall(d)))
        marked=set()
        for h in types:
            l,b=h['start'],h['end']
            assert 0<=l<=b<len(a)
            ids={i for i,w in enumerate(tokens)if l<=w.start()<=b or l<=w.end()-1<=b}
            marked|=ids
            counts['span_type.'+h['type']]+=1
            counts['span_words.'+group(len(ids))]+=1
            counts['span_chars']+=b-l+1
            counts['span_copied']+=a[l:b+1].casefold() in d.casefold()
            counts['span_initial']+=not a[:l].strip(punct)
            counts['span_final']+=not a[b+1:].strip(punct)
            counts['span_punct']+=a[b]in '.,!?;:'
            left=not a[:l].strip() or a[:l].rstrip()[-1]in '.!?,;:'
            right=not a[b+1:].strip() or a[b]in '.!?,;:' or a[b+1:].lstrip()[0]in '.!?,;:'
            unit='whole'if len(ids)==n else 'clause' if left and right else'part'
            counts['unit.'+unit]+=1
            counts['unit_digits.'+unit]+=bool(num.search(a[l:b+1]))
        counts['marked_tokens']+=len(marked)
        counts['all_positive']+=bool(n)and n==len(marked)
    counts['repeated_exact_pairs']=len(rows)-len({(r['model_output'],r['document_text'])for r in rows})
    return dict(counts)
def main():
    plan='bf63b90d31e5ffd9db294aea5429ee68beffd44ce4e852af8b543626e0639cea'
    pin(R/'structure/plan.md',plan)
    g,t,f,gids,prior=source()
    stats=report(g);a=report(t)
    assert stats['marked_tokens']==7498 and stats['pairs']==551 and stats['all_positive']==134
    result=dict(utc=now(),train_only=True,selection=False,stats=stats,registry=a,prior=prior['training'],origin=BASESHA,
      controller=sha(R/'control66.py'),census=sha(Path(__file__)),plan=plan)
    print('Train structures',seal(OUT/'structure.json',result))
if __name__=='__main__':main()
