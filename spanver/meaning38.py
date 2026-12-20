"""Explicit assertion, citation, and discourse evidence on the model's original units.

Every feature is computed within one document/answer, without knowledge of
provenance, identifiers, reference labels, or other requests.
"""
from __future__ import annotations
from collections import Counter
import math,re
from .fact38 import Bag,plain
from .levels38 import intervals
from .discourse38 import signals as discourse
from .slots38 import signals as slots

def expression(parts):
    return re.compile(r'\b(?:'+parts+r')\b',re.I)

# Claims of social consensus, judgement and broad extrapolation are especially
# difficult to verify with a single overlapping named entity.
EVAL=expression(
    r'красив\w*|отличн\w*|великолепн\w*|исключительн\w*|идеал\w*|бесценн\w*|замечательн\w*|самобытн\w*|'
    r'прекрасн\w*|влиятельн\w*|легендарн\w*|эффектн\w*|уникальн\w*|ценнейш\w*|незабываем\w*|увлекательн\w*|'
    r'популярн\w*|предпочита\w*|мощнейш\w*|важнейш\w*|ключев\w*|широко|знаменит\w*|впечатля\w*|'
    r'успешн\w*|крайне|весьма|наиболе\w*|старейш\w*|безусловн\w*|идеальн\w*|богат\w*|талантлив\w*|'
    r'бесспорн\w*|лидир\w*|потряса\w*|подлинн\w*|любим\w*|поразительн\w*|элегантн\w*|невероятн\w*|'
    r'удивительн\w*|лидер\w*|величайш\w*|лучш\w*|изыскан\w*|беспрецедентн\w*|самы\w*|худш\w*|блестящ\w*')
ATTR=expression(
    r'историк\w*|знаток\w*|мнение|мнению|счита\w*|полага\w*|любител\w*|поклонник\w*|утвержда\w*|'
    r'автор\w*|специалист\w*|эксперт\w*|взгляд\w*|говорят|многие|часто|зачастую|критик\w*|'
    r'среди|доказано|неоднократно|общепринят\w*|соглаша\w*|оценк\w*|по данным|согласно|большинство|известно')
TOTAL=expression(r'всегда|повсеместно|никогда|единственн\w*|какой-либо|только|исключительно|абсолютн\w*|'
                 r'непременно|обязательно|полностью|кажд\w*|впервые|во всем мире|во всём мире|за всю историю')
LINK=expression(r'также|в свою очередь|поэтому|хотя|кроме того|например|к тому же|напротив|однако|как и|'
                r'несмотря на|даже|помимо|в то же время|вместе с тем|в частности|из-за|благодаря|к примеру|более того')
ADVICE=expression(r'рекоменду\w*|важно|помните|проверьте|следует|совет\w*|убедитесь|обратите внимание|'
                 r'лучше всего|необходимо|невозможно|понадобится|полезно|при выборе|чтобы|позволит|поможет|вы можете')
ADDED=expression(r'интересно|интересн\w* факт\w*|изначально|традиционно|недавно|отметить|примечательно|'
                 r'особенно|раньше|на самом деле|помимо|на сегодняшний день|кстати|лично|дума\w*|по праву|'
                 r'статус|славится|известен|известна|гордится|обычно|как правило|со временем|первоначально|добавить')
INTRO=expression(r'таким образом|в целом|исходя из|в заключение|в итоге|в результате|итак|подводя итог|в зависимости от|'
                 r'при этом|в данном случае|можно сделать вывод|итого|наконец|вышесказанн\w*|в конечном счете')
RULES={'adjective':EVAL,'reported':ATTR,'total':TOTAL,'bridge':LINK,'advice':ADVICE,'added':ADDED,'general':INTRO}
STARS=re.compile(r"(?m)^\s*(?:[•*—–-]|\d+[.)])\s")
CITATION=re.compile(r"\[\d+(?:[, -]+\d+)*\]")

