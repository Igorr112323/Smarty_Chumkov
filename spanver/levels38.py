"""Text-only, domain-neutral evidence channels for whole and local decisions."""
from collections import Counter
import math
import re
from .fact38 import Source,plain,segments,trim

# Signals are grammatical or discourse patterns. No vocabulary of named facts.
GRAMMAR={
 "neg":r"\b(?:не|ни|нет|никогда|никто|ничего|без|отнюдь|нельзя|невозможн\w*|отрица\w*|запрещ\w*)\b",
 "quant":r"\b(?:все|вс[её]х|всегда|вся\w*|кажд\w*|лишь|только|единственн\w*|исключительно|полностью|абсолютно|никогда|никак\w*)\b",
 "necessary":r"\b(?:обязан\w*|долж\w*|требу\w*|необходимо|непременно|обязательн\w*|категорическ\w*|предпис\w*)\b",
 "possibility":r"\b(?:мож\w+|мог\w+|возможн\w*|способ\w*|допуска\w*|разреш\w*|позволя\w*)\b",
 "uncertain":r"\b(?:возможно|может быть|по-видимому|считается|некоторые|иногда|мнения|полага\w*|по мнению|наверное|вероятно|вероятнее|утвержда\w*)\b",
 "certainty":r"\b(?:несомненно|доказан\w*|прямо|безусловно|точно|без сомнения|явно|конечно|однозначно|с уверенностью|очевидно|известно|бесспорно)\b",
 "comparison":r"\b(?:более|менее|ниже|выше|сам\w{2,}|лучше|хуже|основн\w*|перв\w*|древнейш\w*|большинств\w*|наиболее|миним\w*|максим\w*)\b",
 "relation":r"\b(?:поскольку|поэтому|в связи|из-за|влиял\w*|вызыва\w*|связан\w*|привод\w*|причин\w*|влияет|благодаря|обуслов\w*|таким образом|способству\w*)\b",
 "append":r"\b(?:также|например|в частности|помимо|кроме того|дополнительно|более того|к тому же|вдобавок|в том числе|при этом|однако|следует отметить|стоит отметить|интересно)\b",
 "time":r"\b(?:год\w*|раньше|позднее|до|после|затем|сейчас|век\w*|теперь|сегодня|в настоящее время|когда|во время)\b",
 "attribution":r"\b(?:согласно|статья|данные|исследовани\w*|утвержда\w*|упомина\w*|на основании|в документ\w*|в текст\w*|документ\w*|информация|источник\w*|предоставленн\w*)\b",
 "abstain":r"(?:\bнет (?:\w+ ){0,4}(?:информац|сведен|данн|упомин|ответ|возможност)|не (?:указ|содерж|раскры|привод|привед|говор|представл|извест|наш[её]л|могу|сообщ|удалось|опис|предоставл|упомин)|недостаточн|отсутству|затрудн|невозможно (?:ответ|сказ|опред)|нельзя (?:ответ|сказ|опред)|нет данных|неизвестн|нет точн)",
 "list":r"(?m)^\s*(?:[*•–—-]|\d+[.)])\s+|[;:]",
 "change":r"\b(?:увелич\w*|уменьш\w*|возрос\w*|раст[её]т|сократи\w*|сниз\w*|сниже\w*|увелич\w*|паден\w*|рост\w*)\b",
 "opinion":r"\b(?:редк\w*|таинств\w*|историческ\w*|легенд\w*|влияни\w*|распространенн\w*|беспрецедентн\w*|идеальн\w*|любим\w*|новейш\w*|многие|практическ\w*|особенно|невероятн\w*|зачастую|популярн\w*)\b"
}
GRAMMAR={k:re.compile(v,re.I) for k,v in GRAMMAR.items()}
_DIGITS=re.compile(r"\d+(?:[.,]\d+)?")
_YEAR=re.compile(r"(?<!\d)(?:1[5-9]|20)\d\d(?!\d)")


def div(x,y):
    return x/max(y,1)


def avg(seq):
    return sum(seq)/max(1,len(seq))


def ratio(s,t):
    return div(len(s&t),len(s))


def run_length(presence,missing=True):
    best=cur=0
    for hit in presence:
        cur=cur+1 if hit!=missing else 0
        best=max(cur,best)
    return best


