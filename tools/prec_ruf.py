"""Use a single, unambiguous sentence as a weak interval for RuFacts.
The HF release has answer labels only. No offsets are claimed to be manually annotated.
"""
import argparse,sys,re
from collections import Counter
from tools.prec_inputs import OUT,Guard,norm,digest,write,row,lines,sentences
from tools.prec_matrix import build
from tools.prec_fit import CONFIG,EXTRA,main as train
from tools.mass_meter import save

def prepare():
    g=Guard()
    rejected=Counter()
    out=[]
    used={digest(norm(r['model_output'])) for name in ('rag','anah','rbr','own','tydi') for r in lines(OUT/f'prec-{name}.jsonl.gz')}
    for v in lines(OUT/'ruf-train.json'):
        rejected['train']+=1
        d,a=v['evidence'].strip(),v['claim'].strip()
        if not 30<=len(a)<=440 or not 30<=len(d)<=2200 or len(sentences(a))!=1 or '\n' in a:
            rejected['not_one_claim']+=1
            continue
        if v['label'] not in (0,1) or (v['label'] and (norm(a)==norm(d) or norm(a) in norm(d))):
            rejected['label_conflict']+=1
            continue
        if g.blocked(d) or digest(norm(a)) in used:
            rejected['overlap']+=1
            continue
        item=row(d,a,[(0,len(a)-1,'Inconsistent')] if v['label'] else [],'ruf',str(v['idx']))
        error=g.accept(item)
        if error:
            rejected[error]+=1
            continue
        used.add(digest(norm(a)))
        out.append(item)
    write('ruf',out,g,rejected)
    save(OUT/'prec-ruf-matrix.json',build('ruf',out))

def register():
    CONFIG['ruf']=['ruf']
    CONFIG['augmented']=CONFIG['complete']+['ruf']
    EXTRA['ruf']=.085
if __name__=='__main__':
    register()
    if '--release' not in sys.argv:
        prepare()
        sys.argv=['prec_fit','--only','ruf','augmented']
    train()