def features(answer,document,src):
    import numpy as np
    full,parts=intervals(answer)
    items=[full]+parts
    boxes=[(l,r-1)for l,r in items]
    d=discourse(answer,document,boxes)
    z=slots(answer,document,boxes)
    q=[Bag(plain(answer[l:r]),src.parser)for l,r in items]
    tf=Counter(k for b in q[1:]for k in b.short)
    flags=[{k:int(pattern.search(s.text) is not None)for k,pattern in RULES.items()}for s in src.passages]
    short=src.raw.short
    def per(i,l,r):
        out={**d[i],**z[i]}
        text=answer[l:r]
        b=q[i]
        words=b.keys
        n=len(words)
        novel=[t not in short for t in words]
        specific=[t not in short and tf[t]<=1 for t in words]
        def safe(a,b):return a/max(1,b)
        def avg(x):return safe(sum(x),len(x))
        def run(x):
            hi=cur=0
            for val in x:
                cur=cur+1 if val else 0
                hi=max(hi,cur)
            return hi
        def band(x):
            s=np.cumsum([0]+x)
            return float(np.max(s[4:]-s[:-4])/4)if len(x)>=4 else avg(x)
        m=src.rank(plain(text))[1]
        best=m[0]
        seen=[k in src.passages[best].short for k in words]
        rarity=[1/math.sqrt(1.+src.df.get(t,0))for t in b.terms]
        local=[r for r,t in zip(rarity,seen) if t]
        out.update(detail=avg(specific),longest=min(1.,run(specific)/4),local_phrase=band(specific),
            connected=avg([tf[t]>1 for t in words]),introduced=avg([bool(tf[t]==1) for t in words]),
            specific_holes=avg(novel),rare=avg(rarity),rare_hits=avg(local),fact_count=-math.expm1(-n/11),
            grounding=avg(seen),fact_chain=min(1.,run(seen)/6),unchanged=float(plain(text) in src.full),
            passage_gap=avg([x and not y for x,y in zip(novel,seen)]),answer_list=float(bool(STARS.search(text))),
            whole_list=min(1.,len(STARS.findall(answer))/3),cited=min(1.,len(CITATION.findall(text))/2),
            content=min(1.,len(b.short)/8),nested=float(':'in text or ';'in text),
            short_query=float(text.endswith('?')),declarative=float(text.endswith(('.','!','…'))),
            no_claim=float(not n),independent=safe(len({t for t in words if tf[t]==1}),len(b.short)))
        for key,rule in RULES.items():
            value=min(2,len(rule.findall(text)))
            co=any(flags[j][key]for j in m[:2])
            out['has_'+key]=float(value>0)
            out['lift_'+key]=min(1.,.78*value)*(1.-.72*co)
        return out
    rows=[per(i,l,r)for i,(l,r)in enumerate(items)]
    names=sorted(rows[0])
    u=np.array([[o[k]for k in names]for o in rows],dtype='f4')
    return names,u


def augment(mat,z,names,x,u):
    """Return unit and answer signals. No dependence on unrelated responses."""
    import numpy as np
    from .grounds38 import within
    I=mat['I']
    parts=[]
    for d,ch in ((x,z[0]),(u,z[1])):
        p=dict(zip(names,d.astype(float).T))
        def maxv(*keys):return np.maximum.reduce([p[k]for k in keys])
        subjective=maxv('lift_adjective','lift_reported','lift_total','lift_added')*.65+.35*p['disc_introduced_view']
        extra=maxv('disc_introduced_example','lift_bridge','disc_after_turn')
        detail=.55*p['detail']+.24*p['longest']+.21*p['disc_asserted_mass']
        novelty=.4*ch['novelty']+.36*detail+.24*p['disc_ungrounded']
        conflict=maxv('slot_risk','slot_conflict')
        judgement=subjective*ch['semantic']*ch['guard']
        change=np.maximum(p['disc_contrast'],p['disc_change_after_connector'])
        claim=(1.-np.maximum(p['disc_nonassertion'],p['short_query']))*(1.-.92*p['unchanged'])
        contrast=np.clip(.55*ch['contradiction']+.30*conflict+.15*p['disc_new_force'],0,1)
        agree=np.sqrt(ch['semantic']*ch['guard'])
        fact=(.29*ch['guard']+.21*ch['semantic']+.24*novelty+.13*contrast+.13*detail)
        unusual=(.43*novelty+.15*change+.14*judgement+.15*contrast+.13*extra)
        p.update(agree=agree,nli=ch['semantic'],guard=ch['guard'],contradiction=ch['contradiction'],
            hybrid=ch['hybrid'],false_fact=ch['quantity'],content_claim=claim,assumption=judgement,contrary=contrast,
            asserted=novelty,detail_mass=detail,modifier=subjective,transition=extra,grant=ch['scale'],
            asserted_fact=fact*claim,asserted_shift=unusual*claim,novel_claim=agree*novelty*claim,
            subjective=claim*judgement,link_gap=claim*extra*novelty,slot_gap=claim*conflict*agree)
        parts.append(p)
    for k in ('asserted_fact','asserted_shift','subjective','slot_gap','novel_claim','hybrid','asserted','detail_mass','guard','nli','content_claim','contradiction','contrary','grounding','lift_adjective'):
        y=parts[1][k]
        av=within(y,I,'mean')
        hi=within(y,I)
        lo=within(y,I,'min')
        parts[0].update({'mean_'+k:av,'hi_'+k:hi,'lo_'+k:lo,'spread_'+k:hi-lo})
        parts[1].update({'above_'+k:y-av[I],'best_'+k:y-hi[I],'worst_'+k:y-lo[I]})
    return parts