def logits(x):
    m=max(x)
    v=[math.exp(max(-60,y-m))for y in x]
    z=sum(v)
    return [u/z for u in v]


def semantic(vals,prefix):
    if vals is None:
        return {}
    e,n,c=logits(vals)
    ent=-sum(x*math.log(max(1e-12,x))for x in (e,n,c))
    return {prefix+k:v for k,v in zip(("ent","neutral","contra","entropy","margin","conflict","diff"),
            (e,n,c,ent,vals[0]-max(vals[1:]),vals[2]-vals[1],vals[0]-vals[2]))}


def measures(q,ref):
    hits=[t in ref.bag for t in q.terms]
    short=[t in ref.short for t in q.keys]
    novel=q.bag-ref.bag
    neq=q.nums-ref.nums
    names=q.names-ref.bag
    numq=q.nums
    return dict(overlap=ratio(q.bag,ref.bag),soft=avg(short),ordered=ratio(q.pairs,ref.pairs),
         content=avg(hits),miss=len(novel),num_miss=len(neq),num_covered=ratio(numq,ref.nums),
         introduced_names=len(names),name_miss=div(len(names),len(q.names)),
         longest=run_length(hits),weak_gap=run_length(short),copy_run=run_length(hits,False),
         gap_share=div(run_length(hits),len(hits)),gap_soft=div(run_length(short),len(hits)),
         longest_match=div(run_length(hits,False),len(hits)),
         start_overlap=avg(hits[:4]),end_overlap=avg(hits[-4:]),
         uncommon=div(sum(len(t)>5 for t in novel),len(q.bag)),
         weighted=div(sum(len(t)for t in q.bag & ref.bag),sum(len(t)for t in q.bag)),
         gap_char=sum(len(t)for t in novel),max_char=max(map(len,novel),default=0),
         num_flip=int(bool(neq and ref.nums)),repeat=div(len(q.bag&ref.bag),len(ref.bag)))


def details(a,source,lo,hi):
    text=a[lo:hi]
    q,rank,context=source.retrieve(plain(text))
    p=source.passages[rank[0]]
    r=source.raw
    n=max(1,len(q.terms))
    broad=measures(q,r)
    v={'g_'+k:y for k,y in broad.items()}
    local=measures(q,p)
    v.update({'l_'+k:y for k,y in local.items()})
    flags={k:int(bool(pat.search(text)))for k,pat in GRAMMAR.items()}
    v.update({'r_'+k:y for k,y in flags.items()})
    # Compare polarity only when the two fragments have a lexical anchor.
    for key in ('neg','quant','necessary','possibility','time','comparison','change'):
        source_flag=bool(GRAMMAR[key].search(p.text))
        v['diff_'+key]=int(bool(flags[key])!=source_flag)*local['soft']
    cover=[ratio(q.bag,t.bag) for t in source.passages]
    best=sorted(cover,reverse=True)
    v.update(char=hi-lo,words=len(q.words),terms=len(q.terms),avgchars=div(sum(map(len,q.terms)),n),
        proper=len(q.names),digits=len(q.nums),years=len(_YEAR.findall(text)),
        numeric_words=div(len(q.nums),n),mean_key=div(sum(len(t)for t in q.bag),len(q.bag)),
        caps=div(sum(len(t)>1 and t.isupper() for t in q.words),n),
        commas=text.count(','),breaks=text.count('\n'),ends=text.count('.'),
        qmark=int('?' in text),quote=int('«' in text or '"' in text),
        latin=div(sum(t.isascii() and t.isalpha() for t in q.words),len(q.words)),
        text_in_doc=int(bool(q.terms) and text.strip().casefold() in source.full.casefold()),
        position=lo/max(1,len(a)),fraction=(hi-lo)/max(1,len(a)),
        supported_context=div(len(set().union(*(source.passages[i].bag for i in context))&q.bag),len(q.bag)),
        peak=best[0],second=best[1]if len(best)>1 else 0,
        peak_gap=best[0]-(best[1]if len(best)>1 else 0),
        support_mass=avg(cover),top_count=sum(x>=.45 for x in cover),support_range=len(context),
        relevance=div(len(q.bag&p.bag),len(q.bag|p.bag)),
        paragraph_position=rank[0]/max(1,source.total-1),
        hit_idf=div(sum(source.idf.get(w,0)for w in sorted(q.bag)),len(q.bag)),
        one_off=div(sum(source.df[w]==1 for w in q.bag),len(q.bag)),
        content_share=div(n,len(q.words)),names_coverage=ratio(q.names,p.bag),
        exact_word=ratio(set(q.words),set(p.words)),number_conflict=int(bool(q.nums-p.nums and p.nums))*local['overlap'])
    # Measure the amount of context in the answer with the matching number.
    def aligned(terms,t):
        return set().union(*(set(terms[max(0,i-4):i+5])-{t} for i,w in enumerate(terms) if w==t))
    v['num_context']=min((ratio(aligned(q.terms,t),aligned(r.terms,t))for t in q.nums),default=1.)
    v['foreign_year']=int(any(t.replace(',','.')not in r.nums for t in _YEAR.findall(text)))
    return v,q


