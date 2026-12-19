"""Strict Russian challenge pairs from previously unused MTS sources.
Questions and provenance are reviewer metadata. Predictions use only the two visible strings.
"""
import re,json,random
from collections import Counter,defaultdict
from pathlib import Path
from tools.prec_inputs import row,write,lines,OUT,Guard,norm,valid,digest
from tools.mass_annotate import change,stable,extra
from tools.mass_review import stems
from spanver.claim_inference import claims

BUDGET={'modal':160,'entity':230,'number':320,'negative':320,'two':130,
        'gap':410,'alien':230,'partial':460,'missing':160,'oversight':220,'correct':2590,'refuse':770}
def units(doc):
    for l,h,t in claims(doc):
        if (not 48<=len(t)<=365 or t[-1] not in '.!' or not t[0].isupper() or
            t.count('«')!=t.count('»') or t.count('(')!=t.count(')') or
            re.match(r'^(Он[аио]?|Это[тй]?|Она|Они|Однако|Его|Её|Таким образом|Так,|Их|Здесь)\b',t) or
            re.search(r'\.{2}|[:;]$|http|(?:\b[А-Я]\.)$|\b(?:г|гг|др|тыс|вв|см|пр|т\. д)\.$',t)):
            continue
        if re.match(r'^(?:[А-ЯЁ][а-яё]+ский|[А-ЯЁ][а-яё]+ов|[А-ЯЁ][а-яё]+ин)\s',t) and re.search(r'(?:\b[А-ЯЁ]\.\s*)+$',doc[:l]):
            continue
        if re.search(r'\s[,.]|\bкак как\b|\bВ как\b',t):
            continue
        if doc[l:h+1]!=t:
            continue
        yield t

def anchor(doc,qa,parts):
    # Strong lexical support for the requested clause plus one fact not in the question.
    anchors=[]
    for idx,q,a in qa:
        ws=stems(a)
        qs=stems(q)
        if len(qs)<2 or len(ws)<4 or not ws-qs:
            continue
        best=max(((len(ws&stems(s))/len(ws),s) for s in parts),default=(0.,''))
        if best[0]>=.83 and (ws-qs)&stems(best[1]) and len(qs&stems(best[1]))>=.5*len(qs):
            anchors.append((q,best[1]))
    return list(dict.fromkeys(anchors))

def join(parts,seed):
    if len(parts)>1 and seed%5==0:
        lead=('В тексте приведены следующие сведения.\n','Согласно документу,\n','В источнике указано следующее.\n')[seed%3]
        return lead+'* '+'\n* '.join(parts)
    lead=['','','','','В документе сказано следующее. ','В источнике приводятся такие сведения. ','В тексте сообщается следующее. ',''][seed%8]
    return lead+(' ' if seed%4 else '\n').join(parts)
def denial(q,seed):
    return ['В предоставленных документах нет информации по вопросу «{}».',
            'В контексте отсутствуют сведения, позволяющие ответить на вопрос «{}».',
            'В приведённом тексте не содержится ответа на вопрос «{}».',
            'На основании приведённых данных нельзя ответить на вопрос «{}».'][seed%4].format(q)
