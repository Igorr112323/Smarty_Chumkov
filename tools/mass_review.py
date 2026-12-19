"""Source support pass on unmodified claims. Does not inspect the evaluation sets."""
import json,re
from pathlib import Path
from time import perf_counter
from spanver.ground_score import Ground
from spanver.claim_inference import claims
from tools.mass_source import BASE,norm,tokens,digest

MODALS={'может':'должен','могут':'должны','можно':'необходимо','должны':'могут',
        'должен':'может','должна':'может','необходимо':'можно','нельзя':'можно',
        'разрешено':'запрещено','допускается':'запрещается','обязан':'может',
        'следует':'запрещается','обязаны':'могут','возможно':'невозможно'}
MODAL=re.compile(r'\b('+'|'.join(MODALS)+r')\b',re.I)
def stems(s):
    return {w[:5] for w in tokens(s) if len(w)>=4 or w.isdigit()}
def match(a,doc):
    w=stems(a)
    choices=[(len(w&stems(t))/max(1,len(w)),l,h,t) for l,h,t in claims(doc) if len(t)>15]
    best=sorted(choices,reverse=True)
    if not best:
        return 0.,doc[:560]
    evidence=best[0][3]
    if len(best)>1 and best[0][0]<.87:
        evidence=' '.join(s for u,l,h,s in sorted(best[:2],key=lambda e:e[1]))
    return best[0][0],evidence

def main():
    net=Ground(BASE/'ground')
    start=perf_counter()
    source=[json.loads(s) for s in (BASE/'mass-source.jsonl').read_text('utf8').splitlines()]
    order=[k for k,(d,p) in enumerate(source) if len(p)>=2 and
           len(d)<1700 and not re.search('[一-鿿ぁ-ん]',d)]
    def rare(k):
        d,qa=source[k]
        return any((m:=MODAL.search(s)) and m[0].lower() in d.lower() for _,_,s in qa)
    extras=[k for k in order if rare(k)][:370]
    chosen=list(dict.fromkeys(extras+order))[:2800]
    dst=BASE/'mass-reviewed.jsonl'
    saved=set()
    if dst.is_file():
        for s in dst.read_text('utf8').splitlines():
            k,key,v=json.loads(s)
            assert digest(source[k][0])==key
            saved.add(k)
    with dst.open('a',encoding='utf8') as f:
        passed=0
        for n,k in enumerate(chosen):
            if k in saved:
                continue
            d,qa=source[k]
            focus=[]
            for i,q,a in qa:
                cov,premise=match(a,d)
                if cov<.57 or len(premise)>800 or not (stems(q)&stems(d)):
                    continue
                exact=norm(a) in norm(d)
                modal=int(bool(MODAL.search(a)))
                focus.append((modal,exact,cov,min(len(a),220),i,a,premise))
            selected=[]
            for modal,exact,cov,size,i,a,premise in sorted(focus,reverse=True):
                if any(len(stems(a)&w)>.68*min(len(stems(a)),len(w)) for w,_,_ in selected):
                    continue
                v=0. if exact else net.score(premise,a)
                selected.append((stems(a),i,round(v,6)))
                if sum(y<=.40 for w,j,y in selected)>=3:
                    break
            passed+=int(sum(y<=.40 for w,j,y in selected)>=2)
            print(json.dumps([k,digest(d),[[j,y] for w,j,y in selected]],separators=(',',':')),file=f)
            if n%100==0 or n+1==len(chosen):
                f.flush()
                print('sources, >=2 supported, seconds',n+1,passed,round(perf_counter()-start,2),flush=True)

if __name__=='__main__':
    main()