def intervals(a):
    full=trim(a,0,len(a))
    parts=[x for x in segments(a) if x[1]-x[0]>=6]
    if not parts:
        parts=[full]
    return full,parts


def representations(a,d,views=None,source=None):
    """First row is the complete answer. Following rows are its independent units."""
    views=views or {}
    score_maps={k:{(i,j):values for i,j,*values in items}for k,items in views.items()}
    source=source or Source(d)
    full,parts=intervals(a)
    boxes=[full]+parts
    loc=[]
    bags=[]
    for i,j in boxes:
        v,q=details(a,source,i,j)
        for k,mapping in score_maps.items():
            v.update(semantic(mapping[(i,j)],k+'_'))
        loc.append(v)
        bags.append(q)
    common=dict(length=len(a),doc_chars=len(source.full),units=len(parts),doc_units=source.total,
        ratio=div(len(a),len(source.full)),unique=div(len(bags[0].bag),len(bags[0].terms)),
        mean_len=avg([len(b.words)for b in bags[1:]]),density=div(len(parts)*100,len(a)))
    for j,y in enumerate(loc[1:],1):
        b=bags[j]
        neighbors=[k for k in [j-1,j+1] if 1<=k<len(bags)]
        y['first']=int(j==1)
        y['last']=int(j==len(parts))
        y['index']=(j-1)/max(1,len(parts)-1)
        y['coherence']=max((ratio(b.bag,bags[k].bag)for k in neighbors),default=0)
        y['other']=ratio(b.bag,set().union(*(bags[k].bag for k in range(1,len(bags))if k!=j)))
        y['bridge']=ratio(b.bag-source.raw.bag,set().union(*(bags[k].bag for k in neighbors)))
    stats={}
    keys=['g_soft','g_ordered','g_overlap','g_gap_share','g_weighted','g_name_miss',
          'l_soft','l_ordered','l_overlap','l_gap_share','l_miss','l_weighted','peak','supported_context',
          'relevance','diff_neg','num_context','g_num_miss','g_introduced_names','r_abstain','r_append',
          'r_uncertain','r_opinion','r_quant','char','coherence','other']
    for k in score_maps:
        keys.extend(k+'_'+key for key in ['ent','neutral','contra','margin','conflict'])
    for key in keys:
        vs=[u[key] for u in loc[1:]]
        mu=avg(vs)
        low,high=min(vs),max(vs)
        stats['mean_'+key]=mu
        stats['min_'+key]=low
        stats['max_'+key]=high
        stats['rng_'+key]=high-low
        stats['last_'+key]=vs[-1]
        stats['first_'+key]=vs[0]
        for idx,u in enumerate(loc[1:]):
            others=vs[:idx]+vs[idx+1:]
            u['dev_'+key]=vs[idx]-mu
            u['near_'+key]=vs[idx]-avg([vs[z] for z in (idx-1,idx+1)if 0<=z<len(vs)] or [mu])
            u['gap_'+key]=min(vs[idx]-max(others or vs),0)+max(vs[idx]-min(others or vs),0)
    head={**loc[0],**common,**stats}
    local=[{**u,**common,**{'global_'+k:v for k,v in loc[0].items()}} for u in loc[1:]]
    return boxes,head,local
