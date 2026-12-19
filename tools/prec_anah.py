"""Additional bilingual source. Preserve original evidence documents and English sentence order."""
import re,json,hashlib
from collections import Counter
from tools.prec_inputs import OUT,Guard,row,write,lines,norm,sentences,digest
from tools.prec_matrix import build

def main():
    guard=Guard()
    used={digest(norm(r['model_output'])) for tag in ('rag','rbr','tydi','own') for r in lines(OUT/f'prec-{tag}.jsonl.gz')}
    selected=[]
    stats=Counter()
    tags={'<Hallucination> None':None,'<Hallucination> Unverifiable':'Unconfirmed',
          '<Hallucination> Contradictory':'Contradiction'}
    for tag in ('event','location','person','thing'):
        for j,r in enumerate(lines(OUT/f'anah-{tag}.jsonl')):
            if r['language']!='en':
                stats['non_english_topics']+=1
                continue
            d='\n'.join(r['documents'])
            blocked=not 400<=len(d)<=18000 or guard.blocked(d)
            for m in ('GPT3.5_answers_D','InternLM_answers'):
                for i,(a,ann) in enumerate(zip(r[m],r['human_'+m+'_ann'],strict=True)):
                    stats['english_answers']+=1
                    if blocked or not a or not 45<=len(a)<=1200:
                        stats['size_or_overlap']+=1
                        continue
                    a=a.strip()
                    labs=[s.split('\n')[0].strip() for s in ann]
                    parts=sentences(a)
                    if len(parts)!=len(labs) or not labs or any(s not in tags for s in labs) or any(len(z)<12 for l,h,z in parts):
                        stats['sentence_or_label']+=1
                        continue
                    loc=[(l,h,tags[s]) for (l,h,z),s in zip(parts,labs) if tags[s]]
                    x=row(d,a,loc,'anah',f'{tag}-{j}-{m}-{i}')
                    h=digest(norm(a))
                    if guard.accept(x) or h in used:
                        stats['other']+=1
                        continue
                    used.add(h)
                    selected.append(x)
    write('anah',selected,guard,stats)
    out=build('anah',selected)
    (OUT/'prec-anah-matrix.json').write_text(json.dumps(out,indent=1)+'\n','utf8')
if __name__=='__main__':
    main()