def compose(k,d,parts,questions,kind,foreign):
    seed=stable(str(k)+kind)
    rng=random.Random(seed)
    p=parts.copy()
    rng.shuffle(p)
    original=d
    q=''
    changes=[]
    ops=[]
    micro={}
    chosen=p[:min(len(p),1+seed%3)]
    if kind in ('number','entity','negative','modal','two'):
        groups=[kind] if kind!='two' else ['number','entity','modal','negative']
        edits={}
        for code in groups:
            for t in p:
                if t in edits:
                    continue
                mod=change(t,d,code)
                if not mod:
                    continue
                new,_,u,v=mod
                if code in ('negative','modal') and re.search(r'\b(не только|не менее|не более|никто|ничто|никогда|никак|вряд ли)\b',t,re.I):
                    continue
                if code=='number' and re.search(r'\d[\s.,]\d',t):
                    continue
                if code in ("negative","modal") and re.search(r"\b(не|если|может быть|мало|реже|редко|почти|например|возможно|как правило)\b",t,re.I):
                    continue
                if new in d or new.count(v)!=1 or t.count(u)!=1 or new.replace(v,u,1)!=t:
                    continue
                edits[t]=new
                if code in ('entity','number') and seed%10==0:
                    micro[new]=v
                ops.append([code,u,v])
                break
            if len(edits)>=(2 if kind=='two' else 1):
                break
        if len(edits)!=(2 if kind=='two' else 1):
            return 'no_unique_edit'
        chosen=list(edits)+[x for x in p if x not in edits][:seed%3]
        rng.shuffle(chosen)
        chosen=[edits.get(t,t) for t in chosen]
        changes=[(t,'Contradiction') for t in edits.values()]
    elif kind=='gap':
        for t in p:
            removed=d.replace(t,' ',1)
            bag=stems(t)
            if d.count(t)==1 and len(removed)>290 and len(bag-stems(removed))>=max(5,.62*len(bag)):
                d=removed.strip()
                chosen=[x for x in p if x!=t][:1+seed%2]+[t]
                rng.shuffle(chosen)
                changes=[(t,'Unconfirmed')]
                break
        if not changes:
            return 'weak_gap'
    elif kind=='alien':
        t=extra(seed,d)
        if t:
            t=re.sub(r'\b(\d+) (специалистов|открытых заседаний|статей|страниц|научных докладов|университетах)\b',
                     lambda m:str(int(m[1])//10*10+7)+' '+m[2],t)
        if not t or t in d or not chosen or any(v in d for v in re.findall(r'\d+',t)):
            return 'ambiguous_invention'
        chosen.insert(1+seed%len(chosen),t)
        changes=[(t,'Unconfirmed')]
    elif kind in ('partial','missing'):
        # Known requested unit left out completely, on a distinct fact.
        for question,u in questions:
            keep=[t for t in p if t!=u and not stems(t)&stems(question) and
                  len(stems(u)-stems(t)-stems(question))>=3]
            if not keep:
                continue
            chosen=keep[:1+seed%2]
            if kind=='partial':
                other=[s for s,t in questions if t in chosen and s!=question]
                if not other:
                    continue
                q=other[0]+' '+question
            else:
                q=question
            break
        if not q:
            return 'question_ambiguous'
    elif kind in ('oversight','refuse'):
        if kind=='oversight':
            if not questions:
                return 'no_requested_unit'
            q=questions[seed%len(questions)][0]
        else:
            outside=stems(d)
            for _ in range(40):
                q0,evidence=rng.choice(foreign)
                if (not (stems(q0)|stems(evidence))&outside and len(stems(q0))>3
                    and re.search(r'\b[А-ЯЁ][а-яё]{3,}',q0[1:])):
                    q=q0
                    break
            if not q:
                return 'weak_control'
        chosen=[denial(q,seed)]
    elif kind!='correct':
        raise ValueError(kind)
    if not chosen:
        return 'empty'
    out=join(chosen,seed) if kind not in ('refuse','oversight') else chosen[0]
    if not 41<=len(out)<=1100:
        return 'length'
    if kind in ('partial','missing','oversight'):
        changes=[(out,dict(partial='Partial',missing='Missing',oversight='Oversight')[kind])]
    loc=[]
    for text,reason in changes:
        text=micro.get(text,text)
        if out.count(text)!=1 or (text in d and kind not in ('partial','missing')):
            return 'ambiguous_boundary'
        l=out.index(text)
        loc.append((l,l+len(text)-1,reason))
    if kind not in ('oversight','refuse') and any(
            t not in d for t in chosen if t not in {x[0] for x in changes}):
        return 'unverified_remainder'
    if kind=='correct' and not all(s in d for s in chosen):
        return 'weak_clean'
    r=row(d,out,loc,'own',str(k)+'-'+kind)
    r.update(pattern=kind,query_text=q,source_document_sha256=digest(original),operations=ops)
    return r

def main():
    g=Guard()
    old={r['source_document_sha256'] for r in lines(OUT/'mass-train.jsonl')}
    reviewed=set(json.loads(Path('tools/prec_exclusions.json').read_text('utf8')))
    if (OUT/'mass-reviewed.jsonl').exists():
        assert reviewed=={k for k,h,checks in lines(OUT/'mass-reviewed.jsonl')}
    data={}
    pool=[]
    for k,(d,qa) in enumerate(lines(OUT/'mass-source.jsonl')):
        if k in reviewed or digest(d) in old or g.blocked(d):
            continue
        parts=list(units(d))
        if not parts:
            continue
        requests=anchor(d,qa,parts)
        data[k]=(d,parts,requests)
        pool.extend(requests)
    # Create one positive and one negative at most per source. No repeated answers.
    accepted=[]
    seen=set()
    used=defaultdict(set)
    reasons=Counter()
    made=Counter()
    passed=Counter()
    for kind,n in BUDGET.items():
        positive=kind not in ('refuse','correct')
        for k in sorted(data,key=lambda j:stable(kind+str(j))):
            if passed[kind]>=n or positive in used[k]:
                continue
            r=compose(k,*data[k],kind,pool)
            if isinstance(r,str):
                reasons['ineligible_'+r]+=1
                continue
            made[kind]+=1
            error=g.accept(r)
            a=norm(r['model_output'])
            if error or a in seen or (kind=='gap' and g.blocked(r['document_text'])):
                reasons[error or ('duplicate' if a in seen else 'overlap')]+=1
                continue
            used[k].add(positive)
            passed[kind]+=1
            accepted.append(r)
            seen.add(a)
    status=dict(sources=len(data),constructed=sum(made.values()),by_pattern=passed,
                by_reason=reasons,attempted_sources=len(used),
                unique_sources=len({r["source_document_sha256"] for r in accepted}))
    print(status,flush=True)
    write('own',accepted,g,status)
    assert 5000<=len(accepted)<=10000
if __name__=='__main__':
    main()
