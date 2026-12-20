"""Russian discourse features for candidate answer regions, inclusive Unicode offsets.

Only the two strings are used. Every feature is in [0, 1]. Distinguish a
statement about missing evidence from the factual claim following it. Compare
new modifiers, predicates and evidential language with the best aligned source
sentence, and with the rest of the answer. No input text survives a request.
"""
from bisect import bisect_left
from collections import defaultdict
from math import exp
from functools import lru_cache
import re

from .fact38 import segments, stem
from .module import STOPWORDS

_HEADER = re.compile(r"(?m)^[ \t]*##[^\n]*")
_TERM = re.compile(r"\d+(?:[.,]\d+)?|[^\W\d_]+")
_META = re.compile(
    r"^(?:предоставленн|привед[её]нн|представленн|документ|материал|контекст|"
    r"информаци|сведени|говоритс|упомина|указан|содержит|имеющ|текст|"
    r"описан|источник|согласно|следующ|например|како|каки|можно|однако|"
    r"котор|поэтому|конкретн|перечисл|сообщаетс|основани)"
)
_WORD_SKIP = STOPWORDS | frozenset(
    "более поэтому могут будет данного таком таки данный данного такие которого "
    "каждый иметь один все также однако если только этих кроме частности наиболее "
    "образом почему какой какие именно какой каких это этою этого что".split()
)
_VERB = re.compile(r"(?:ить|ать|ять|уть|овать|еть|ают|уют|ют|ется|ает|ет|ится|ит|ала|али|ало|ил|ал|ены|ена|ено|лось|лась|лись|лся|ны|ятся|атся|ются|утся|ен)$")
_MOD = re.compile(r"(?:ш[аеиоу]й|н[ыои]й|ск[иаое]й|ая|ий|ое|ые|ому|ему|ого|его|ным|него|ую|ых|ими|ыми|нно|чески|чно|ивно)$")


def _rx(raw):
    return re.compile(r"\b(?:" + raw + r")\b", re.I)


# These are grammatical constructions, not a dictionary of factual entities.
_ABSENT = _rx(
    r"нет(?:\s+\w+){0,4}\s+(?:информац\w*|данн\w*|сведен\w*|указан\w*|упомин\w*|ответ\w*)"
    r"|(?:не|нигде не)\s+(?:указан\w*|привед\w*|представлен\w*|указыва\w*|говоритс\w*|сообщаетс\w*|"
    r"содерж\w*|описан\w*|упомина\w*|перечисл\w*|раскрыва\w*|удалось|предостав\w*|наш[её]л\w*)"
    r"|отсутству\w*|недостаточно\s+(?:информац\w*|сведен\w*|данн\w*)"
    r"|(?:невозможно|затруднительно|сложно|нельзя|не могу)(?:\s+\w+){0,2}\s+(?:ответить|сказать|определить|установить|найти)"
)
_CONTEXT = _rx(r"(?:документ|контекст|данн|материал|информац|источник|сведен|текст|стать|предоставлен|представлен)\w*")
_TURN = _rx(r"но|однако|зато|хотя|вместе с тем|при этом|тем не менее|несмотря на это|в то же время|впрочем")
_ADDITION = _rx(
    r"также|вдобавок|кроме (?:этого|того)|помимо (?:этого|того)|более того|к тому же|"
    r"в частности|в том числе|включая|например|такие как|таких как|в качестве примера|"
    r"в этом случа\w*|при этом|в то время как|дополнительн\w*|в свою очередь"
)
_REASON = _rx(
    r"поскольку|поэтому|следовательно|это (?:связано|объясняется|позволяет|приводит)|"
    r"в результате|таким образом|потому что|вследствие|благодаря|причин\w*|"
    r"(?:способству|обеспечив|позволя|влия|обуслов|привод)\w*|(?:с|при) помощи|для того чтобы"
)
_OPINION = _rx(
    r"(?:популярн|идеальн|особенн|невероятн|уникальн|замечательн|исключительн|выдающ|"
    r"необычн|интересн|красив|известн|любим|знаменит|удачн|впечатляющ|ценн|значим|"
    r"бесспорн|привлекательн|элегантн|важн|славитс|полага|предпочита|счита)\w*|"
    r"по мнению|на наш взгляд|как правило|многи\w*|среди прочего|отдельные авторы"
)
_FORCE = _rx(
    r"безусловно|очевидно|однозначно|действительно|несомненно|исключительно|никак\w*|ни разу|"
    r"совершенно|только|всегда|никогда|полностью|абсолютно|строго|точно|кажд\w*|всех|"
    r"люб\w*|единственн\w*|сам(?:ый|ая|ое|ые|ым|ого|ых)|наибол\w*|наимен\w*|лучши\w*|худши\w*|"
    r"часто|весьма|особенно|впервые|крупнейш\w*|старейш\w*|зачастую|всего лишь|большинств\w*"
)
_OBLIGATION = _rx(r"обязан\w*|долж\w*|необходим\w*|требу\w*|нужно|следует|надо|запрещен\w*|обязательн\w*|предписан\w*")
_HEDGE = _rx(r"возможно|вероятн\w*|иногда|мог\w*|мож\w*|позволя\w*|способ\w*|вправе|обычно|некотор\w*|как правило|скорее всего|рассматрива\w*|возможн\w*")
_NEG = _rx(r"не|нет|ни|никогда|никто|ничего|нельзя|без|невозможн\w*|запрещ\w*|недопустим\w*|отрица\w*")
_REPORT = _rx(r"согласно|стать\w*|данн\w*|источник\w*|отмеча\w*|(?:в|из) (?:одном из )?(?:документ|текст|исследовани|работ|материал)\w*|на основании|на основе|подтвержда\w*|доказа\w*|по (?:данным|словам|мнению)|принято считать|приводитс\w*")
_NEW_TIME = _rx(r"в настоящее время|на сегодняшний день|сейчас|раньше|прежде|впоследствии|недавно|уже|со временем|с тех пор|позднее|ежегодн\w*|до сих пор")
_INFER = _rx(r"вывод\w*|предполож\w*|догадаться|судя по|исходя из|вероятнее всего|по-видимому|скорее всего|основываясь|можно (?:выделить|сказать|отметить|заключить)|обобщ\w*")
_BULLET = re.compile(r"(?m)^[ \t]*(?:[•*\-—–]|[0-9]{1,3}[.)])\s+")
_DEFINE = re.compile(r"(?:\s[—–-]\s+(?:это\s+)?|\bпредставля\w*\s+собой\b|\b(?:называют|является|называется)\b)",re.I)
_MARKS = dict(added=_ADDITION, turn=_TURN, cause=_REASON, view=_OPINION,
              force=_FORCE, duty=_OBLIGATION, hedge=_HEDGE, deny=_NEG, time=_NEW_TIME,
              report=_REPORT, infer=_INFER, define=_DEFINE)


