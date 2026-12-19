"""Structural checks without prediction. Output never contains held text or IDs."""
import ast
import hashlib
import json
import re
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

def read(p):
    return json.loads(Path(p).read_text('utf8'))

def digest(text):
    return hashlib.sha256(text.encode('utf8')).hexdigest()

def norm(text):
    return ' '.join(unicodedata.normalize('NFC', text).casefold().split())

def info(p):
    counts=Counter()
    groups=defaultdict(list)
    sets=defaultdict(set)
    sources=defaultdict(Counter)
    for line in Path(p).read_text('utf8').splitlines():
        if not line.strip():
            continue
        row=json.loads(line)
        answer=row['model_output']
        doc=row['document_text']
        split=row.get('split','?')
        source=row.get('source_dataset','original')
        groups[split].append(row['pair_id'])
        sets[split].add(digest(norm(doc)))
        sources[source]['n']+=1
        counts['rows']+=1
        last=-1
        for s in sorted(row.get('spans',[]),key=lambda x:x['start']):
            a,b=s['start'],s['end']
            counts['spans']+=1
            sources[source]['spans']+=1
            if type(a)!=int or type(b)!=int or not 0<=a<=b<len(answer):
                counts['bounds']+=1
                continue
            if a<=last:
                counts['overlaps']+=1
            last=max(last,b)
            if 'text' not in s:
                counts['missing_text']+=1
            elif answer[a:b+1]!=s['text']:
                counts['text_mismatch']+=1
    return dict(counts=counts,source=sources,splits={k:len(v) for k,v in groups.items()},
                shared_normalized_documents={x+'/'+y:len(sets[x]&sets[y]) for x in sets for y in sets if x<y},
                sha256=hashlib.sha256(Path(p).read_bytes()).hexdigest()),sets

def metrics(v):
    a,b,c,d=v
    def div(x,y):
        return x/y if y else None
    return dict(raw=v,precision=div(a,a+b),recall=div(a,a+c),f1=div(2*a,2*a+b+c),
                fpr=div(b,b+d) if d is not None else None)

def recalc():
    base=Path('docs/reports')
    results={}
    for name in ['p11-teacher-full5','p12-p13-full5','p25-full5','p26-val-result','p27-full5','p53-factmap-full5','p54-factmap-v2-full5']:
        x=read(base/(name+'.json'))
        out={}
        for k,v in x.get('pooled',{}).items():
            if isinstance(v,dict) and 'counts' in v and len(v['counts'])==7:
                raw=v['counts']
                z={'span':metrics(raw[:3]+[None]),'token':metrics(raw[3:])}
                if 'pair_counts' in v:
                    z['answer']=metrics(v['pair_counts'])
                if all(k in f.get('arms',{}) for f in x['folds']):
                    z['sum_matches']=all([sum(vals) for vals in zip(*(f['arms'][k][field] for f in x['folds']))]==v[field] for field in ('counts','pair_counts') if field in v)
                z['delta_f1']=z['span']['f1']-v['span_f1'] if 'span_f1' in v else None
                z['delta_token_fpr']=z['token']['fpr']-v['token_fpr'] if 'token_fpr' in v else None
                out[k]=z
            elif isinstance(v,list) and len(v)==4 and k in ['answer','span','token']:
                out[k]=metrics(v)
                out[k]['sum_matches']=all(sum(f[k][j] for f in x['folds'])==a for j,a in enumerate(v) if a is not None)
        if out:
            results[name]=out
    val=read(base/'v6-final-evidence/val.json')['VAL']
    results['v6-val']={key:metrics([val[key][t] for t in ['tp','fp','fn','tn']]) for key in ('span_level','token_level','pair_existence','fragment_candidate_level')}
    return results

def main():
    audit={}
    files=['gold','gold1200','gold1200_v2','gold1200_v3','gold_v3','mfava_train_v3','ru_clause_gen_v19']
    sets={}
    for file in ['artifacts/'+f+'.jsonl' for f in files]+['out/data/train.jsonl','out/data/val.jsonl']:
        audit[file],sets[file]=info(file)
        print(file,audit[file]['counts'],audit[file]['splits'],audit[file]['shared_normalized_documents'],flush=True)
    print(audit['out/data/train.jsonl']['source'])
    split=sets['artifacts/gold1200_v3.jsonl']
    groups={'train':sets['out/data/train.jsonl']['train'],'val':sets['out/data/val.jsonl']['val'],'held':split['test']|split['extra']}
    audit['current_overlap']={k+'/'+q:len(v & groups[q]) for k,v in groups.items() for q in groups if k<q}
    tree={}
    for path in sorted(x for folder in ('tools','tests','spanver') for x in Path(folder).rglob('*.py')):
        t=path.read_text('utf-8-sig')
        z=ast.parse(t)
        tree[path.as_posix()]=[len(t.splitlines()),sum(isinstance(n,ast.FunctionDef) for n in ast.walk(z))]
    audit['python']={'files':len(tree),'lines':sum(x[0] for x in tree.values()),'functions':sum(x[1] for x in tree.values())}
    audit['historical']=recalc()
    print(audit['current_overlap'],audit['python'],list(audit['historical']))
    Path('out/independent.json').write_text(json.dumps(audit,ensure_ascii=False,indent=2)+'\n','utf8',newline='\n')

if __name__=='__main__':
    main()
