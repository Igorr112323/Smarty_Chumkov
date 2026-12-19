"""Second Russian batch. Match the upper tail of val using naturally long answers."""
import json,sys,re,random
from pathlib import Path
from collections import Counter
from tools.prec_inputs import OUT,Guard,write,row,lines,norm,digest
from tools.prec_own import units,anchor,stable,stems,compose,join
from tools.prec_matrix import build
from tools.prec_fit import CONFIG,EXTRA,main as train
from tools.prec_ruf import register as initial
from tools.mass_meter import save

def longform(k,d,parts,ask,kind):
    seed=stable(f'long20/{k}/{kind}')
    seq=list(dict.fromkeys(parts))
    if len(seq)<3:
        return 'few_sentences'
    if kind=='local':
        for trial in ('number','entity','negative','modal'):
            v=compose(k,d,seq,ask,trial,[])
            if isinstance(v,str):
                continue
            s=v['spans'][0]
            if len(s['text'])<35:
                continue
            original=s['text'].replace(v['operations'][0][2],v['operations'][0][1],1)
            if original not in seq or d.count(original)!=1:
                continue
            used=seq[:]
            pos=used.index(original)
            start=max(0,pos-2)
            used=used[start:pos+4]
            changed=[s['text'] if u==original else u for u in used]
            a=join(changed,seed)
            if a.count(s['text'])!=1 or not 385<=len(a)<=1100:
                continue
            l=a.index(s['text'])
            res=row(d,a,[(l,l+len(s['text'])-1,'Contradiction')],'long',str(k)+'-'+kind)
            res.update(operations=v['operations'],source_document_sha256=digest(d),pattern=kind)
            return res
        return 'uncertain_change'
    if kind in ('partial','missing') and not ask:
        return 'no_anchor'
    for question,unit in (ask if kind in ('partial','missing') else [('','')]):
        blocked=stems(question)
        allowed=[s for s in seq if s!=unit and not blocked&stems(s)]
        if len(allowed)<3:
            continue
        for pos in range(min(len(allowed)-2,5)):
            chosen=[]
            for s in allowed[pos:pos+7]:
                chosen.append(s)
                if sum(map(len,chosen))>455+seed%235:
                    break
            if len(chosen)<3:
                continue
            a=join(chosen,seed)
            if not 405<=len(a)<=1100 or any(s not in d for s in chosen):
                continue
            q=question
            source=d
            if kind in ('partial','missing'):
                if len(stems(unit)-stems(a)-blocked)<3 or (stems(a)&blocked):
                    continue
                if kind=='partial':
                    other=[p for p,t in ask if t in chosen and p!=question]
                    if not other:
                        continue
                    q=other[0]+' '+question
            elif kind=='removed':
                for s in chosen:
                    source=source.replace(s,' ',1)
                source=source.strip()
                if len(source)<345:
                    continue
                remain=stems(source)
                if any(s in source or len(stems(s)-remain)<max(4,.55*len(stems(s))) for s in chosen):
                    continue
            reason={'partial':'Partial','missing':'Missing','removed':'Unconfirmed'}.get(kind)
            res=row(source,a,[(0,len(a)-1,reason)] if reason else [],'long',str(k)+'-'+kind)
            res.update(query_text=q,pattern=kind,source_document_sha256=digest(d))
            return res
    return 'no_long_'+kind

def prepare():
    g=Guard()
    used={digest(norm(r['model_output'])) for name in ('rag','rbr','tydi','own','anah','ruf')
          for r in lines(OUT/f'prec-{name}.jsonl.gz')}
    previous={r['source_document_sha256'] for r in lines(OUT/'mass-train.jsonl')}
    ban=set(json.loads(Path('tools/prec_exclusions.json').read_text('utf8')))
    eligible={}
    for k,(d,qa) in enumerate(lines(OUT/'mass-source.jsonl')):
        if k in ban or digest(d) in previous or g.blocked(d):
            continue
        seq=list(units(d))
        if len(seq)<3 or sum(map(len,seq))<365:
            continue
        eligible[k]=(d,seq,anchor(d,qa,seq))
    quotas={'partial':460,'missing':180,'removed':400,'local':375,'clean':1920}
    failures=Counter();passed=Counter()
    rows=[]
    for kind,cap in quotas.items():
        for k in sorted(eligible,key=lambda j:stable(kind+'long'+str(j))):
            if passed[kind]>=cap:
                break
            item=longform(k,*eligible[k],kind)
            if isinstance(item,str):
                failures[item]+=1
                continue
            h=digest(norm(item['model_output']))
            reason=g.accept(item)
            if reason or h in used or (kind=='removed' and g.blocked(item['document_text'])):
                failures[reason or ('repeat' if h in used else 'source')]+=1
                continue
            used.add(h)
            passed[kind]+=1
            rows.append(item)
        print(kind,len(rows),flush=True)
    stats=dict(pool=len(eligible),attempts=sum(failures.values())+len(rows),rejections=failures,
               by_pattern=passed,unique_sources=len({r['source_document_sha256'] for r in rows}))
    write('long',rows,g,stats)
    save(OUT/'prec-long-matrix.json',build('long',rows))

def register():
    initial()
    CONFIG['long']=['long']
    CONFIG['both']=['own','long']
    CONFIG['combined']=CONFIG['augmented']+['long']
    EXTRA['long']=.035

if __name__=='__main__':
    register()
    if '--release' not in sys.argv:
        prepare()
        sys.argv=['prec_fit','--only','long','both','combined']
    train()