def _fraction(n,d):
    return n / max(1,d)


def _bounded(n,k=3.0):
    return 1.0 - exp(-n/k)


def _flags(s):
    return {k:int(bool(p.search(s))) for k,p in _MARKS.items()}


def _role(s):
    if _ABSENT.search(s) and _CONTEXT.search(s):
        return 1
    if s.rstrip().endswith("?") or re.match(r"^\s*(?:уточните|поясните|сформулируйте|пожалуйста)\b", s, re.I):
        return 2
    return 0


def signals(answer,document,boxes):
    """One feature dictionary per box. A box may span several sentences."""
    cache={}
    def parse(s,offset):
        for m in _TERM.finditer(s):
            w=m[0].casefold().replace("ё","е")
            if not w[0].isdigit() and (len(w)<3 or w in _WORD_SKIP or _META.match(w)):
                continue
            if w not in cache:
                root=stem(w)
                code=root if w[0].isdigit()else root[:6]
                pos=3 if w[0].isdigit()else 2 if _VERB.search(w)else 1 if _MOD.search(w)else 0
                cache[w]=code,pos
            key,category=cache[w]
            yield m.start()+offset,key,category
    context=_HEADER.sub("",document)
    lookup=defaultdict(list)
    snippets=[]
    for lo,hi in segments(context):
        fragment=context[lo:hi]
        keys={k for _,k,_ in parse(fragment,lo)}
        if not keys:continue
        for k in keys:lookup[k].append(len(snippets))
        snippets.append(fragment)
    @lru_cache(maxsize=256)
    def source(i):
        return _flags(snippets[i] if i>=0 else "")
    words=list(parse(answer,0))
    starts=[m[0]for m in words]
    first={};last={}
    for i,(_,term,_)in enumerate(words):
        first.setdefault(term,i)
        last[term]=i
    units=[(l,h,_role(answer[l:h])) for l,h in segments(answer)]
    cred=[0]*len(words)
    for l,h,role in units:
        if role:
            for j in range(bisect_left(starts,l),bisect_left(starts,h)):cred[j]=1
    missing=[int(k not in lookup)for _,k,_ in words]
    whole_miss=sum(missing)
    surplus=[m*(1-r)for m,r in zip(missing,cred)]
    total=sum(surplus)
    disclaimer=_ABSENT.search(answer)
    cont=_TURN.search(answer,disclaimer.end())if disclaimer else None
    transitions=list(_ADDITION.finditer(answer))+list(_TURN.finditer(answer))+list(_REASON.finditer(answer))
    pivots=sorted(m.end()for m in transitions)
    results=[]
    for lo,hi in boxes:
        if not 0<=lo<=hi<len(answer):raise ValueError("Invalid inclusive answer interval")
        text=answer[lo:hi+1]
        a,b=bisect_left(starts,lo),bisect_left(starts,hi+1)
        n=b-a
        miss=sum(missing[a:b])
        content={k for _,k,_ in words[a:b]}
        gaps=[0]*4
        tags=[0]*4
        standings=defaultdict(int)
        for j in range(a,b):
            _,key,pos=words[j]
            gaps[pos]+=missing[j]
            tags[pos]+=1
        for term in sorted(content):
            for other in lookup.get(term,()):
                standings[other]+=1
        best=max(standings,key=lambda i:(standings[i],-i),default=-1)
        share=_fraction(standings.get(best,0),len(content))
        src=source(best)
        mark=_flags(text)
        hot={k:float(mark[k]and not src[k]) for k in mark}
        gap=miss/max(1,n)
        novel=_bounded(miss,3.5)
        region_count=sum(l<=hi and h>lo for l,h,_ in units)
        refer=sum(cred[a:b])/max(n,1)
        refused=bool(_ABSENT.search(text) and _CONTEXT.search(text))
        clause=bool(_TURN.search(text))
        only=refused and region_count<=1 and not clause
        nonfact=float(only or _role(text)==2)
        linked=sum(first[k]<a or last[k]>=b for k in content)
        added=sum(k not in lookup and first[k]>=a and last[k]<b for k in content)
        attribution=hot['report']*novel
        extra=hot['added']+hot['cause']+hot['turn']
        excess=_fraction(miss,max(n,1))-_fraction(whole_miss-miss,len(words)-n)
        piv=[p for p in pivots if lo<p<=hi+1]
        slope=post=0.0
        for p in piv:
            j=bisect_left(starts,p,lo=a,hi=b)
            left=sum(missing[a:j]);right=miss-left
            post=max(post,_bounded(right))
            if j>a and b>j:slope=max(slope,right/(b-j)-left/(j-a))
        missing_verb=_fraction(gaps[2],tags[2])
        missing_mod=_fraction(gaps[1],tags[1])
        max_run=cur=0
        for bit in missing[a:b]:
            cur=bit*(cur+1)
            max_run=max(max_run,cur)
        context_weight=_fraction(linked,len(content))
        start=max(0,lo-45)
        trailing=bool(re.search(r"(?:[,;:]|\b(?:хотя|однако|также|но|например))\s*$",answer[start:lo],re.I))
        rec=dict(
            miss=gap, conflict_mass=_bounded(miss), ungrounded=_fraction(added,len(content)),
            isolated=_fraction(added,miss), support=share, carried=context_weight,
            novel_modifier=missing_mod, novel_predicate=missing_verb,
            new_predicate_count=_bounded(gaps[2],2), new_modifier_count=_bounded(gaps[1],2),
            novel_arguments=_fraction(gaps[0],tags[0]), new_quantity=_bounded(gaps[3],1),
            mixed_claim=share*novel, changed_frame=share*max(missing_mod,missing_verb),
            unseen_tail=_fraction(sum(missing[max(a,b-4):b]),min(n,4)),
            unseen_start=_fraction(sum(missing[a:min(a+4,b)]),min(n,4)),
            uninterrupted=_bounded(max_run), missing_share=_fraction(miss,whole_miss),
            new_topic=context_weight*novel, novel_inside=_fraction(sum(surplus[a:b]),total),
            contrast=max(0.,excess) if n<len(words)else 0.,
            develops=float(trailing), listed=float(bool(_BULLET.search(text))),
            attribution_gap=attribution, introduced_example=min(1.,extra)*novel,
            introduced_view=max(hot['view'],hot['force'])*novel, elaboration=post,
            change_after_connector=slope, missing_context=float(refused), refusal_only=float(only),
            disclaimer_share=refer, nonassertion=nonfact, limited_scope=(1.-nonfact)*gap,
            asserted_mass=(1.-nonfact)*novel*(1.-refer*.5),
            after_refusal=float(bool(disclaimer and lo>=disclaimer.end())),
            after_turn=float(bool(cont and lo>=disclaimer.end() and hi+1>=cont.end())),
            reversed=share*abs(mark['deny']-src['deny'])*(1.-nonfact),
            escalation=share*max(hot['duty'],hot['force'])*src['hedge'],
            softened=share*hot['hedge']*max(src['force'],src['duty']),
            intensity=(1.-nonfact)*max(hot['force'],hot['duty'],hot['time']),
            unsupported_inference=(1.-nonfact)*hot['infer']*novel,
            from_question=float(text.rstrip().endswith('?')))
        rec.update({'new_'+k:v for k,v in hot.items()})
        results.append({'disc_'+k:float(v)for k,v in rec.items()})
    return results
